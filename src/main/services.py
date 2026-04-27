"""Platform-side service composition for the current MVP."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil
from typing import Any, Mapping

from flask import Flask

from src.main.accounts.enhanced_service import EnhancedAccountService
from src.main.accounts.privacy_repository import (
    AccountPrivacyRepository,
    PrivacyAccountRepository,
    import_legacy_accounts_json,
)
from src.main.accounts.repository import AccountRepository
from src.main.analytics.service import AnalyticsService
from src.main.articles.service import ArticleService
from src.main.browser.service import BrowserService
from src.main.config.schema import get_project_root, get_resource_root
from src.main.config.service import ConfigService
from src.main.fs.monitor import FileSystemMonitor, get_file_system_monitor
from src.main.infra.db import SQLiteDatabase
from src.main.infra.migration import (
    initialize_privacy_db,
    initialize_runtime_db,
    initialize_system_runtime_db,
)
from src.main.migration.base import MigrationContext, CutoverManager
from src.main.migration.compatibility_bridge import BridgeConfig, LegacyReadBridge, LegacyWriteBridge
from src.main.plugin_manager.service import PluginManagerService
from src.main.publish.service import PublishService
from src.main.publish.db_repository import PublishDBRepository
from src.main.publish.message_store import PluginMessageDBStore
from src.main.quota.service import QuotaService
from src.main.repo_context import RepoContext, RuntimeDBSelector, get_selector
from src.main.migration.one_shot_migrator import OneShotMigrator


PLATFORM_DRAFT_VAULT_RELATIVE_PATH = Path("vaults") / "platform_drafts"


def _resolve_project_relative_path(
    raw_value: Any,
    *,
    root_path: Path,
    default_path: Path,
) -> Path:
    """Resolve a user/configured path relative to the project root."""

    text = str(raw_value or "").strip()
    if not text:
        return default_path.resolve(strict=False)

    text = (
        text.replace("{系统根路径}", str(root_path))
        .replace("{项目根}", str(root_path))
        .replace("{project_root}", str(root_path))
    )
    candidate = Path(text)
    if not candidate.is_absolute():
        candidate = root_path / candidate
    return candidate.resolve(strict=False)


def get_platform_db_root(root_path: Path | None = None) -> Path:
    """Return the platform-owned database directory under res/db."""

    return get_resource_root(root_path) / "db"


def get_platform_state_root(root_path: Path | None = None) -> Path:
    """Return the platform-owned non-database runtime state directory."""

    return get_resource_root(root_path) / "state"


def get_plugin_scan_root(
    root_path: Path | None = None,
    *,
    global_config: Mapping[str, Any] | None = None,
) -> Path:
    """Return the effective plugin scan directory.

    A missing custom plugin_scan_path must not hide the bundled plugins. Upload
    and publish flows depend on this path being the same directory the plugin
    manager scans.
    """

    project_root = get_project_root(root_path)
    default_path = project_root / "plugins"
    configured_path = str((global_config or {}).get("plugin_scan_path") or "").strip()
    if configured_path:
        candidate = _resolve_project_relative_path(
            configured_path,
            root_path=project_root,
            default_path=default_path,
        )
        if candidate.is_dir():
            return candidate
    return default_path.resolve(strict=False)


def get_system_runtime_db_path(root_path: Path | None = None) -> Path:
    """Return the canonical platform system_runtime.db path."""

    return get_platform_db_root(root_path) / "system_runtime.db"


def migrate_legacy_system_runtime_db(root_path: Path | None = None) -> Path:
    """Copy legacy res/runtime/system_runtime.db to the canonical res/db path."""

    resource_root = get_resource_root(root_path)
    target_path = get_system_runtime_db_path(root_path)
    legacy_path = resource_root / "runtime" / "system_runtime.db"
    if legacy_path.exists() and not target_path.exists():
        target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(legacy_path, target_path)
    return target_path


def get_platform_draft_vault_path(
    root_path: Path | None = None,
    *,
    global_config: Mapping[str, Any] | None = None,
) -> Path:
    """Return the built-in platform draft vault path.

    The draft box is treated as a platform-owned Obsidian vault. Its repository
    runtime database therefore follows the same convention as user vaults:
    ``{vault}/.hack3rxPublisher/runtime.db``.
    """

    project_root = get_project_root(root_path)
    resource_root = get_resource_root(root_path)
    default_path = resource_root / PLATFORM_DRAFT_VAULT_RELATIVE_PATH
    storage = (global_config or {}).get("storage", {})
    configured_path = ""
    if isinstance(storage, Mapping):
        configured_path = str(storage.get("platform_draft_vault_path") or "").strip()
    return _resolve_project_relative_path(
        configured_path,
        root_path=project_root,
        default_path=default_path,
    )


def get_platform_draft_runtime_db_path(
    root_path: Path | None = None,
    *,
    global_config: Mapping[str, Any] | None = None,
) -> Path:
    """Return the default development/fallback runtime.db path."""

    vault_path = get_platform_draft_vault_path(root_path, global_config=global_config)
    return vault_path / ".hack3rxPublisher" / "runtime.db"


@dataclass
class PlatformServices:
    """Container holding the current platform-side service graph."""

    config: ConfigService
    plugin_manager: PluginManagerService
    accounts: EnhancedAccountService
    articles: ArticleService
    publish: PublishService
    quotas: QuotaService
    analytics: AnalyticsService
    browser: BrowserService

    fs_monitor: FileSystemMonitor | None = None

    # Database instances for persistent storage and schema evolution
    privacy_db: SQLiteDatabase | None = None
    system_runtime_db: SQLiteDatabase | None = None
    runtime_db: SQLiteDatabase | None = None

    # Repository context management
    repo_context: RepoContext | None = None
    runtime_selector: RuntimeDBSelector | None = None

    # Migration components for legacy compatibility and migration support
    migration_context: MigrationContext | None = None
    cutover_manager: CutoverManager | None = None
    legacy_read_bridge: LegacyReadBridge | None = None
    legacy_write_bridge: LegacyWriteBridge | None = None
    one_shot_migrator: OneShotMigrator | None = None


def build_platform_services(
    root_path: Path | None = None,
    *,
    config_overrides: Mapping[str, Any] | None = None,
    enable_databases: bool = True,
    initialize_migration: bool = True,
    repo_context: RepoContext | None = None,
) -> PlatformServices:
    """Build the current service graph and eagerly refresh plugin state.

    Args:
        root_path: Optional root path for resolving project structure.
        config_overrides: Optional mapping of config values to override.
        enable_databases: Whether to initialize database instances. Default True.
        initialize_migration: Whether to initialize migration components. Default True.
        repo_context: Optional repository context for active repository.

    Returns:
        PlatformServices container with all services initialized.
    """

    config_service = ConfigService(root_path=root_path)
    if config_overrides:
        config_service.update_global_config(dict(config_overrides))
    global_config = config_service.get_global_config()
    resource_root = get_resource_root(root_path)

    project_root = get_project_root(root_path)

    # Ensure state directory structure exists. This directory is for
    # non-database runtime files (locks, snapshots, transient JSON, etc.).
    # Databases live under res/db or the active vault .hack3rxPublisher/.
    state_path = Path(global_config.get("runtime_path") or get_platform_state_root(root_path))
    state_path.mkdir(parents=True, exist_ok=True)

    # Resolve repository context before creating repository-level services.
    # When no user vault is selected, the platform draft box acts as the
    # built-in Obsidian vault and owns the fallback runtime.db.
    if repo_context is None:
        vault_path = global_config.get("vault_path")
        if vault_path:
            repo_context = RepoContext.from_vault_path(vault_path)
            repo_context.source = "vault_fallback"
        else:
            draft_vault_path = get_platform_draft_vault_path(root_path, global_config=global_config)
            draft_vault_path.mkdir(parents=True, exist_ok=True)
            repo_context = RepoContext.from_vault_path(draft_vault_path)
            repo_context.source = "platform_draft_vault"

    runtime_db_path = Path(repo_context.runtime_db_path) if repo_context else get_platform_draft_runtime_db_path(
        root_path,
        global_config=global_config,
    )

    # Initialize databases if enabled
    privacy_db = None
    system_runtime_db = None
    runtime_db = None

    if enable_databases:
        # Initialize privacy database for account metadata, encrypted
        # credentials/sessions, quota and subscription privacy data.
        privacy_db_path = get_platform_db_root(root_path) / "privacy.db"
        privacy_db = initialize_privacy_db(privacy_db_path)

        # Initialize system runtime database for platform-level metadata
        system_runtime_db_path = migrate_legacy_system_runtime_db(root_path)
        system_runtime_db = initialize_system_runtime_db(system_runtime_db_path)

        # Initialize runtime database for the active repository. Without a user
        # vault, this points at the platform draft vault.
        runtime_db = initialize_runtime_db(runtime_db_path)

        # Note: Privacy database is per-vault and initialized on-demand
        # privacy_db = initialize_privacy_db(privacy_db_path)

    # Initialize plugin manager
    plugins_root = get_plugin_scan_root(root_path, global_config=global_config)
    plugin_whitelist_db_path = get_system_runtime_db_path(root_path)
    plugin_manager = PluginManagerService(
        plugins_root=plugins_root,
        cache_root=state_path.parent / "cache" / "plugin_manager",
        whitelist_db_path=plugin_whitelist_db_path,
        auto_refresh=True,
    )

    storage_config = global_config.get("storage", {})
    if not isinstance(storage_config, Mapping):
        storage_config = {}
    advanced_config = global_config.get("advanced", {})
    if not isinstance(advanced_config, Mapping):
        advanced_config = {}
    developer_mode_config = advanced_config.get("developer_mode", {})
    if not isinstance(developer_mode_config, Mapping):
        developer_mode_config = {}
    configured_browser_path = str(
        storage_config.get("default_browser_path")
        or developer_mode_config.get("driver_path")
        or ""
    ).strip()
    default_browser_path = ""
    if configured_browser_path:
        default_browser_path = str(
            _resolve_project_relative_path(
                configured_browser_path,
                root_path=project_root,
                default_path=project_root / "lib" / "GoogleChromePortable@142.0.7444.135" / "GoogleChromePortable.exe",
            )
        )
    browser_service = BrowserService(
        state_root=state_path,
        default_browser_path=default_browser_path,
        default_headless=bool(developer_mode_config.get("headless_enabled") or False),
    )

    # Initialize account service with privacy database as the authoritative
    # store. Legacy res/runtime/accounts.json is imported read-only when
    # present, but normal service writes no longer create or update it.
    privacy_db_path = get_platform_db_root(root_path) / "privacy.db"
    account_privacy_repository = AccountPrivacyRepository(privacy_db_path)
    account_repository = PrivacyAccountRepository(privacy_repository=account_privacy_repository)
    import_legacy_accounts_json(resource_root / "runtime" / "accounts.json", repository=account_repository)
    account_service = EnhancedAccountService(
        repository=account_repository,
        config_service=config_service,
        privacy_repository=account_privacy_repository,
        use_privacy_db=True,
    )

    # Initialize article service (uses in-memory repository in current MVP)
    article_service = ArticleService()

    # Initialize publish service after repo_context/runtime_db_path is resolved.
    publish_repo = PublishDBRepository(runtime_db_path=runtime_db_path)
    publish_message_store = PluginMessageDBStore(runtime_db_path=runtime_db_path)
    publish_service = PublishService(
        plugin_manager,
        repository=publish_repo,
        message_store=publish_message_store,
        browser_provider=browser_service.get_provider(),
    )

    # Initialize quota service
    quota_service = QuotaService(root_path=root_path)

    # Initialize analytics service
    analytics_service = AnalyticsService(runtime_db_path)

    # Initialize runtime selector
    runtime_selector = get_selector()
    if repo_context:
        runtime_selector.set_active_context(repo_context)

    # Initialize migration components
    migration_services = None
    if initialize_migration:
        migration_context = MigrationContext.create(root_path)

        # Initialize databases in migration context
        if resource_root:
            system_runtime_db_path = resource_root / "db" / "system_runtime.db"

            migration_context.privacy_db = privacy_db or SQLiteDatabase(resource_root / "db" / "privacy.db")
            migration_context.system_runtime_db = SQLiteDatabase(system_runtime_db_path)
            # Runtime DB is repo-specific, initialized when repo context is established

        cutover_manager = CutoverManager(migration_context)
        bridge_config = BridgeConfig(
            target_first_read=True,
            dual_write_legacy=False,
            force_fallback=False,
            projection_enabled=False
        )

        legacy_accounts_repo = AccountRepository(root_path=root_path)

        legacy_read_bridge = LegacyReadBridge(
            migration_context,
            bridge_config,
            legacy_accounts_repo  # read-only legacy fallback
        )

        legacy_write_bridge = LegacyWriteBridge(
            migration_context,
            bridge_config,
            None,
            # publish.repository would be here if it existed
        )

        one_shot_migrator = OneShotMigrator(migration_context, dry_run=False)

        migration_services = {
            "migration_context": migration_context,
            "cutover_manager": cutover_manager,
            "legacy_read_bridge": legacy_read_bridge,
            "legacy_write_bridge": legacy_write_bridge,
            "one_shot_migrator": one_shot_migrator
        }
    else:
        migration_services = {
            "migration_context": None,
            "cutover_manager": None,
            "legacy_read_bridge": None,
            "legacy_write_bridge": None,
            "one_shot_migrator": None
        }

    # Initialize file system monitor
    fs_monitor = get_file_system_monitor()

    return PlatformServices(
        config=config_service,
        plugin_manager=plugin_manager,
        accounts=account_service,
        articles=article_service,
        publish=publish_service,
        quotas=quota_service,
        analytics=analytics_service,
        browser=browser_service,
        fs_monitor=fs_monitor,
        privacy_db=privacy_db,
        system_runtime_db=system_runtime_db,
        runtime_db=runtime_db,
        repo_context=repo_context,
        runtime_selector=runtime_selector,
        **migration_services
    )


def init_app_services(
    app: Flask,
    root_path: Path | None = None,
    *,
    config_overrides: Mapping[str, Any] | None = None,
    enable_databases: bool = True,
    initialize_migration: bool = True,
    repo_context: RepoContext | None = None,
) -> PlatformServices:
    """Initialize and attach shared services to the Flask app.

    Args:
        app: Flask application instance.
        root_path: Optional root path for resolving project structure.
        config_overrides: Optional mapping of config values to override.
        enable_databases: Whether to initialize database instances. Default True.
        initialize_migration: Whether to initialize migration components. Default True.
        repo_context: Optional repository context for active repository.

    Returns:
        PlatformServices container attached to the Flask app.
    """

    services = build_platform_services(
        root_path=root_path,
        config_overrides=config_overrides,
        enable_databases=enable_databases,
        initialize_migration=initialize_migration,
        repo_context=repo_context,
    )
    app.extensions["platform_services"] = services
    return services


def get_app_services(app: Flask) -> PlatformServices:
    """Return the platform service container attached to the Flask app."""

    services = app.extensions.get("platform_services")
    if services is None:
        raise RuntimeError("Platform services have not been initialized for this Flask app.")
    return services


def get_migration_context(app: Flask) -> MigrationContext:
    """Get migration context from Flask app."""
    services = get_app_services(app)
    if services.migration_context is None:
        raise RuntimeError("Migration context has not been initialized.")
    return services.migration_context


def get_cutover_manager(app: Flask) -> CutoverManager:
    """Get cutover manager from Flask app."""
    services = get_app_services(app)
    if services.cutover_manager is None:
        raise RuntimeError("Cutover manager has not been initialized.")
    return services.cutover_manager


def get_legacy_read_bridge(app: Flask) -> LegacyReadBridge:
    """Get legacy read bridge from Flask app."""
    services = get_app_services(app)
    if services.legacy_read_bridge is None:
        raise RuntimeError("Legacy read bridge has not been initialized.")
    return services.legacy_read_bridge


def get_legacy_write_bridge(app: Flask) -> LegacyWriteBridge:
    """Get legacy write bridge from Flask app."""
    services = get_app_services(app)
    if services.legacy_write_bridge is None:
        raise RuntimeError("Legacy write bridge has not been initialized.")
    return services.legacy_write_bridge


def get_repo_context(app: Flask) -> RepoContext:
    """Get repository context from Flask app."""
    services = get_app_services(app)
    if services.repo_context is None:
        raise RuntimeError("Repository context has not been initialized.")
    return services.repo_context


def get_runtime_selector(app: Flask) -> RuntimeDBSelector:
    """Get runtime database selector from Flask app."""
    services = get_app_services(app)
    if services.runtime_selector is None:
        raise RuntimeError("Runtime selector has not been initialized.")
    return services.runtime_selector
