"""SQLite helpers for lightweight platform-side persistence."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from threading import RLock
from typing import Any, Iterator

from src.main.common.constants import DEFAULT_ENCODING


class SQLiteDatabase:
    """Tiny SQLite wrapper designed for stable service-layer usage."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._lock = RLock()

    @property
    def path(self) -> Path:
        return self._path

    def initialize(self, schema_sql: str | None = None) -> None:
        """Ensure the database file exists and optionally apply schema SQL."""

        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self.transaction() as connection:
            if schema_sql:
                connection.executescript(schema_sql)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Yield a configured SQLite connection."""

        self._path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self._path, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
        finally:
            connection.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Yield a connection and automatically commit or rollback."""

        with self._lock:
            with self.connect() as connection:
                try:
                    yield connection
                    connection.commit()
                except Exception:
                    connection.rollback()
                    raise

    def execute(self, sql: str, parameters: tuple[Any, ...] | list[Any] = ()) -> None:
        """Run a write statement without returning rows."""

        with self.transaction() as connection:
            connection.execute(sql, tuple(parameters))

    def executemany(self, sql: str, rows: list[tuple[Any, ...]] | list[list[Any]]) -> None:
        """Run a batched write statement."""

        with self.transaction() as connection:
            connection.executemany(sql, [tuple(row) for row in rows])

    def fetch_one(self, sql: str, parameters: tuple[Any, ...] | list[Any] = ()) -> dict[str, Any] | None:
        """Return one row as a plain dict."""

        with self.connect() as connection:
            row = connection.execute(sql, tuple(parameters)).fetchone()
        return None if row is None else dict(row)

    def fetch_all(self, sql: str, parameters: tuple[Any, ...] | list[Any] = ()) -> list[dict[str, Any]]:
        """Return all rows as plain dicts."""

        with self.connect() as connection:
            rows = connection.execute(sql, tuple(parameters)).fetchall()
        return [dict(row) for row in rows]

    def execute_script_file(self, path: str | Path) -> None:
        """Apply a `.sql` file to the current database."""

        sql = Path(path).read_text(encoding=DEFAULT_ENCODING)
        self.initialize(schema_sql=sql)
