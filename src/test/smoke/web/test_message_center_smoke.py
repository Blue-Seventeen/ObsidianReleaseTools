"""
Smoke tests for Message Center page API.

Validates that the API returns valid V1 contract-compliant data.
"""

import pytest
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from flask import Flask
from src.main.web.routes.messages import register_message_routes
from src.main.web.routes.utils import api_success


class TestMessageCenterSmoke:
    """Smoke tests for message center page API."""

    @pytest.fixture
    def client(self):
        """Create minimal test client without service initialization."""
        app = Flask(__name__)
        app.config["TESTING"] = True
        app.config["JSON_AS_ASCII"] = False
        # Only register the routes being tested, skip service initialization
        register_message_routes(app)
        return app.test_client()

    def test_page_data_endpoint_exists(self, client):
        """Test GET /api/mock/messages/page-data returns 200."""
        response = client.get("/api/mock/messages/page-data")
        assert response.status_code == 200
        assert response.content_type == "application/json"

    def test_page_data_returns_valid_structure(self, client):
        """Test page data response has required V1 fields."""
        response = client.get("/api/mock/messages/page-data")
        data = response.json

        # Unwrap api_success response: {"ok": true, "data": {...}}
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        # Check required top-level fields
        assert "page" in result
        assert "overviewCards" in result
        assert "filters" in result
        assert "messages" in result
        assert "meta" in result

        # Check page metadata
        page = result["page"]
        assert "title" in page
        assert "subtitle" in page
        assert page["title"] == "消息中心"

        # Check meta field
        meta = result["meta"]
        assert meta["frozenAt"] == "P4-L3"
        assert "schemaVersion" in meta

    def test_overview_cards_structure(self, client):
        """Test overview cards have valid structure."""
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

        # Check card structure
        if len(cards) > 0:
            card = cards[0]
            assert "id" in card
            assert "label" in card
            assert "value" in card
            assert "filterValue" in card

    def test_messages_array_structure(self, client):
        """Test messages array has valid structure."""
        response = client.get("/api/mock/messages/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "messages" in result
        messages = result["messages"]
        assert isinstance(messages, list)

        # Check message structure
        if len(messages) > 0:
            msg = messages[0]
            assert "id" in msg
            assert "title" in msg
            assert "summary" in msg
            assert "tone" in msg
            assert "statusBadge" in msg

    def test_filters_configuration(self, client):
        """Test message filters are properly configured."""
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
        assert isinstance(filters["items"], list)

    def test_interaction_text_present(self, client):
        """Test interaction text configuration exists."""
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

    # Action endpoint tests
    def test_mark_all_read_endpoint(self, client):
        """Test POST /api/mock/messages/mark-all-read."""
        response = client.post("/api/mock/messages/mark-all-read")
        assert response.status_code == 200
        data = response.json
        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data
        assert "message" in result

    def test_clear_all_endpoint(self, client):
        """Test POST /api/mock/messages/clear."""
        response = client.post("/api/mock/messages/clear")
        assert response.status_code == 200
        data = response.json
        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data
        assert "message" in result

    def test_retry_message_endpoint(self, client):
        """Test POST /api/mock/messages/<id>/retry."""
        response = client.post("/api/mock/messages/msg-001/retry")
        assert response.status_code == 200
        data = response.json
        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data
        assert "message" in result

    def test_refresh_qr_endpoint(self, client):
        """Test POST /api/mock/messages/<id>/refresh-qr."""
        response = client.post("/api/mock/messages/msg-001/refresh-qr")
        assert response.status_code == 200
        data = response.json
        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data
        assert "message" in result

    def test_dismiss_message_endpoint(self, client):
        """Test POST /api/mock/messages/<id>/dismiss."""
        response = client.post("/api/mock/messages/msg-001/dismiss")
        assert response.status_code == 200
        data = response.json
        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data
        assert "message" in result

    # Real API endpoint tests (with mocked services)
    def test_real_messages_endpoint_structure(self, client):
        """Test GET /api/messages returns valid V1 structure (real API)."""
        # Mock the services to provide test data
        from src.main.web.routes import messages as routes_module

        class MockPublishService:
            def list_plugin_messages(self, **kwargs):
                return {
                    "ok": True,
                    "messages": [
                        {
                            "message_id": "msg-test-001",
                            "plugin_id": "test-plugin",
                            "level": "error",
                            "category": "publish",
                            "title": "测试错误",
                            "message": "发布失败",
                            "detail": "网络超时",
                            "created_at": "2024-01-15T10:30:00Z",
                            "status": "pending"
                        }
                    ],
                    "total": 1
                }
            def ack_plugin_messages(self, payload):
                return {"ok": True}
            def invoke_action_callback(self, payload):
                return {"ok": True}

        class MockServices:
            publish = MockPublishService()

        original_get_services = routes_module.get_services
        routes_module.get_services = lambda: MockServices()

        try:
            response = client.get("/api/messages")
            assert response.status_code == 200
            data = response.json

            # Unwrap api_success response
            if "ok" in data and "data" in data:
                result = data["data"]
            else:
                result = data

            # Check required top-level fields
            assert "page" in result
            assert "overviewCards" in result
            assert "filters" in result
            assert "messages" in result
            assert "interactionText" in result
            assert "meta" in result

            # Check page metadata
            page = result["page"]
            assert page["title"] == "消息中心"

            # Check overview cards
            cards = result["overviewCards"]
            assert len(cards) == 3
            card_ids = [c["id"] for c in cards]
            assert "all" in card_ids
            assert "unread" in card_ids
            assert "error" in card_ids

            # Check filters
            filters = result["filters"]
            assert filters["defaultValue"] == "all"
            assert len(filters["items"]) >= 5
        finally:
            routes_module.get_services = original_get_services

    def test_real_message_format_conversion(self, client):
        """Test that plugin messages are correctly converted to frontend format."""
        from src.main.web.routes import messages as routes_module

        class MockPublishService:
            def list_plugin_messages(self, **kwargs):
                return {
                    "ok": True,
                    "messages": [
                        {
                            "message_id": "msg-err-001",
                            "plugin_id": "test-plugin",
                            "level": "error",
                            "category": "publish",
                            "title": "发布失败",
                            "message": "文章发布失败：网络超时",
                            "detail": "Connection timeout after 30s",
                            "created_at": "2024-01-15T10:30:00Z",
                            "status": "pending"
                        }
                    ],
                    "total": 1
                }
            def ack_plugin_messages(self, payload):
                return {"ok": True}
            def invoke_action_callback(self, payload):
                return {"ok": True}

        class MockServices:
            publish = MockPublishService()

        original_get_services = routes_module.get_services
        routes_module.get_services = lambda: MockServices()

        try:
            response = client.get("/api/messages")
            assert response.status_code == 200
            data = response.json

            if "ok" in data and "data" in data:
                result = data["data"]
            else:
                result = data

            messages = result["messages"]
            assert len(messages) == 1

            msg = messages[0]
            assert msg["id"] == "msg-err-001"
            assert msg["title"] == "发布失败"
            assert msg["summary"] == "文章发布失败：网络超时"
            assert msg["tone"] == "red"
            assert msg["icon"] == "error"
            assert msg["unread"] is True
            assert "error" in msg["filters"]
            assert "unread" in msg["filters"]

            # Check detail structure
            detail = msg["detail"]
            assert detail["headerTone"] == "red"
            assert detail["headerIcon"] == "error"
            assert detail["errorSection"] is not None
            assert detail["errorSection"]["title"] == "发布失败"
        finally:
            routes_module.get_services = original_get_services

    def test_real_mark_all_read_action(self, client):
        """Test POST /api/messages/mark-all-read (real API)."""
        from src.main.web.routes import messages as routes_module

        class MockPublishService:
            def list_plugin_messages(self, **kwargs):
                return {
                    "ok": True,
                    "messages": [
                        {"message_id": "msg-1", "status": "pending"},
                        {"message_id": "msg-2", "status": "pending"}
                    ],
                    "total": 2
                }
            def ack_plugin_messages(self, payload):
                return {"ok": True}
            def invoke_action_callback(self, payload):
                return {"ok": True}

        class MockServices:
            publish = MockPublishService()

        original_get_services = routes_module.get_services
        routes_module.get_services = lambda: MockServices()

        try:
            response = client.post("/api/messages/mark-all-read")
            assert response.status_code == 200
            data = response.json
            if "ok" in data and "data" in data:
                result = data["data"]
            else:
                result = data
            assert "message" in result
        finally:
            routes_module.get_services = original_get_services

    def test_real_clear_all_action(self, client):
        """Test POST /api/messages/clear (real API)."""
        from src.main.web.routes import messages as routes_module

        class MockPublishService:
            def list_plugin_messages(self, **kwargs):
                return {"ok": True, "messages": [], "total": 0}
            def ack_plugin_messages(self, payload):
                return {"ok": True}
            def invoke_action_callback(self, payload):
                return {"ok": True}

        class MockServices:
            publish = MockPublishService()

        original_get_services = routes_module.get_services
        routes_module.get_services = lambda: MockServices()

        try:
            response = client.post("/api/messages/clear")
            assert response.status_code == 200
            data = response.json
            if "ok" in data and "data" in data:
                result = data["data"]
            else:
                result = data
            assert "message" in result
        finally:
            routes_module.get_services = original_get_services
