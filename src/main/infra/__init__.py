"""Infrastructure adapters for storage, browser automation, and files."""

from src.main.infra.cache import InMemoryCache
from src.main.infra.db import SQLiteDatabase
from src.main.infra.fs import FileSystemService
from src.main.infra.lock import KeyedLockManager
from src.main.infra.logging import configure_logging
from src.main.infra.migration import (
    DatabaseMigration,
    MigrationStep,
    create_migration_from_schema,
    initialize_privacy_db,
    initialize_runtime_db,
    initialize_system_runtime_db,
)
from src.main.infra.scheduler import ScheduledTask, SimpleScheduler

__all__ = [
    "SQLiteDatabase",
    "FileSystemService",
    "configure_logging",
    "InMemoryCache",
    "KeyedLockManager",
    "ScheduledTask",
    "SimpleScheduler",
    "DatabaseMigration",
    "MigrationStep",
    "create_migration_from_schema",
    "initialize_privacy_db",
    "initialize_runtime_db",
    "initialize_system_runtime_db",
]
