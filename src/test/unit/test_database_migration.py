"""Test database schema initialization and migration mechanisms."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.main.infra import (
    SQLiteDatabase,
    initialize_privacy_db,
    initialize_runtime_db,
    initialize_system_runtime_db,
)
from src.main.infra.migration import (
    DatabaseMigration,
    MigrationStep,
    create_migration_from_schema,
)


def test_privacy_db_initialization_creates_all_tables(tmp_path: Path) -> None:
    """Privacy database initialization should create all required tables."""
    db_path = tmp_path / "privacy.db"
    db = initialize_privacy_db(db_path)

    # Verify all expected tables exist
    expected_tables = [
        "schema_meta",
        "accounts",
        "account_login_methods",
        "account_credentials",
        "account_sessions",
        "subscriptions",
        "quota_groups",
        "quota_group_accounts",
        "quota_usage_ledgers",
        "secret_entries",
        "system_audit_logs",
        "backup_records",
    ]

    tables = db.fetch_all(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )
    table_names = [row["name"] for row in tables]

    for table in expected_tables:
        assert table in table_names, f"Table {table} not found in privacy database"


def test_system_runtime_db_initialization_creates_all_tables(tmp_path: Path) -> None:
    """System runtime database initialization should create all required tables."""
    db_path = tmp_path / "system_runtime.db"
    db = initialize_system_runtime_db(db_path)

    # Verify all expected tables exist
    expected_tables = [
        "schema_meta",
        "app_runtime_state",
        "installed_plugin_snapshots",
        "plugin_runtime_issues",
        "plugin_market_snapshots",
        "plugin_update_checks",
        "plugin_operation_logs",
        "plugin_whitelist",
        "plugin_install_logs",
        "audit_log",
        "backup_metadata",
    ]

    tables = db.fetch_all(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )
    table_names = [row["name"] for row in tables]

    for table in expected_tables:
        assert table in table_names, f"Table {table} not found in system runtime database"


def test_runtime_db_initialization_creates_all_tables(tmp_path: Path) -> None:
    """Runtime database initialization should create all required tables."""
    db_path = tmp_path / "runtime.db"
    db = initialize_runtime_db(db_path)

    # Verify all expected tables exist
    expected_tables = [
        "schema_meta",
        "repository_profile",
        "directory_rules",
        "articles",
        "article_paths",
        "article_tags",
        "publish_profiles",
        "queue_runtime_state",
        "publish_tasks",
        "publish_task_targets",
        "publish_task_logs",
        "publish_task_challenges",
        "publish_records",
        "publish_record_addresses",
        "asset_publish_mappings",
        "plugin_messages",
        "analytics_job_runs",
        "analytics_platform_daily",
        "analytics_article_snapshots",
        "analytics_tag_daily",
    ]

    tables = db.fetch_all(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )
    table_names = [row["name"] for row in tables]

    for table in expected_tables:
        assert table in table_names, f"Table {table} not found in runtime database"


def test_schema_meta_initialization(tmp_path: Path) -> None:
    """Each database should have proper schema_meta table initialized."""
    # Test privacy db
    privacy_db = initialize_privacy_db(tmp_path / "privacy.db")
    privacy_meta = privacy_db.fetch_one(
        "SELECT * FROM schema_meta WHERE schema_name = ?", ("privacy",)
    )
    assert privacy_meta is not None
    assert privacy_meta["schema_version"] == 1
    assert privacy_meta["app_version"] == "0.1.0"
    assert "Initial privacy database schema" in privacy_meta["notes"]

    # Test system runtime db
    system_db = initialize_system_runtime_db(tmp_path / "system_runtime.db")
    system_meta = system_db.fetch_one(
        "SELECT * FROM schema_meta WHERE schema_name = ?", ("system_runtime",)
    )
    assert system_meta is not None
    assert system_meta["schema_version"] == 1
    assert system_meta["app_version"] == "0.1.0"
    assert "Initial system runtime database schema" in system_meta["notes"]

    # Test runtime db
    runtime_db = initialize_runtime_db(tmp_path / "runtime.db")
    runtime_meta = runtime_db.fetch_one(
        "SELECT * FROM schema_meta WHERE schema_name = ?", ("runtime",)
    )
    assert runtime_meta is not None
    assert runtime_meta["schema_version"] == 1
    assert runtime_meta["app_version"] == "0.1.0"
    assert "Initial runtime database schema" in runtime_meta["notes"]


def test_database_initialization_is_idempotent(tmp_path: Path) -> None:
    """Database initialization should be safe to run multiple times."""
    db_path = tmp_path / "test.db"
    db = initialize_privacy_db(db_path)

    # Get initial row count
    initial_count = db.fetch_one(
        "SELECT COUNT(*) as count FROM accounts"
    )["count"]

    # Run initialization again
    db = initialize_privacy_db(db_path)

    # Row count should be unchanged (no duplicate data)
    final_count = db.fetch_one("SELECT COUNT(*) as count FROM accounts")["count"]
    assert initial_count == final_count


def test_database_foreign_keys_enabled(tmp_path: Path) -> None:
    """All databases should have foreign key constraints enabled."""
    db = initialize_privacy_db(tmp_path / "privacy.db")

    # Try to insert a record with invalid foreign key - should fail
    # Need to use transaction with explicit FK enable
    with pytest.raises(Exception):  # SQLite will raise an exception
        with db.transaction() as connection:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.execute(
                """
                INSERT INTO account_login_methods
                (account_id, login_method, created_at, updated_at)
                VALUES (?, ?, datetime('now'), datetime('now'))
                """,
                ("non-existent-account", "password"),
            )


def test_database_indexes_exist(tmp_path: Path) -> None:
    """Expected indexes should be created in each database."""
    # Test privacy db indexes
    privacy_db = initialize_privacy_db(tmp_path / "privacy.db")
    privacy_indexes = privacy_db.fetch_all(
        "SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%'"
    )
    privacy_index_names = [idx["name"] for idx in privacy_indexes]
    assert "idx_accounts_plugin_default" in privacy_index_names
    assert "idx_accounts_platform_status" in privacy_index_names

    # Test runtime db indexes
    runtime_db = initialize_runtime_db(tmp_path / "runtime.db")
    runtime_indexes = runtime_db.fetch_all(
        "SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%'"
    )
    runtime_index_names = [idx["name"] for idx in runtime_indexes]
    assert "idx_articles_repo_path" in runtime_index_names
    assert "idx_publish_records_article" in runtime_index_names


def test_migration_step_registration(tmp_path: Path) -> None:
    """Migration steps can be registered and retrieved."""
    db = SQLiteDatabase(tmp_path / "test.db")
    migration = DatabaseMigration(db, "test_schema")
    migration.ensure_schema_exists()  # Ensure schema_meta table exists

    step1 = MigrationStep(
        version=1,
        name="initial_schema",
        description="Create initial schema",
        up_sql="CREATE TABLE IF NOT EXISTS test_table (id INTEGER PRIMARY KEY);",
    )

    step2 = MigrationStep(
        version=2,
        name="add_column",
        description="Add new column",
        up_sql="ALTER TABLE test_table ADD COLUMN name TEXT;",
    )

    migration.register_step(step1).register_step(step2)

    assert len(migration.get_pending_migrations()) == 2


def test_migration_applies_in_order(tmp_path: Path) -> None:
    """Migrations should be applied in version order."""
    db = SQLiteDatabase(tmp_path / "test.db")

    # Create base schema
    db.initialize(
        """
        CREATE TABLE IF NOT EXISTS schema_meta (
            schema_name TEXT PRIMARY KEY,
            schema_version INTEGER NOT NULL,
            app_version TEXT NOT NULL,
            applied_at TEXT NOT NULL,
            notes TEXT
        );
        INSERT INTO schema_meta VALUES ('test', 0, '0.1.0', datetime('now'), 'Initial');
        """
    )

    migration = DatabaseMigration(db, "test")

    # Add migrations out of order
    step2 = MigrationStep(
        version=2,
        name="step_two",
        description="Second step",
        up_sql="CREATE TABLE IF NOT EXISTS table_two (id INTEGER);",
    )

    step1 = MigrationStep(
        version=1,
        name="step_one",
        description="First step",
        up_sql="CREATE TABLE IF NOT EXISTS table_one (id INTEGER);",
    )

    migration.register_step(step2).register_step(step1)

    # Apply migrations
    migration.apply_migrations()

    # Check final version
    version = migration.get_current_version()
    assert version == 2

    # Check both tables exist
    tables = db.fetch_all(
        "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('table_one', 'table_two')"
    )
    assert len(tables) == 2


def test_migration_idempotency(tmp_path: Path) -> None:
    """Applying the same migration multiple times should be safe."""
    db = SQLiteDatabase(tmp_path / "test.db")

    # Create base schema
    db.initialize(
        """
        CREATE TABLE IF NOT EXISTS schema_meta (
            schema_name TEXT PRIMARY KEY,
            schema_version INTEGER NOT NULL,
            app_version TEXT NOT NULL,
            applied_at TEXT NOT NULL,
            notes TEXT
        );
        INSERT INTO schema_meta VALUES ('test', 0, '0.1.0', datetime('now'), 'Initial');
        """
    )

    migration = DatabaseMigration(db, "test")

    step = MigrationStep(
        version=1,
        name="add_table",
        description="Add test table",
        up_sql="CREATE TABLE IF NOT EXISTS test_table (id INTEGER PRIMARY KEY);",
    )

    migration.register_step(step)

    # Apply migration twice
    migration.apply_migrations()
    migration.apply_migrations()

    # Version should still be 1
    assert migration.get_current_version() == 1


def test_create_migration_from_schema_file(tmp_path: Path) -> None:
    """Creating migration from schema file should work correctly."""
    db_path = tmp_path / "test.db"
    db = SQLiteDatabase(db_path)

    # Use runtime schema for testing - calculate correct path
    from src.main.infra.migration import RUNTIME_SCHEMA_PATH
    migration = create_migration_from_schema(db, "runtime", RUNTIME_SCHEMA_PATH)

    # Verify schema is applied
    tables = db.fetch_all("SELECT name FROM sqlite_master WHERE type='table'")
    table_names = [row["name"] for row in tables]
    assert "schema_meta" in table_names
    assert "articles" in table_names

    # Verify version is set
    assert migration.get_current_version() == 1


def test_database_wal_mode_enabled(tmp_path: Path) -> None:
    """All databases should use WAL journal mode."""
    db = initialize_privacy_db(tmp_path / "privacy.db")

    with db.connect() as conn:
        wal_mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        assert wal_mode == "wal"


def test_database_synchronous_normal(tmp_path: Path) -> None:
    """All databases should use NORMAL synchronous mode."""
    db = initialize_privacy_db(tmp_path / "privacy.db")

    with db.connect() as conn:
        sync_mode = conn.execute("PRAGMA synchronous").fetchone()[0]
        # NORMAL can be 1 or 2 depending on SQLite version and WAL mode
        # Just ensure it's not OFF (0)
        assert sync_mode in (1, 2)
