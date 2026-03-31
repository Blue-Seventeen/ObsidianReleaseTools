"""Smoke tests for persistent publish module.

These tests verify the basic functionality of the persistent publish
repository and message store with minimal dependencies.
"""

import pytest
import tempfile
from pathlib import Path

from src.main.publish.db_repository import PublishDBRepository
from src.main.publish.message_store import PluginMessageDBStore
from src.main.publish.service import PublishService
from src.main.publish.tasks import STATUS_PENDING, STATUS_SUCCESS


@pytest.fixture
def temp_db():
    """Create a temporary database path."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir) / "test_runtime.db"


@pytest.fixture
def repo_service(temp_db):
    """Create a PublishService with persistent repository."""
    # Mock plugin provider
    class MockPlugin:
        def get_manifest(self):
            return {"name": "test-plugin", "version": "0.1.0"}

        def validate_publish_payload(self, payload):
            return {"ok": True, "result": {}}

        def activate_account(self, payload):
            return {"ok": True, "result": {"account_id": "test-account"}}

        def get_session_state(self):
            return {"logged_in": True}

        def transform_content(self, payload):
            return {"ok": True, "result": {"html": "<p>Test</p>"}}

        def publish(self, payload):
            return {
                "ok": True,
                "result": {
                    "platform_article_id": "test-123",
                    "url": "https://example.com/test",
                },
            }

    plugin_provider = {"test-plugin": MockPlugin()}
    return PublishService(
        plugin_provider=plugin_provider,
        repository=PublishDBRepository(runtime_db_path=temp_db),
        message_store=PluginMessageDBStore(runtime_db_path=temp_db),
    )


class TestPublishModuleSmoke:
    """Smoke tests for publish module persistence."""

    def test_repository_initialization(self, temp_db):
        """Test that repository can be initialized and creates schema."""
        repo = PublishDBRepository(runtime_db_path=temp_db)
        assert repo._db_path == temp_db

        # Verify tables exist by trying to query them
        tasks = repo.list_tasks()
        assert tasks == []

    def test_task_lifecycle(self, temp_db):
        """Test basic task create, update, and retrieve."""
        repo = PublishDBRepository(runtime_db_path=temp_db)

        # Create task
        task = repo.create_task(
            plugin_id="test-plugin",
            account_id="test-account",
            article_id="test-article",
        )
        assert task.task_id
        assert task.status == STATUS_PENDING

        # Update task
        updated = repo.update_task(task.task_id, status=STATUS_SUCCESS)
        assert updated.status == STATUS_SUCCESS

        # Retrieve task
        retrieved = repo.get_task(task.task_id)
        assert retrieved.status == STATUS_SUCCESS

    def test_record_persistence(self, temp_db):
        """Test that records persist across repository instances."""
        # Create task with first instance
        repo1 = PublishDBRepository(runtime_db_path=temp_db)
        task = repo1.create_task(
            plugin_id="test-plugin",
            account_id="test-account",
            article_id="test-article",
        )

        record = repo1.create_record(
            task_id=task.task_id,
            plugin_id="test-plugin",
            account_id="test-account",
            article_id="test-article",
            status=STATUS_SUCCESS,
            source="test",
            platform_article_id="test-123",
        )

        # Verify with second instance
        repo2 = PublishDBRepository(runtime_db_path=temp_db)
        retrieved_record = repo2.get_record(record.record_id)
        assert retrieved_record is not None
        assert retrieved_record.platform_article_id == "test-123"

    def test_message_store_lifecycle(self, temp_db):
        """Test basic message store operations."""
        store = PluginMessageDBStore(runtime_db_path=temp_db)

        from src.main.plugin_manager.message_bridge import PluginMessageRecord

        message = PluginMessageRecord(
            message_id="test-msg-1",
            plugin_id="test-plugin",
            message="Test message",
            level="info",
        )

        # Upsert
        stored = store.upsert_messages([message])
        assert len(stored) == 1

        # Retrieve
        retrieved = store.get_message("test-msg-1")
        assert retrieved is not None
        assert retrieved.message == "Test message"

        # Update status
        updated = store.update_message_status(["test-msg-1"], "acknowledged")
        assert updated[0].status == "acknowledged"

    def test_cursor_persistence(self, temp_db):
        """Test that cursors persist across store instances."""
        from src.main.plugin_manager.message_bridge import PluginMessageRecord

        # First instance sets cursor
        store1 = PluginMessageDBStore(runtime_db_path=temp_db)
        key = store1.build_cursor_key(plugin_id="test-plugin")
        store1.set_cursor(key, {"offset": 100})

        # Second instance retrieves cursor
        store2 = PluginMessageDBStore(runtime_db_path=temp_db)
        retrieved = store2.get_cursor(key)
        assert retrieved == {"offset": 100}

    def test_service_with_persistent_storage(self, repo_service):
        """Test that PublishService works with persistent storage."""
        # Create task
        result = repo_service.create_publish_task({
            "plugin_id": "test-plugin",
            "account_id": "test-account",
            "article_id": "test-article",
        })

        assert result["ok"] is True
        assert "task" in result
        task_id = result["task"]["task_id"]

        # Retrieve task
        retrieved = repo_service.get_task(task_id)
        assert retrieved["ok"] is True
        assert retrieved["task"]["task_id"] == task_id

        # List tasks
        tasks = repo_service.list_tasks()
        assert len(tasks["tasks"]) == 1

    def test_message_operations(self, temp_db):
        """Test message list and filter operations."""
        from src.main.plugin_manager.message_bridge import PluginMessageRecord

        store = PluginMessageDBStore(runtime_db_path=temp_db)

        messages = [
            PluginMessageRecord(
                message_id=f"msg-{i}",
                plugin_id="test-plugin",
                account_id=f"account-{i % 2}",
                level="error" if i == 0 else "info",
                message=f"Message {i}",
            )
            for i in range(5)
        ]

        store.upsert_messages(messages)

        # List all
        all_messages = store.list_messages()
        assert len(all_messages) == 5

        # Filter by account
        account_0 = store.list_messages(account_id="account-0")
        assert len(account_0) == 3

        # Count by level
        error_count = store.count_messages(level="error")
        assert error_count == 1

        info_count = store.count_messages(level="info")
        assert info_count == 4

    def test_database_file_creation(self, temp_db):
        """Test that database file is created correctly."""
        assert not temp_db.exists()

        repo = PublishDBRepository(runtime_db_path=temp_db)
        repo.create_task(
            plugin_id="test",
            account_id="test",
            article_id="test",
        )

        assert temp_db.exists()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
