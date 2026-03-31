"""Tests for persistent plugin message store."""

import pytest
from pathlib import Path
import tempfile

from src.main.publish.message_store import PluginMessageDBStore
from src.main.plugin_manager.message_bridge import PluginMessageRecord


@pytest.fixture
def temp_db_path():
    """Create a temporary database file."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        yield f.name


@pytest.fixture
def message_store(temp_db_path):
    """Create a message store with a temporary database."""
    Path(temp_db_path).parent.mkdir(parents=True, exist_ok=True)
    return PluginMessageDBStore(runtime_db_path=temp_db_path)


class TestPluginMessageDBStore:
    """Test the persistent SQLite-based plugin message store."""

    def test_upsert_and_get_message(self, message_store):
        """Test inserting and retrieving a message."""
        message = PluginMessageRecord(
            message_id="msg-001",
            plugin_id="plugin-mp.weixin.qq.com",
            account_id="wechat-main",
            task_id="publish-001",
            level="info",
            category="log",
            message="Test message",
            status="pending",
        )

        stored = message_store.upsert_messages([message])
        assert len(stored) == 1
        assert stored[0].message_id == "msg-001"

        retrieved = message_store.get_message("msg-001")
        assert retrieved is not None
        assert retrieved.message_id == "msg-001"
        assert retrieved.plugin_id == "plugin-mp.weixin.qq.com"
        assert retrieved.message == "Test message"

    def test_list_messages_with_filters(self, message_store):
        """Test listing messages with filters."""
        # Create multiple messages
        messages = [
            PluginMessageRecord(
                message_id="msg-001",
                plugin_id="plugin-mp.weixin.qq.com",
                account_id="wechat-main",
                task_id="publish-001",
                level="info",
                message="Info message",
                status="pending",
            ),
            PluginMessageRecord(
                message_id="msg-002",
                plugin_id="plugin-mp.weixin.qq.com",
                account_id="wechat-main",
                task_id="publish-002",
                level="error",
                message="Error message",
                status="pending",
            ),
            PluginMessageRecord(
                message_id="msg-003",
                plugin_id="plugin-mp.weixin.qq.com",
                account_id="wechat-alt",
                task_id="publish-001",
                level="info",
                message="Another info",
                status="acknowledged",
            ),
        ]

        message_store.upsert_messages(messages)

        # List all
        all_messages = message_store.list_messages()
        assert len(all_messages) == 3

        # Filter by plugin_id
        wechat_messages = message_store.list_messages(plugin_id="plugin-mp.weixin.qq.com")
        assert len(wechat_messages) == 3

        # Filter by account_id
        main_messages = message_store.list_messages(account_id="wechat-main")
        assert len(main_messages) == 2

        # Filter by task_id
        task1_messages = message_store.list_messages(task_id="publish-001")
        assert len(task1_messages) == 2

        # Filter by status
        pending_messages = message_store.list_messages(status="pending")
        assert len(pending_messages) == 2

        # Combine filters
        combined = message_store.list_messages(
            account_id="wechat-main",
            task_id="publish-001",
            status="pending",
        )
        assert len(combined) == 1
        assert combined[0].message_id == "msg-001"

    def test_update_message_status(self, message_store):
        """Test updating message status."""
        message = PluginMessageRecord(
            message_id="msg-001",
            plugin_id="plugin-mp.weixin.qq.com",
            message="Test message",
            status="pending",
        )

        message_store.upsert_messages([message])

        updated = message_store.update_message_status(["msg-001"], "acknowledged")
        assert len(updated) == 1
        assert updated[0].status == "acknowledged"

        # Verify in database
        retrieved = message_store.get_message("msg-001")
        assert retrieved.status == "acknowledged"

    def test_cursor_operations(self, message_store):
        """Test cursor storage and retrieval."""
        key = message_store.build_cursor_key(
            plugin_id="plugin-mp.weixin.qq.com",
            account_id="wechat-main",
            task_id="publish-001",
            levels=["info", "error"],
        )

        # Initially no cursor
        assert message_store.get_cursor(key) is None

        # Set cursor
        cursor_value = {"offset": 100, "timestamp": "2026-03-29T10:00:00Z"}
        message_store.set_cursor(key, cursor_value)

        # Get cursor
        retrieved = message_store.get_cursor(key)
        assert retrieved == cursor_value

        # Update cursor
        new_cursor = {"offset": 200, "timestamp": "2026-03-29T10:05:00Z"}
        message_store.set_cursor(key, new_cursor)
        assert message_store.get_cursor(key) == new_cursor

    def test_count_messages(self, message_store):
        """Test counting messages."""
        messages = [
            PluginMessageRecord(
                message_id=f"msg-{i:03d}",
                plugin_id="plugin-mp.weixin.qq.com",
                account_id="wechat-main" if i < 3 else "wechat-alt",
                task_id="publish-001",
                level="error" if i == 0 else "info",
                message=f"Message {i}",
                status="pending" if i < 2 else "acknowledged",
            )
            for i in range(5)
        ]

        message_store.upsert_messages(messages)

        # Count all
        assert message_store.count_messages() == 5

        # Count by account
        assert message_store.count_messages(account_id="wechat-main") == 3
        assert message_store.count_messages(account_id="wechat-alt") == 2

        # Count by status
        assert message_store.count_messages(status="pending") == 2
        assert message_store.count_messages(status="acknowledged") == 3

        # Count by level
        assert message_store.count_messages(level="error") == 1
        assert message_store.count_messages(level="info") == 4

    def test_delete_messages(self, message_store):
        """Test deleting messages."""
        messages = [
            PluginMessageRecord(
                message_id=f"msg-{i:03d}",
                plugin_id="plugin-mp.weixin.qq.com",
                message=f"Message {i}",
            )
            for i in range(3)
        ]

        message_store.upsert_messages(messages)

        # Delete one message
        count = message_store.delete_messages(["msg-000"])
        assert count == 1
        assert message_store.get_message("msg-000") is None
        assert message_store.get_message("msg-001") is not None

        # Delete remaining messages
        count = message_store.delete_messages(["msg-001", "msg-002"])
        assert count == 2
        assert message_store.count_messages() == 0

    def test_clear_old_messages(self, message_store):
        """Test clearing old messages."""
        import datetime

        now = datetime.datetime.now(datetime.timezone.utc)

        messages = [
            PluginMessageRecord(
                message_id=f"msg-{i:03d}",
                plugin_id="plugin-mp.weixin.qq.com",
                message=f"Message {i}",
                created_at=(now - datetime.timedelta(hours=5-i)).isoformat(),
                status="acknowledged" if i < 3 else "pending",
            )
            for i in range(5)
        ]

        message_store.upsert_messages(messages)

        # Messages:
        # msg-000: 5 hours old, acknowledged -> should be cleared
        # msg-001: 4 hours old, acknowledged -> should be cleared
        # msg-002: 3 hours old, acknowledged -> should be cleared
        # msg-003: 2 hours old, pending -> kept (pending)
        # msg-004: 1 hour old, pending -> kept (pending)

        # Clear messages older than 2.5 hours, keep pending
        threshold = (now - datetime.timedelta(hours=2.5)).isoformat()
        count = message_store.clear_old_messages(threshold, keep_status="pending")

        # Should clear msg-000, msg-001, msg-002 (older than 2.5 hours and acknowledged)
        assert count == 3
        assert message_store.get_message("msg-000") is None
        assert message_store.get_message("msg-001") is None
        assert message_store.get_message("msg-002") is None
        assert message_store.get_message("msg-003") is not None  # pending, kept
        assert message_store.get_message("msg-004") is not None  # pending, kept

    def test_message_with_action(self, message_store):
        """Test storing and retrieving messages with actions."""
        action = {
            "callback_name": "open_publish_confirm_page",
            "callback_payload": {"task_id": "publish-001"},
        }

        message = PluginMessageRecord(
            message_id="msg-001",
            plugin_id="plugin-mp.weixin.qq.com",
            level="error",
            category="challenge",
            message="Please confirm",
            action=action,
        )

        message_store.upsert_messages([message])

        retrieved = message_store.get_message("msg-001")
        assert retrieved is not None
        assert retrieved.action == action
        assert retrieved.category == "challenge"
        assert retrieved.level == "error"

    def test_message_with_display(self, message_store):
        """Test storing and retrieving messages with display metadata."""
        display = {
            "title": "Challenge Required",
            "description": "Please scan the QR code",
            "ui_component": "qrcode_scanner",
        }

        message = PluginMessageRecord(
            message_id="msg-001",
            plugin_id="plugin-mp.weixin.qq.com",
            message="Challenge",
            display=display,
        )

        message_store.upsert_messages([message])

        retrieved = message_store.get_message("msg-001")
        assert retrieved is not None
        assert retrieved.display == display

    def test_persistence_across_instances(self, temp_db_path):
        """Test that data persists across store instances."""
        # Create message with first instance
        store1 = PluginMessageDBStore(runtime_db_path=temp_db_path)
        message = PluginMessageRecord(
            message_id="msg-001",
            plugin_id="plugin-mp.weixin.qq.com",
            message="Test message",
        )
        store1.upsert_messages([message])

        # Create new instance and verify message exists
        store2 = PluginMessageDBStore(runtime_db_path=temp_db_path)
        retrieved = store2.get_message("msg-001")
        assert retrieved is not None
        assert retrieved.message_id == "msg-001"
        assert retrieved.message == "Test message"

    def test_auto_generate_message_id(self, message_store):
        """Test that message IDs are auto-generated if empty."""
        message = PluginMessageRecord(
            message_id="",  # Empty ID
            plugin_id="plugin-mp.weixin.qq.com",
            message="Test message",
        )

        stored = message_store.upsert_messages([message])
        assert len(stored) == 1
        assert stored[0].message_id  # Should have a generated ID
        assert stored[0].message_id.startswith("msg-")

        # Can retrieve with generated ID
        retrieved = message_store.get_message(stored[0].message_id)
        assert retrieved is not None