"""Simple timer-based scheduler for delayed platform tasks."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Callable


@dataclass
class ScheduledTask:
    name: str
    run_at: datetime
    timer: threading.Timer = field(repr=False)
    cancelled: bool = False


class SimpleScheduler:
    """Minimal one-shot scheduler backed by ``threading.Timer``."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._tasks: dict[str, ScheduledTask] = {}

    def schedule_once(
        self,
        name: str,
        delay_seconds: float,
        callback: Callable[..., Any],
        *args: Any,
        **kwargs: Any,
    ) -> ScheduledTask:
        """Schedule a callback to run once after the given delay."""

        def _run() -> None:
            try:
                callback(*args, **kwargs)
            finally:
                with self._lock:
                    self._tasks.pop(name, None)

        timer = threading.Timer(delay_seconds, _run)
        timer.daemon = True
        task = ScheduledTask(
            name=name,
            run_at=datetime.now() + timedelta(seconds=delay_seconds),
            timer=timer,
        )
        with self._lock:
            if name in self._tasks:
                self.cancel(name)
            self._tasks[name] = task
        timer.start()
        return task

    def cancel(self, name: str) -> bool:
        """Cancel a scheduled task if it still exists."""

        with self._lock:
            task = self._tasks.pop(name, None)
        if task is None:
            return False
        task.cancelled = True
        task.timer.cancel()
        return True

    def list_tasks(self) -> list[dict[str, Any]]:
        """Return the current scheduled task summaries."""

        with self._lock:
            tasks = list(self._tasks.values())
        return [
            {
                "name": task.name,
                "run_at": task.run_at.isoformat(),
                "cancelled": task.cancelled,
            }
            for task in tasks
        ]

    def shutdown(self) -> None:
        """Cancel all remaining tasks."""

        with self._lock:
            names = list(self._tasks.keys())
        for name in names:
            self.cancel(name)
