"""Tests for persistent publish repository."""

import json
import pytest
from pathlib import Path
import tempfile

from src.main.publish.db_repository import PublishDBRepository
from src.main.publish.tasks import (
    STATUS_FAILED,
    STATUS_PENDING,
    STATUS_RUNNING,
    STATUS_SUCCESS,
    STATUS_WAITING_CHALLENGE,
)


@pytest.fixture
def temp_db_path():
    """Create a temporary database file."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        yield f.name
    # Cleanup happens via delete=False and OS temp cleanup


@pytest.fixture
def db_repo(temp_db_path):
    """Create a repository with a temporary database."""
    # Create the directory if it doesn't exist
    Path(temp_db_path).parent.mkdir(parents=True, exist_ok=True)
    return PublishDBRepository(runtime_db_path=temp_db_path)


class TestPublishDBRepository:
    """Test the persistent SQLite-based publish repository."""

    def test_create_and_get_task(self, db_repo):
        """Test creating and retrieving a task."""
        task = db_repo.create_task(
            plugin_id="plugin-mp.weixin.qq.com",
            account_id="wechat-main",
            article_id="art-001",
            publish_mode="auto",
        )

        assert task.task_id
        assert task.plugin_id == "plugin-mp.weixin.qq.com"
        assert task.account_id == "wechat-main"
        assert task.article_id == "art-001"
        assert task.status == STATUS_PENDING
        assert task.history

        # Retrieve the task
        retrieved = db_repo.get_task(task.task_id)
        assert retrieved is not None
        assert retrieved.task_id == task.task_id
        assert retrieved.plugin_id == task.plugin_id

    def test_list_tasks(self, db_repo):
        """Test listing all tasks."""
        task1 = db_repo.create_task(
            plugin_id="plugin-mp.weixin.qq.com",
            account_id="wechat-main",
            article_id="art-001",
        )
        task2 = db_repo.create_task(
            plugin_id="plugin-mp.weixin.qq.com",
            account_id="wechat-main",
            article_id="art-002",
        )

        tasks = db_repo.list_tasks()
        assert len(tasks) == 2
        task_ids = {t.task_id for t in tasks}
        assert task1.task_id in task_ids
        assert task2.task_id in task_ids

    def test_update_task_status(self, db_repo):
        """Test updating task status."""
        task = db_repo.create_task(
            plugin_id="plugin-mp.weixin.qq.com",
            account_id="wechat-main",
            article_id="art-001",
        )

        updated = db_repo.update_task(
            task.task_id,
            status=STATUS_RUNNING,
            history_event="publish_started",
        )

        assert updated.status == STATUS_RUNNING
        assert updated.updated_at > task.updated_at

        # Check history was added
        history = db_repo.get_task_history(task.task_id)
        assert len(history) == 2
        events = {h["event"] for h in history}
        assert "task_created" in events
        assert "publish_started" in events

    def test_update_task_with_challenge(self, db_repo):
        """Test updating task with challenge data."""
        task = db_repo.create_task(
            plugin_id="plugin-mp.weixin.qq.com",
            account_id="wechat-main",
            article_id="art-001",
        )

        challenge = {
            "challenge_id": "qrcode-challenge",
            "type": "qrcode",
            "message": "Please scan QR code",
            "payload": {"qr_url": "https://example.com/qr"},
        }

        updated = db_repo.update_task(
            task.task_id,
            status=STATUS_WAITING_CHALLENGE,
            challenge=challenge,
            challenge_type="qrcode",
        )

        assert updated.status == STATUS_WAITING_CHALLENGE
        assert updated.challenge_type == "qrcode"

        # Check challenge was stored
        challenges = db_repo.get_task_challenges(task.task_id)
        assert len(challenges) == 1
        assert challenges[0]["challenge_type"] == "qrcode"

    def test_create_and_list_records(self, db_repo):
        """Test creating and listing publish records."""
        task = db_repo.create_task(
            plugin_id="plugin-mp.weixin.qq.com",
            account_id="wechat-main",
            article_id="art-001",
        )

        record = db_repo.create_record(
            task_id=task.task_id,
            plugin_id="plugin-mp.weixin.qq.com",
            account_id="wechat-main",
            article_id="art-001",
            status=STATUS_SUCCESS,
            source="publish",
            publish_method="publish",
            platform_article_id="pub-12345",
            result={"ok": True, "url": "https://example.com/article"},
        )

        assert record.record_id
        assert record.task_id == task.task_id
        assert record.platform_article_id == "pub-12345"

        # List records for the task
        records = db_repo.list_records(task_id=task.task_id)
        assert len(records) == 1
        assert records[0].record_id == record.record_id

        # Check addresses
        addresses = db_repo.get_record_addresses(record.record_id)
        assert len(addresses) == 1
        assert addresses[0]["address_type"] == "platform_article_id"
        assert addresses[0]["address_value"] == "pub-12345"

    def test_latest_record(self, db_repo):
        """Test getting the latest record for a task."""
        task = db_repo.create_task(
            plugin_id="plugin-mp.weixin.qq.com",
            account_id="wechat-main",
            article_id="art-001",
        )

        # Create multiple records
        record1 = db_repo.create_record(
            task_id=task.task_id,
            plugin_id="plugin-mp.weixin.qq.com",
            account_id="wechat-main",
            article_id="art-001",
            status=STATUS_RUNNING,
            source="publish",
        )

        record2 = db_repo.create_record(
            task_id=task.task_id,
            plugin_id="plugin-mp.weixin.qq.com",
            account_id="wechat-main",
            article_id="art-001",
            status=STATUS_SUCCESS,
            source="publish",
            platform_article_id="pub-12345",
        )

        latest = db_repo.latest_record(task.task_id)
        assert latest is not None
        assert latest.record_id == record2.record_id
        assert latest.status == STATUS_SUCCESS

    def test_require_task_raises_on_missing(self, db_repo):
        """Test that require_task raises error for missing task."""
        with pytest.raises(Exception):  # PublishTaskNotFoundError
            db_repo.require_task("non-existent-task")

    def test_persistence_across_instances(self, temp_db_path):
        """Test that data persists across repository instances."""
        # Create task with first instance
        repo1 = PublishDBRepository(runtime_db_path=temp_db_path)
        task = repo1.create_task(
            plugin_id="plugin-mp.weixin.qq.com",
            account_id="wechat-main",
            article_id="art-001",
        )
        task_id = task.task_id

        # Create new instance and verify task exists
        repo2 = PublishDBRepository(runtime_db_path=temp_db_path)
        retrieved = repo2.get_task(task_id)
        assert retrieved is not None
        assert retrieved.task_id == task_id
        assert retrieved.plugin_id == "plugin-mp.weixin.qq.com"

    def test_update_task_with_all_fields(self, db_repo):
        """Test updating task with various fields."""
        task = db_repo.create_task(
            plugin_id="plugin-mp.weixin.qq.com",
            account_id="wechat-main",
            article_id="art-001",
        )

        updated = db_repo.update_task(
            task.task_id,
            status=STATUS_RUNNING,
            plugin_task_id="plugin-task-123",
            error_message="Test error",
            request_payload={"test": "payload"},
            account_context={"test": "context"},
            validated_payload={"test": "validated"},
            transformed_content={"html": "<p>test</p>"},
            result={"ok": True},
            metadata={"test": "meta"},
        )

        assert updated.plugin_task_id == "plugin-task-123"
        assert updated.error_message == "Test error"
        assert updated.request_payload == {"test": "payload"}
        assert updated.transformed_content == {"html": "<p>test</p>"}