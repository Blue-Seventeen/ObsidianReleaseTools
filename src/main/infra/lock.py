"""Thread-level keyed locks for platform-side coordination."""

from __future__ import annotations

from contextlib import contextmanager
from threading import RLock
from typing import Iterator


class KeyedLockManager:
    """Manage one lock per logical key."""

    def __init__(self) -> None:
        self._registry_lock = RLock()
        self._locks: dict[str, RLock] = {}

    def _get_lock(self, key: str) -> RLock:
        with self._registry_lock:
            lock = self._locks.get(key)
            if lock is None:
                lock = RLock()
                self._locks[key] = lock
            return lock

    def acquire(self, key: str, timeout: float | None = None) -> bool:
        lock = self._get_lock(key)
        if timeout is None:
            lock.acquire()
            return True
        return lock.acquire(timeout=timeout)

    def release(self, key: str) -> None:
        self._get_lock(key).release()

    @contextmanager
    def hold(self, key: str, timeout: float | None = None) -> Iterator[None]:
        acquired = self.acquire(key, timeout=timeout)
        if not acquired:
            raise TimeoutError(f"Could not acquire lock for key '{key}'.")
        try:
            yield
        finally:
            self.release(key)
