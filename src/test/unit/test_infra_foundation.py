from __future__ import annotations

import logging
import threading
from pathlib import Path

from src.main.infra.cache import InMemoryCache
from src.main.infra.db import SQLiteDatabase
from src.main.infra.fs import FileSystemService
from src.main.infra.lock import KeyedLockManager
from src.main.infra.logging import configure_logging
from src.main.infra.scheduler import SimpleScheduler


def test_sqlite_database_initializes_and_fetches_rows(tmp_path: Path) -> None:
    database = SQLiteDatabase(tmp_path / "test.db")
    database.initialize(
        """
        CREATE TABLE IF NOT EXISTS sample (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        );
        """
    )

    database.execute("INSERT INTO sample (name) VALUES (?)", ("demo",))
    row = database.fetch_one("SELECT id, name FROM sample WHERE name = ?", ("demo",))
    rows = database.fetch_all("SELECT name FROM sample")

    assert row is not None
    assert row["name"] == "demo"
    assert rows == [{"name": "demo"}]


def test_file_system_service_writes_reads_and_hashes(tmp_path: Path) -> None:
    fs = FileSystemService()
    target = tmp_path / "nested" / "sample.txt"

    fs.write_text(target, "hello world")
    atomic_target = tmp_path / "nested" / "atomic.txt"
    fs.atomic_write_text(atomic_target, "atomic")

    assert fs.exists(target) is True
    assert fs.read_text(target) == "hello world"
    assert fs.read_text(atomic_target) == "atomic"
    assert fs.compute_md5(target) == "5eb63bbbe01eeed093cb22bb8f5acdc3"


def test_in_memory_cache_supports_ttl() -> None:
    cache = InMemoryCache()
    cache.set("alive", "value", ttl_seconds=0.1)

    assert cache.get("alive") == "value"

    threading.Event().wait(0.2)

    assert cache.get("alive") is None


def test_keyed_lock_manager_context_manager() -> None:
    manager = KeyedLockManager()

    with manager.hold("article:demo"):
        assert manager.acquire("other-key", timeout=0.01) is True
        manager.release("other-key")


def test_scheduler_runs_callback_once() -> None:
    event = threading.Event()
    scheduler = SimpleScheduler()

    scheduler.schedule_once("demo-task", 0.05, event.set)

    assert event.wait(1.0) is True
    assert scheduler.list_tasks() == []


def test_configure_logging_returns_named_logger(tmp_path: Path) -> None:
    log_file = tmp_path / "logs" / "app.log"
    logger = configure_logging(logger_name="ws01-test", level=logging.DEBUG, log_file=log_file)
    logger.debug("foundation test")

    assert logger.name == "ws01-test"
    assert log_file.exists() is True
