"""Shared message queue storage for the test message generator plugin.

This module provides a file-based message queue that can be shared between
the plugin instance loaded by the platform and the standalone web console.
"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4


def _get_storage_path() -> Path:
    """Get the path to the shared message storage file."""
    # Use a fixed location relative to the plugin directory
    # shared_queue.py is in: src/test/fixtures/plugins/plugin-test-message-generator/src/
    # We want: src/test/fixtures/plugins/plugin-test-message-generator/data/
    plugin_dir = Path(__file__).resolve().parent.parent  # Go up from src/ to plugin dir
    data_dir = plugin_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "message_queue.json"


def _new_message_id() -> str:
    """Generate a unique message ID."""
    return f"test-msg-{uuid4().hex[:12]}"


def _new_timestamp() -> str:
    """Generate an ISO format timestamp."""
    return datetime.now(timezone.utc).isoformat()


class SharedMessageQueue:
    """File-based shared message queue for the test plugin.

    This class provides thread-safe access to a JSON file that stores
    all messages, allowing multiple plugin instances to share the same queue.
    """

    _instance: SharedMessageQueue | None = None
    _lock = threading.RLock()

    def __new__(cls) -> SharedMessageQueue:
        """Singleton pattern to ensure all instances share the same data."""
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self) -> None:
        """Initialize the shared message queue."""
        if self._initialized:
            return

        self._storage_path = _get_storage_path()
        self._local_lock = threading.RLock()
        self._initialized = True

    def _read_queue(self) -> dict[str, Any]:
        """Read the queue from the file."""
        try:
            if self._storage_path.exists():
                with open(self._storage_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return data
        except (json.JSONDecodeError, IOError):
            pass
        return {"messages": [], "counter": 0}

    def _write_queue(self, data: dict[str, Any]) -> None:
        """Write the queue to the file."""
        with open(self._storage_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def get_messages(self) -> list[dict[str, Any]]:
        """Get all messages from the queue."""
        with self._local_lock:
            data = self._read_queue()
            return list(data.get("messages", []))

    def add_message(self, message: dict[str, Any]) -> str:
        """Add a message to the queue and return its ID."""
        with self._local_lock:
            data = self._read_queue()
            messages = data.get("messages", [])
            counter = data.get("counter", 0) + 1

            # Ensure message has an ID
            message_id = message.get("message_id") or _new_message_id()
            message["message_id"] = message_id

            # Ensure message has timestamp
            if not message.get("created_at"):
                message["created_at"] = _new_timestamp()

            # Ensure message has status
            if not message.get("status"):
                message["status"] = "pending"

            messages.append(message)
            data["messages"] = messages
            data["counter"] = counter
            self._write_queue(data)

            return message_id

    def add_messages(self, new_messages: list[dict[str, Any]]) -> list[str]:
        """Add multiple messages and return their IDs."""
        ids = []
        for msg in new_messages:
            ids.append(self.add_message(msg))
        return ids

    def update_status(self, message_ids: list[str], status: str) -> list[str]:
        """Update status for multiple messages."""
        with self._local_lock:
            data = self._read_queue()
            messages = data.get("messages", [])
            updated = []

            for msg in messages:
                if msg.get("message_id") in message_ids:
                    msg["status"] = status
                    updated.append(msg.get("message_id"))

            data["messages"] = messages
            self._write_queue(data)
            return updated

    def update_message(self, message: dict[str, Any]) -> bool:
        """Update a message in the queue.

        Args:
            message: The message dict with updated fields (must contain message_id)

        Returns:
            True if updated, False if not found
        """
        with self._local_lock:
            data = self._read_queue()
            messages = data.get("messages", [])
            message_id = message.get("message_id")

            for i, msg in enumerate(messages):
                if msg.get("message_id") == message_id:
                    # Update the message in place
                    messages[i] = message
                    data["messages"] = messages
                    self._write_queue(data)
                    return True

            return False

    def delete_message(self, message_id: str) -> bool:
        """Delete a message from the queue.

        Args:
            message_id: The message ID to delete

        Returns:
            True if deleted, False if not found
        """
        with self._local_lock:
            data = self._read_queue()
            messages = data.get("messages", [])
            original_count = len(messages)

            messages = [m for m in messages if m.get("message_id") != message_id]

            if len(messages) < original_count:
                data["messages"] = messages
                self._write_queue(data)
                return True

            return False

    def clear(self) -> int:
        """Clear all messages and return the count cleared."""
        with self._local_lock:
            data = self._read_queue()
            count = len(data.get("messages", []))
            data["messages"] = []
            data["counter"] = 0
            self._write_queue(data)
            return count

    def get_count(self) -> int:
        """Get the total message count."""
        with self._local_lock:
            data = self._read_queue()
            return len(data.get("messages", []))

    def get_counter(self) -> int:
        """Get the message counter."""
        with self._local_lock:
            data = self._read_queue()
            return data.get("counter", 0)


# Global shared instance
_shared_queue: SharedMessageQueue | None = None


def get_shared_queue() -> SharedMessageQueue:
    """Get the global shared message queue instance."""
    global _shared_queue
    if _shared_queue is None:
        _shared_queue = SharedMessageQueue()
    return _shared_queue


__all__ = ["SharedMessageQueue", "get_shared_queue", "_new_message_id", "_new_timestamp"]
