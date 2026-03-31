"""
Group B Pages Comprehensive Smoke Tests

Tests for resource repository, task queue, and message center pages.
Validates lists, details, actions, and status refresh.
"""

import pytest
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from flask import Flask
from src.main.web.routes.articles import register_article_routes
from src.main.web.routes.publish import register_publish_routes
from src.main.web.routes.messages import register_message_routes
from src.main.web.routes.utils import api_success


class TestGroupBSmoke:
    """Comprehensive smoke tests for Group B pages (Resource Repository, Task Queue, Message Center)."""

    @pytest.fixture
    def client(self):
        """Create minimal test client with all Group B routes."""
        app = Flask(__name__)
        app.config["TESTING"] = True
        app.config["JSON_AS_ASCII"] = False
        # Register all Group B routes
        register_article_routes(app)
        register_publish_routes(app)
        register_message_routes(app)
        return app.test_client()

    # ==================== Resource Repository Tests ====================

    def test_resource_repository_list(self, client):
        """Test resource repository file list is accessible."""
        response = client.get("/api/mock/resource-repository/page-data")
        assert response.status_code == 200
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        # Check files list exists
        assert "files" in result
        files = result["files"]
        assert isinstance(files, list)

        # Check file structure if any files present
        if len(files) > 0:
            file_item = files[0]
            assert "id" in file_item
            assert "name" in file_item
            assert "status" in file_item
            assert "tags" in file_item

    def test_resource_repository_detail(self, client):
        """Test resource repository file detail structure."""
        response = client.get("/api/mock/resource-repository/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        files = result.get("files", [])
        if len(files) > 0:
            file_item = files[0]
            # Check preview data for detail view
            if "preview" in file_item:
                preview = file_item["preview"]
                assert "title" in preview
                assert "contentLines" in preview

            # Check platform targets for detail view
            if "platformTargets" in file_item:
                targets = file_item["platformTargets"]
                assert isinstance(targets, list)

    def test_resource_repository_filters(self, client):
        """Test resource repository filter options."""
        response = client.get("/api/mock/resource-repository/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "filesPanel" in result
        panel = result["filesPanel"]
        assert "filters" in panel

        filters = panel["filters"]
        assert "categories" in filters
        assert "properties" in filters
        assert "statuses" in filters

    def test_resource_repository_tags(self, client):
        """Test resource repository tags panel."""
        response = client.get("/api/mock/resource-repository/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "tagsPanel" in result
        tags_panel = result["tagsPanel"]
        assert "tags" in tags_panel
        assert isinstance(tags_panel["tags"], list)

    def test_resource_repository_directory_browser(self, client):
        """Test resource repository directory browser structure."""
        response = client.get("/api/mock/resource-repository/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "directoryBrowser" in result
        browser = result["directoryBrowser"]
        assert "nodes" in browser
        assert "rootLabel" in browser

    # ==================== Task Queue Tests ====================

    def test_task_queue_running_list(self, client):
        """Test task queue running tasks list."""
        response = client.get("/api/mock/tasks/page-data")
        assert response.status_code == 200
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "tasks" in result
        tasks = result["tasks"]
        assert "running" in tasks
        assert isinstance(tasks["running"], list)

        # Check running task structure
        if len(tasks["running"]) > 0:
            task = tasks["running"][0]
            assert "id" in task
            assert "title" in task
            assert "progress" in task
            assert 0 <= task["progress"] <= 100

    def test_task_queue_pending_list(self, client):
        """Test task queue pending tasks list."""
        response = client.get("/api/mock/tasks/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "tasks" in result
        tasks = result["tasks"]
        assert "pending" in tasks
        assert isinstance(tasks["pending"], list)

    def test_task_queue_status(self, client):
        """Test task queue status indicators."""
        response = client.get("/api/mock/tasks/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "queueOverview" in result
        overview = result["queueOverview"]
        assert "status" in overview

        status = overview["status"]
        assert "isPaused" in status
        assert "text" in status
        assert "activeWorkers" in status
        assert "maxWorkers" in status

    def test_task_queue_platform_loads(self, client):
        """Test task queue platform loads for status refresh."""
        response = client.get("/api/mock/tasks/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "platformLoads" in result
        loads = result["platformLoads"]
        assert isinstance(loads, list)

        if len(loads) > 0:
            load = loads[0]
            assert "name" in load
            assert "usagePercent" in load

    def test_task_queue_recent_completed(self, client):
        """Test task queue recent completed tasks."""
        response = client.get("/api/mock/tasks/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "recentCompleted" in result
        completed = result["recentCompleted"]
        assert isinstance(completed, list)

        if len(completed) > 0:
            item = completed[0]
            assert "id" in item
            assert "result" in item
            assert "platform" in item

    def test_task_queue_filters(self, client):
        """Test task queue filter options."""
        response = client.get("/api/mock/tasks/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "filters" in result
        filters = result["filters"]
        assert "defaultValue" in filters
        assert "items" in filters

    # ==================== Message Center Tests ====================

    def test_message_center_list(self, client):
        """Test message center messages list."""
        response = client.get("/api/mock/messages/page-data")
        assert response.status_code == 200
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "messages" in result
        messages = result["messages"]
        assert isinstance(messages, list)

        if len(messages) > 0:
            msg = messages[0]
            assert "id" in msg
            assert "title" in msg
            assert "summary" in msg
            assert "tone" in msg
            assert "unread" in msg

    def test_message_center_detail(self, client):
        """Test message center message detail structure."""
        response = client.get("/api/mock/messages/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        messages = result.get("messages", [])
        if len(messages) > 0:
            msg = messages[0]
            if "detail" in msg:
                detail = msg["detail"]
                assert "actions" in detail
                assert "primaryLabel" in detail["actions"]

    def test_message_center_overview_cards(self, client):
        """Test message center overview cards for status display."""
        response = client.get("/api/mock/messages/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "overviewCards" in result
        cards = result["overviewCards"]
        assert isinstance(cards, list)

        if len(cards) > 0:
            card = cards[0]
            assert "id" in card
            assert "label" in card
            assert "value" in card
            assert "filterValue" in card

    def test_message_center_filters(self, client):
        """Test message center filter options."""
        response = client.get("/api/mock/messages/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "filters" in result
        filters = result["filters"]
        assert "defaultValue" in filters
        assert "items" in filters

    def test_message_center_interaction_text(self, client):
        """Test message center interaction text for UI labels."""
        response = client.get("/api/mock/messages/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "interactionText" in result
        interaction = result["interactionText"]
        assert "loadingText" in interaction
        assert "clearConfirm" in interaction
        assert "deleteConfirm" in interaction

    # ==================== Message Center Action Tests ====================

    def test_message_mark_all_read_action(self, client):
        """Test mark all messages as read action."""
        response = client.post("/api/mock/messages/mark-all-read")
        assert response.status_code == 200
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "message" in result

    def test_message_clear_all_action(self, client):
        """Test clear all messages action."""
        response = client.post("/api/mock/messages/clear")
        assert response.status_code == 200
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "message" in result

    def test_message_retry_action(self, client):
        """Test retry failed message action."""
        response = client.post("/api/mock/messages/msg-001/retry")
        assert response.status_code == 200
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "message" in result

    def test_message_dismiss_action(self, client):
        """Test dismiss message action."""
        response = client.post("/api/mock/messages/msg-001/dismiss")
        assert response.status_code == 200
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "message" in result

    def test_message_refresh_qr_action(self, client):
        """Test refresh QR code action."""
        response = client.post("/api/mock/messages/msg-001/refresh-qr")
        assert response.status_code == 200
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "message" in result

    # ==================== Meta and Contract Tests ====================

    def test_resource_repository_meta(self, client):
        """Test resource repository meta information."""
        response = client.get("/api/mock/resource-repository/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "meta" in result
        meta = result["meta"]
        assert meta["frozenAt"] == "P4-L3"
        assert "schemaVersion" in meta

    def test_task_queue_meta(self, client):
        """Test task queue meta information."""
        response = client.get("/api/mock/tasks/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "meta" in result
        meta = result["meta"]
        assert meta["frozenAt"] == "P4-L3"
        assert "schemaVersion" in meta

    def test_message_center_meta(self, client):
        """Test message center meta information."""
        response = client.get("/api/mock/messages/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "meta" in result
        meta = result["meta"]
        assert meta["frozenAt"] == "P4-L3"
        assert "schemaVersion" in meta
