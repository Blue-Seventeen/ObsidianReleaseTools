"""Smoke tests for database initialization and basic operations."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.main.infra import (
    SQLiteDatabase,
    initialize_privacy_db,
    initialize_runtime_db,
    initialize_system_runtime_db,
)


def test_privacy_db_smoke_test(tmp_path: Path) -> None:
    """Smoke test: Privacy database can be initialized and used for basic operations."""
    db_path = tmp_path / "privacy.db"
    db = initialize_privacy_db(db_path)

    # Test basic account insertion
    db.execute(
        """
        INSERT INTO accounts
        (account_id, plugin_id, platform_id, display_name, created_at, updated_at)
        VALUES (?, ?, ?, ?, datetime('now'), datetime('now'))
        """,
        ("acct_001", "plugin-test", "test-platform", "Test Account"),
    )

    # Test basic query
    account = db.fetch_one(
        "SELECT * FROM accounts WHERE account_id = ?", ("acct_001",)
    )
    assert account is not None
    assert account["display_name"] == "Test Account"
    assert account["plugin_id"] == "plugin-test"

    # Test credential insertion with foreign key
    db.execute(
        """
        INSERT INTO account_credentials
        (credential_id, account_id, credential_type, encrypted_payload, encryption_scheme, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, datetime('now'), datetime('now'))
        """,
        ("cred_001", "acct_001", "password", b"encrypted_data", "AES-256-GCM"),
    )

    # Test foreign key relationship
    credential = db.fetch_one(
        "SELECT * FROM account_credentials WHERE credential_id = ?", ("cred_001",)
    )
    assert credential is not None
    assert credential["account_id"] == "acct_001"


def test_system_runtime_db_smoke_test(tmp_path: Path) -> None:
    """Smoke test: System runtime database can be initialized and used for basic operations."""
    db_path = tmp_path / "system_runtime.db"
    db = initialize_system_runtime_db(db_path)

    # Test app state insertion
    db.execute(
        """
        INSERT INTO app_runtime_state
        (service_name, instance_id, status_code, started_at, last_heartbeat_at, updated_at)
        VALUES (?, ?, ?, datetime('now'), datetime('now'), datetime('now'))
        """,
        ("app", "instance-001", "healthy"),
    )

    # Test query
    state = db.fetch_one(
        "SELECT * FROM app_runtime_state WHERE service_name = ?", ("app",)
    )
    assert state is not None
    assert state["status_code"] == "healthy"
    assert state["instance_id"] == "instance-001"

    # Test plugin snapshot insertion
    db.execute(
        """
        INSERT INTO installed_plugin_snapshots
        (plugin_id, display_name, status, scanned_at, updated_at)
        VALUES (?, ?, ?, datetime('now'), datetime('now'))
        """,
        ("plugin-test", "Test Plugin", "active"),
    )

    # Test query
    plugin = db.fetch_one(
        "SELECT * FROM installed_plugin_snapshots WHERE plugin_id = ?", ("plugin-test",)
    )
    assert plugin is not None
    assert plugin["display_name"] == "Test Plugin"
    assert plugin["status"] == "active"


def test_runtime_db_smoke_test(tmp_path: Path) -> None:
    """Smoke test: Runtime database can be initialized and used for basic operations."""
    db_path = tmp_path / "runtime.db"
    db = initialize_runtime_db(db_path)

    # Test repository profile insertion
    db.execute(
        """
        INSERT INTO repository_profile
        (repo_id, repo_name, repo_root, repo_fingerprint, created_at, updated_at)
        VALUES (?, ?, ?, ?, datetime('now'), datetime('now'))
        """,
        ("repo_001", "Test Repository", "/path/to/repo", "fingerprint-123"),
    )

    # Test query
    repo = db.fetch_one(
        "SELECT * FROM repository_profile WHERE repo_id = ?", ("repo_001",)
    )
    assert repo is not None
    assert repo["repo_name"] == "Test Repository"
    assert repo["repo_fingerprint"] == "fingerprint-123"

    # Test article insertion with foreign key
    db.execute(
        """
        INSERT INTO articles
        (article_id, repo_id, current_path, directory_path, title, content_md5, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
        """,
        (
            "article_001",
            "repo_001",
            "/test/article.md",
            "/test",
            "Test Article",
            "md5-hash",
            "draft",
        ),
    )

    # Test foreign key relationship
    article = db.fetch_one(
        "SELECT * FROM articles WHERE article_id = ?", ("article_001",)
    )
    assert article is not None
    assert article["title"] == "Test Article"
    assert article["repo_id"] == "repo_001"


def test_all_databases_independent(tmp_path: Path) -> None:
    """All three databases should work independently without conflicts."""
    # Initialize all three databases
    privacy_db = initialize_privacy_db(tmp_path / "privacy.db")
    system_db = initialize_system_runtime_db(tmp_path / "system_runtime.db")
    runtime_db = initialize_runtime_db(tmp_path / "runtime.db")

    # Verify each has its own schema metadata
    privacy_meta = privacy_db.fetch_one(
        "SELECT * FROM schema_meta WHERE schema_name = ?", ("privacy",)
    )
    system_meta = system_db.fetch_one(
        "SELECT * FROM schema_meta WHERE schema_name = ?", ("system_runtime",)
    )
    runtime_meta = runtime_db.fetch_one(
        "SELECT * FROM schema_meta WHERE schema_name = ?", ("runtime",)
    )

    assert privacy_meta is not None
    assert system_meta is not None
    assert runtime_meta is not None

    # Verify each has different tables
    privacy_tables = privacy_db.fetch_all("SELECT name FROM sqlite_master WHERE type='table'")
    system_tables = system_db.fetch_all("SELECT name FROM sqlite_master WHERE type='table'")
    runtime_tables = runtime_db.fetch_all("SELECT name FROM sqlite_master WHERE type='table'")

    # All should have schema_meta
    assert any(t["name"] == "schema_meta" for t in privacy_tables)
    assert any(t["name"] == "schema_meta" for t in system_tables)
    assert any(t["name"] == "schema_meta" for t in runtime_tables)

    # Privacy db should have accounts table
    assert any(t["name"] == "accounts" for t in privacy_tables)
    assert not any(t["name"] == "accounts" for t in system_tables)
    assert not any(t["name"] == "accounts" for t in runtime_tables)

    # System runtime db should have installed_plugin_snapshots table
    assert not any(t["name"] == "installed_plugin_snapshots" for t in privacy_tables)
    assert any(t["name"] == "installed_plugin_snapshots" for t in system_tables)
    assert not any(t["name"] == "installed_plugin_snapshots" for t in runtime_tables)

    # Runtime db should have articles table
    assert not any(t["name"] == "articles" for t in privacy_tables)
    assert not any(t["name"] == "articles" for t in system_tables)
    assert any(t["name"] == "articles" for t in runtime_tables)


def test_database_version_tracking(tmp_path: Path) -> None:
    """Each database should track its schema version correctly."""
    # Initialize databases
    privacy_db = initialize_privacy_db(tmp_path / "privacy.db")
    system_db = initialize_system_runtime_db(tmp_path / "system_runtime.db")
    runtime_db = initialize_runtime_db(tmp_path / "runtime.db")

    # Check versions
    privacy_version = privacy_db.fetch_one(
        "SELECT schema_version FROM schema_meta WHERE schema_name = ?", ("privacy",)
    )
    system_version = system_db.fetch_one(
        "SELECT schema_version FROM schema_meta WHERE schema_name = ?", ("system_runtime",)
    )
    runtime_version = runtime_db.fetch_one(
        "SELECT schema_version FROM schema_meta WHERE schema_name = ?", ("runtime",)
    )

    assert privacy_version is not None
    assert system_version is not None
    assert runtime_version is not None

    # All should be at version 1
    assert privacy_version["schema_version"] == 1
    assert system_version["schema_version"] == 1
    assert runtime_version["schema_version"] == 1


def test_database_reinitialization_is_safe(tmp_path: Path) -> None:
    """Re-initializing existing databases should be safe and idempotent."""
    db_path = tmp_path / "test.db"

    # Initialize database
    db1 = initialize_privacy_db(db_path)

    # Insert some test data
    db1.execute(
        """
        INSERT INTO accounts
        (account_id, plugin_id, platform_id, display_name, created_at, updated_at)
        VALUES (?, ?, ?, ?, datetime('now'), datetime('now'))
        """,
        ("acct_001", "plugin-test", "test-platform", "Test Account"),
    )

    # Re-initialize the same database
    db2 = initialize_privacy_db(db_path)

    # Data should still be there
    account = db2.fetch_one(
        "SELECT * FROM accounts WHERE account_id = ?", ("acct_001",)
    )
    assert account is not None
    assert account["display_name"] == "Test Account"

    # Schema version should still be 1
    meta = db2.fetch_one(
        "SELECT schema_version FROM schema_meta WHERE schema_name = ?", ("privacy",)
    )
    assert meta["schema_version"] == 1
