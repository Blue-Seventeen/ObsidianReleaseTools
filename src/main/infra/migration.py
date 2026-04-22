"""Database migration manager for safe schema evolution."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterator

from src.main.infra.db import SQLiteDatabase
from src.main.infra.fs import FileSystemService


@dataclass
class MigrationStep:
    """A single migration step with version metadata."""

    version: int
    name: str
    description: str
    up_sql: str
    down_sql: str | None = None


class DatabaseMigration:
    """Manage database schema migrations safely and repeatably."""

    def __init__(
        self,
        db: SQLiteDatabase,
        schema_name: str,
        fs: FileSystemService | None = None,
    ) -> None:
        self._db = db
        self._schema_name = schema_name
        self._fs = fs or FileSystemService()
        self._steps: list[MigrationStep] = []

    def register_step(self, step: MigrationStep) -> DatabaseMigration:
        """Register a migration step in order."""
        self._steps.append(step)
        return self

    def apply_schema_file(self, schema_path: str | Path) -> None:
        """Apply a complete schema file safely (idempotent)."""
        schema_file = Path(schema_path)
        if not schema_file.exists():
            raise FileNotFoundError(f"Schema file not found: {schema_file}")

        schema_sql = schema_file.read_text(encoding="utf-8")

        # Apply schema using the existing database method which is safe
        with self._db.transaction() as connection:
            # Ensure foreign keys are enabled for this transaction
            connection.execute("PRAGMA foreign_keys = ON")
            connection.executescript(schema_sql)

    def get_current_version(self) -> int:
        """Get the current schema version from database."""
        row = self._db.fetch_one(
            "SELECT schema_version FROM schema_meta WHERE schema_name = ?",
            (self._schema_name,),
        )
        return int(row["schema_version"]) if row else 0

    def get_pending_migrations(self) -> list[MigrationStep]:
        """Get all migrations that haven't been applied yet."""
        current_version = self.get_current_version()
        return [
            step for step in self._steps if step.version > current_version
        ]

    def apply_migrations(self) -> None:
        """Apply all pending migrations in order."""
        pending = self.get_pending_migrations()
        if not pending:
            return

        # Sort by version to ensure correct order
        pending.sort(key=lambda s: s.version)

        for step in pending:
            self._apply_step(step)

    def _apply_step(self, step: MigrationStep) -> None:
        """Apply a single migration step safely."""
        with self._db.transaction() as connection:
            # Execute the migration SQL
            connection.executescript(step.up_sql)

            # Update schema_meta
            connection.execute(
                """
                INSERT OR REPLACE INTO schema_meta
                (schema_name, schema_version, app_version, applied_at, notes)
                VALUES (?, ?, ?, datetime('now'), ?)
                """,
                (self._schema_name, step.version, "0.1.0", step.description),
            )

    def ensure_schema_exists(self) -> None:
        """Ensure the schema_meta table exists."""
        self._db.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_meta (
                schema_name TEXT PRIMARY KEY,
                schema_version INTEGER NOT NULL,
                app_version TEXT NOT NULL,
                applied_at TEXT NOT NULL,
                notes TEXT
            )
            """
        )


def create_migration_from_schema(
    db: SQLiteDatabase,
    schema_name: str,
    schema_path: str | Path,
    fs: FileSystemService | None = None,
) -> DatabaseMigration:
    """Create a migration manager and apply schema file."""
    migration = DatabaseMigration(db, schema_name, fs)
    migration.ensure_schema_exists()
    migration.apply_schema_file(schema_path)
    return migration


# Schema file path constants for easy access
SCHEMA_DIR = Path(__file__).parent.parent.parent.parent / "res" / "schema"

PRIVACY_SCHEMA_PATH = SCHEMA_DIR / "privacy_db_schema.sql"
SYSTEM_RUNTIME_SCHEMA_PATH = SCHEMA_DIR / "system_runtime_db_schema.sql"
RUNTIME_SCHEMA_PATH = SCHEMA_DIR / "runtime_db_schema.sql"


def initialize_privacy_db(
    db_path: str | Path, fs: FileSystemService | None = None
) -> SQLiteDatabase:
    """Initialize privacy database from schema file."""
    db = SQLiteDatabase(db_path)
    migration = create_migration_from_schema(
        db, "privacy", PRIVACY_SCHEMA_PATH, fs
    )

    # Migration: Add daily_quota column to subscriptions if not exists
    try:
        db.execute(
            """
            ALTER TABLE subscriptions ADD COLUMN daily_quota INTEGER NOT NULL DEFAULT 0
            """
        )
    except Exception:
        pass  # Column already exists, ignore error

    return db


def initialize_system_runtime_db(
    db_path: str | Path, fs: FileSystemService | None = None
) -> SQLiteDatabase:
    """Initialize system runtime database from schema file."""
    db = SQLiteDatabase(db_path)
    migration = create_migration_from_schema(
        db, "system_runtime", SYSTEM_RUNTIME_SCHEMA_PATH, fs
    )
    return db


def initialize_runtime_db(
    db_path: str | Path, fs: FileSystemService | None = None
) -> SQLiteDatabase:
    """Initialize repository runtime database from schema file."""
    db = SQLiteDatabase(db_path)
    migration = create_migration_from_schema(
        db, "runtime", RUNTIME_SCHEMA_PATH, fs
    )
    return db
