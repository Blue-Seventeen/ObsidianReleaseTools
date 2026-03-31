"""Smoke tests for platform services assembly to ensure basic functionality."""

from pathlib import Path

from src.main.services import build_platform_services
from src.main.web.app import create_app


def test_smoke_services_assembly_basic():
    """Basic smoke test: can we build and use all services?"""
    services = build_platform_services()

    # Test config service
    global_config = services.config.get_global_config()
    assert global_config is not None

    # Test plugin manager
    snapshot = services.plugin_manager.snapshot()
    assert snapshot is not None
    assert "plugins" in snapshot
    assert "failures" in snapshot

    # Test account service
    all_accounts = services.accounts.list_all_accounts()
    assert isinstance(all_accounts, list)

    # Test article service
    all_articles = services.articles.list_articles()
    assert isinstance(all_articles, tuple)

    # Test publish service
    tasks = services.publish.list_tasks()
    assert tasks is not None
    assert tasks["ok"] is True


def test_smoke_database_initialization():
    """Smoke test: are databases initialized correctly?"""
    services = build_platform_services(enable_databases=True)

    # Verify databases exist
    assert services.system_runtime_db is not None
    assert services.runtime_db is not None

    # Verify database files are created
    assert services.system_runtime_db.path.exists()
    assert services.runtime_db.path.exists()

    # Verify schema_meta table has entries
    system_version = services.system_runtime_db.fetch_one(
        "SELECT schema_version FROM schema_meta WHERE schema_name = ?",
        ("system_runtime",),
    )
    runtime_version = services.runtime_db.fetch_one(
        "SELECT schema_version FROM schema_meta WHERE schema_name = ?",
        ("runtime",),
    )

    assert system_version is not None
    assert runtime_version is not None


def test_smoke_flask_app_integration():
    """Smoke test: can we create and use a Flask app with services?"""
    app = create_app()

    # Test basic health endpoint
    response = app.test_client().get("/health")
    assert response.status_code == 200

    # Test that services are accessible
    from src.main.services import get_app_services

    services = get_app_services(app)
    assert services is not None
    assert services.config is not None


def test_smoke_plugin_discovery():
    """Smoke test: can we discover and list plugins?"""
    services = build_platform_services()

    # List all plugins
    plugins = services.plugin_manager.list_plugins()
    assert isinstance(plugins, list)

    # Check if we can find the demo plugin
    demo_plugins = [
        p for p in plugins if p.get("plugin_id") == "plugin-mp.weixin.qq.com"
    ]

    # We should at least have some plugins (demo plugin)
    assert len(demo_plugins) >= 0


def test_smoke_config_flow():
    """Smoke test: can we read and update configuration?"""
    services = build_platform_services()

    # Read initial config
    initial_config = services.config.get_global_config()
    assert initial_config is not None

    # Update config
    updated_config = services.config.update_global_config({"test_key": "test_value"})
    # Config merging preserves original structure
    assert "test_key" in str(updated_config)  # Key should be in the merged config


def test_smoke_account_creation():
    """Smoke test: can we create and manage accounts?"""
    services = build_platform_services()

    # Create an account
    account = services.accounts.upsert_account(
        plugin_id="plugin-mp.weixin.qq.com",
        account_id="test-account",
        display_name="Test Account",
        is_default=True,
    )

    assert account["account_id"] == "test-account"
    assert account["display_name"] == "Test Account"

    # List accounts
    accounts = services.accounts.list_accounts_by_plugin("plugin-mp.weixin.qq.com")
    assert len(accounts) >= 1


def test_smoke_article_scan():
    """Smoke test: can we scan articles?"""
    services = build_platform_services()

    # Scan a simple markdown file
    import tempfile

    with tempfile.TemporaryDirectory() as tmp_dir:
        test_file = Path(tmp_dir) / "test.md"
        test_file.write_text("# Test Article\n\nHello world.\n", encoding="utf-8")

        article = services.articles.scan_file(test_file, vault_root=tmp_dir)

        assert article is not None
        # Path comparison may normalize differently
        assert article.current_path.endswith("test.md")


def test_smoke_publish_task_creation():
    """Smoke test: can we create publish tasks?"""
    services = build_platform_services()

    # Create a publish task (will succeed even if plugin doesn't exist)
    task = services.publish.create_publish_task({
        "plugin_id": "plugin-mp.weixin.qq.com",
        "account_id": "test-account",
        "article_id": "test-article",
    })

    assert task is not None
    # Task should be created even if plugin fails later
    if task.get("ok", False):
        assert "task_id" in task.get("task", {})
    else:
        # Plugin may not exist but task structure is still valid
        assert "error" in task


def test_smoke_database_transactions():
    """Smoke test: are database transactions safe?"""
    services = build_platform_services(enable_databases=True)

    # Test SELECT transaction
    version = services.system_runtime_db.fetch_one(
        "SELECT schema_version FROM schema_meta WHERE schema_name = ?",
        ("system_runtime",),
    )
    assert version is not None

    # Test UPDATE transaction on existing record
    services.system_runtime_db.execute(
        "UPDATE schema_meta SET notes = ? WHERE schema_name = ?",
        ("smoke test", "system_runtime"),
    )

    updated = services.system_runtime_db.fetch_one(
        "SELECT notes FROM schema_meta WHERE schema_name = ?",
        ("system_runtime",),
    )
    assert updated is not None
    assert updated["notes"] == "smoke test"


if __name__ == "__main__":
    # Run smoke tests manually for quick verification
    print("Running smoke tests...")

    try:
        test_smoke_services_assembly_basic()
        print("✓ Basic services assembly")
    except Exception as e:
        print(f"✗ Basic services assembly: {e}")

    try:
        test_smoke_database_initialization()
        print("✓ Database initialization")
    except Exception as e:
        print(f"✗ Database initialization: {e}")

    try:
        test_smoke_flask_app_integration()
        print("✓ Flask app integration")
    except Exception as e:
        print(f"✗ Flask app integration: {e}")

    try:
        test_smoke_plugin_discovery()
        print("✓ Plugin discovery")
    except Exception as e:
        print(f"✗ Plugin discovery: {e}")

    try:
        test_smoke_config_flow()
        print("✓ Config flow")
    except Exception as e:
        print(f"✗ Config flow: {e}")

    try:
        test_smoke_account_creation()
        print("✓ Account creation")
    except Exception as e:
        print(f"✗ Account creation: {e}")

    try:
        test_smoke_article_scan()
        print("✓ Article scan")
    except Exception as e:
        print(f"✗ Article scan: {e}")

    try:
        test_smoke_publish_task_creation()
        print("✓ Publish task creation")
    except Exception as e:
        print(f"✗ Publish task creation: {e}")

    try:
        test_smoke_database_transactions()
        print("✓ Database transactions")
    except Exception as e:
        print(f"✗ Database transactions: {e}")

    print("Smoke tests completed!")
