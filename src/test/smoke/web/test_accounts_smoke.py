"""Smoke tests for accounts API.

These tests verify basic functionality and integration points.
"""

from __future__ import annotations

import json

import pytest


class TestAccountsSmoke:
    """Smoke tests for accounts API."""

    @pytest.fixture
    def app(self):
        """Create Flask app with all routes registered."""
        from flask import Flask
        from src.main.services import get_app_services
        from src.main.web.routes import register_platform_routes

        app = Flask(__name__)
        app.config["TESTING"] = True

        # Register all platform routes
        register_platform_routes(app)

        # Initialize services
        with app.app_context():
            get_app_services(app)

        return app

    @pytest.fixture
    def client(self, app):
        """Create test client."""
        return app.test_client()

    def test_accounts_page_data_endpoint_exists(self, client):
        """Test /api/accounts/page-data endpoint exists and responds."""
        response = client.get("/api/accounts/page-data")
        assert response.status_code == 200

        data = response.get_json()
        assert "ok" in data

    def test_accounts_list_endpoint_exists(self, client):
        """Test /api/accounts endpoint exists and responds."""
        response = client.get("/api/accounts")
        assert response.status_code == 200

        data = response.get_json()
        assert "ok" in data

    def test_accounts_list_by_plugin_endpoint_exists(self, client):
        """Test /api/accounts?plugin_id=xxx endpoint exists."""
        response = client.get("/api/accounts?plugin_id=test_plugin")
        # Should respond even if plugin doesn't exist
        assert response.status_code in [200, 400, 404]

        data = response.get_json()
        assert "ok" in data

    def test_accounts_create_endpoint_exists(self, client):
        """Test POST /api/accounts endpoint exists."""
        payload = {
            "plugin_id": "test_plugin",
            "account_id": "test_account",
            "display_name": "测试账号"
        }

        response = client.post(
            "/api/accounts",
            data=json.dumps(payload),
            content_type="application/json"
        )

        # Should accept the request (may fail validation)
        assert response.status_code in [201, 400, 500]

        data = response.get_json()
        assert "ok" in data

    def test_accounts_detail_endpoint_exists(self, client):
        """Test GET /api/accounts/<pid>/<aid> endpoint exists."""
        response = client.get("/api/accounts/test_plugin/test_account")
        # Should respond even if account doesn't exist
        assert response.status_code in [200, 404, 500]

        data = response.get_json()
        assert "ok" in data

    def test_accounts_delete_endpoint_exists(self, client):
        """Test DELETE /api/accounts/<pid>/<aid> endpoint exists."""
        response = client.delete("/api/accounts/test_plugin/test_account")
        # Should respond even if account doesn't exist
        assert response.status_code in [200, 404, 500]

        data = response.get_json()
        assert "ok" in data

    def test_accounts_activate_endpoint_exists(self, client):
        """Test POST /api/accounts/<pid>/<aid>/activate endpoint exists."""
        response = client.post("/api/accounts/test_plugin/test_account/activate")
        # Should respond even if account doesn't exist
        assert response.status_code in [200, 400, 500]

        data = response.get_json()
        assert "ok" in data

    def test_accounts_set_default_endpoint_exists(self, client):
        """Test POST /api/accounts/<pid>/<aid>/default endpoint exists."""
        response = client.post("/api/accounts/test_plugin/test_account/default")
        # Should respond even if account doesn't exist
        assert response.status_code in [200, 400, 500]

        data = response.get_json()
        assert "ok" in data

    def test_accounts_session_refresh_endpoint_exists(self, client):
        """Test POST /api/accounts/<pid>/<aid>/session-refresh endpoint exists."""
        payload = {"session_summary": {"status": "active"}}

        response = client.post(
            "/api/accounts/test_plugin/test_account/session-refresh",
            data=json.dumps(payload),
            content_type="application/json"
        )
        # Should respond even if account doesn't exist
        assert response.status_code in [200, 400, 500]

        data = response.get_json()
        assert "ok" in data

    def test_accounts_page_data_contains_required_fields(self, client):
        """Test /api/accounts/page-data contains all required UI fields."""
        response = client.get("/api/accounts/page-data")
        assert response.status_code == 200

        data = response.get_json()
        assert data["ok"] is True

        page_data = data["data"]

        # Check for UI-critical fields
        assert "page" in page_data
        assert "platformCatalog" in page_data
        assert "table" in page_data
        assert "addModal" in page_data

        # Check for nested structure integrity
        assert "items" in page_data["platformCatalog"]
        assert "columns" in page_data["table"]
        assert "accounts" in page_data["table"]

    def test_accounts_response_wrapper_consistency(self, client):
        """Test all accounts endpoints use consistent response wrapper."""
        endpoints = [
            "/api/accounts",
            "/api/accounts?plugin_id=test",
        ]

        for endpoint in endpoints:
            response = client.get(endpoint)
            data = response.get_json()

            # All responses should have ok field
            assert "ok" in data, f"Missing 'ok' field in response from {endpoint}"

            # If ok is True, should have data field
            if data.get("ok"):
                assert "data" in data, f"Missing 'data' field in successful response from {endpoint}"

            # If ok is False, should have error field
            else:
                assert "error" in data, f"Missing 'error' field in failed response from {endpoint}"

    def test_accounts_page_routes_registered(self, client):
        """Test accounts page routes are registered in console routes."""
        # These routes should return HTML pages
        page_routes = [
            "/accounts",
            "/accounts/test_plugin",
            "/accounts/test_plugin/test_account",
        ]

        for route in page_routes:
            response = client.get(route)
            # Should return HTML or redirect
            assert response.status_code in [200, 302, 404]
            # HTML responses have content-type
            if response.status_code == 200:
                content_type = response.content_type
                assert "html" in content_type or "text/html" in content_type


class TestAccountsIntegration:
    """Integration tests for accounts with other services."""

    @pytest.fixture
    def app(self):
        """Create Flask app with services."""
        from flask import Flask
        from src.main.services import get_app_services
        from src.main.web.routes import register_platform_routes

        app = Flask(__name__)
        app.config["TESTING"] = True

        register_platform_routes(app)

        with app.app_context():
            get_app_services(app)

        return app

    @pytest.fixture
    def client(self, app):
        """Create test client."""
        return app.test_client()

    def test_accounts_depends_on_plugin_manager(self, client):
        """Test accounts API integrates with plugin manager."""
        # Get plugins first
        response = client.get("/api/plugins")
        assert response.status_code == 200

        plugins_data = response.get_json()
        assert plugins_data["ok"] is True

        # Then get accounts - should reference plugins
        response = client.get("/api/accounts/page-data")
        assert response.status_code == 200

        page_data = response.get_json()
        assert page_data["ok"] is True

        # Platform catalog should be populated
        platform_catalog = page_data["data"]["platformCatalog"]
        assert isinstance(platform_catalog.get("items"), list)

    def test_accounts_service_initialization(self, client):
        """Test accounts service is properly initialized."""
        response = client.get("/api/accounts")

        # Should not error due to service unavailability
        assert response.status_code in [200, 500]

        data = response.get_json()
        assert "ok" in data

        # If error, should have proper error structure
        if not data["ok"] and response.status_code == 500:
            assert "error" in data
            assert "message" in data["error"]
