"""Platform-side service composition for the current MVP."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from flask import Flask

from src.main.accounts.enhanced_service import EnhancedAccountService
from src.main.analytics.service import AnalyticsService
from src.main.articles.service import ArticleService
from src.main.config.schema import get_project_root, get_resource_root
from src.main.config.service import ConfigService
from src.main.fs.monitor import FileSystemMonitor, get_file_system_monitor
from src.main.infra.db import SQLiteDatabase
from src.main.infra.migration import (
    RUNTIME_SCHEMA_PATH,
    SYSTEM_RUNTIME_SCHEMA_PATH,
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

    # Ensure runtime directory structure exists
    runtime_path = Path(global_config.get("runtime_path") or (resource_root / "runtime"))
    runtime_path.mkdir(parents=True, exist_ok=True)

    # Initialize databases if enabled
    privacy_db = None
    system_runtime_db = None
    runtime_db = None

    if enable_databases:
        # Initialize system runtime database for platform-level metadata
        system_runtime_db_path = runtime_path / "system_runtime.db"
        system_runtime_db = initialize_system_runtime_db(system_runtime_db_path)

        # Initialize runtime database for repository-level metadata
        runtime_db_path = runtime_path / "runtime.db"
        runtime_db = initialize_runtime_db(runtime_db_path)

        # Note: Privacy database is per-vault and initialized on-demand
        # privacy_db = initialize_privacy_db(privacy_db_path)

    # Initialize plugin manager
    project_root = get_project_root(root_path)
    plugin_scan_path = global_config.get("plugin_scan_path")
    plugins_root = Path(plugin_scan_path) if plugin_scan_path else project_root / "plugins"
    plugin_manager = PluginManagerService(
        plugins_root=plugins_root,
        cache_root=runtime_path.parent / "cache" / "plugin_manager",
        auto_refresh=True,
    )

    # Initialize account service with privacy database support
    account_service = EnhancedAccountService(config_service=config_service, use_privacy_db=True)

    # Initialize article service (uses in-memory repository in current MVP)
    article_service = ArticleService()

    # Initialize publish service AFTER repo_context is set
    # PublishService uses PublishDBRepository and PluginMessageDBStore which require repo_context
    # If no repo_context available, use default runtime_db_path
    if repo_context:
        publish_service = PublishService(plugin_manager)
    else:
        # Use default runtime_db when no repo context is available
        default_runtime_db = runtime_path / "runtime.db"
        publish_repo = PublishDBRepository(runtime_db_path=default_runtime_db)
        publish_message_store = PluginMessageDBStore(runtime_db_path=default_runtime_db)
        publish_service = PublishService(plugin_manager, repository=publish_repo, message_store=publish_message_store)

    # Initialize quota service
    quota_service = QuotaService(root_path=root_path)

    # Initialize analytics service
    analytics_service = AnalyticsService(runtime_db_path)

    # Initialize repository context BEFORE services that depend on it
    if repo_context is None:
        # Try to create context from global config if available
        vault_path = global_config.get("vault_path")
        if vault_path:
            repo_context = RepoContext.from_vault_path(vault_path)
            repo_context.source = "vault_fallback"
        else:
            repo_context = None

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
            privacy_db_path = resource_root / "db" / "privacy.db"
            system_runtime_db_path = resource_root / "db" / "system_runtime.db"

            migration_context.privacy_db = SQLiteDatabase(privacy_db_path)
            migration_context.system_runtime_db = SQLiteDatabase(system_runtime_db_path)
            # Runtime DB is repo-specific, initialized when repo context is established

        cutover_manager = CutoverManager(migration_context)
        bridge_config = BridgeConfig(
            target_first_read=True,
            dual_write_legacy=True,
            force_fallback=False,
            projection_enabled=True
        )

        legacy_read_bridge = LegacyReadBridge(
            migration_context,
            bridge_config,
            account_service.repository  # Use existing account repository for legacy fallback
        )

        legacy_write_bridge = LegacyWriteBridge(
            migration_context,
            bridge_config,
            account_service.repository,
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
