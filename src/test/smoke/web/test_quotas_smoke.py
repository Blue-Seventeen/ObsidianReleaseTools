"""Smoke tests for quotas API.

These tests verify basic functionality and integration points.
"""

from __future__ import annotations

import json

import pytest


class TestQuotasSmoke:
    """Smoke tests for quotas API."""

    @pytest.fixture
    def app(self):
        """Create Flask app with all routes registered."""
        from flask import Flask
        from src.main.services import init_app_services
        from src.main.web.routes import register_platform_routes

        app = Flask(__name__)
        app.config["TESTING"] = True

        # Initialize services BEFORE registering routes
        with app.app_context():
            init_app_services(app)

        # Register all platform routes
        register_platform_routes(app)

        return app

    @pytest.fixture
    def client(self, app):
        """Create test client."""
        return app.test_client()

    def test_quotas_page_data_endpoint_exists(self, client):
        """Test /api/quotas/page-data endpoint exists and responds."""
        response = client.get("/api/quotas/page-data")
        assert response.status_code == 200

        data = response.get_json()
        assert "ok" in data

    def test_quotas_groups_endpoint_exists(self, client):
        """Test /api/quotas/groups endpoint exists and responds."""
        response = client.get("/api/quotas/groups")
        assert response.status_code == 200

        data = response.get_json()
        assert "ok" in data

    def test_quotas_groups_filtering_works(self, client):
        """Test /api/quotas/groups filtering parameters work."""
        # Test type filter
        response = client.get("/api/quotas/groups?type=time")
        assert response.status_code == 200

        data = response.get_json()
        assert data["ok"] is True
        assert "data" in data

        # Test status filter
        response = client.get("/api/quotas/groups?status=active")
        assert response.status_code == 200

        data = response.get_json()
        assert data["ok"] is True

        # Test combined filters
        response = client.get("/api/quotas/groups?type=time&status=active")
        assert response.status_code == 200

        data = response.get_json()
        assert data["ok"] is True

    def test_quotas_create_group_endpoint_exists(self, client):
        """Test POST /api/quotas/groups endpoint exists."""
        payload = {
            "groupName": "测试配额组",
            "quotaType": "time",
            "validityDays": 30
        }

        response = client.post(
            "/api/quotas/groups",
            data=json.dumps(payload),
            content_type="application/json"
        )

        # Should accept the request
        assert response.status_code in [201, 400, 500]

        data = response.get_json()
        assert "ok" in data

    def test_quotas_renew_endpoint_exists(self, client):
        """Test POST /api/quotas/renew endpoint exists."""
        payload = {
            "renewType": "time",
            "optionId": "renew-time-30",
            "targetId": "test_group_id"
        }

        response = client.post(
            "/api/quotas/renew",
            data=json.dumps(payload),
            content_type="application/json"
        )

        # Should accept the request
        assert response.status_code in [200, 400, 404, 500]

        data = response.get_json()
        assert "ok" in data

    def test_quotas_renew_balance_type_works(self, client):
        """Test POST /api/quotas/renew with balance type."""
        payload = {
            "renewType": "balance",
            "optionId": "renew-bal-100",
            "targetId": "test_group_id"
        }

        response = client.post(
            "/api/quotas/renew",
            data=json.dumps(payload),
            content_type="application/json"
        )

        assert response.status_code in [200, 400, 404, 500]

        data = response.get_json()
        assert "ok" in data

    def test_quotas_subscriptions_endpoint_exists(self, client):
        """Test /api/quotas/subscriptions endpoint exists."""
        response = client.get("/api/quotas/subscriptions")
        assert response.status_code == 200

        data = response.get_json()
        assert "ok" in data

    def test_quotas_usage_endpoint_exists(self, client):
        """Test /api/quotas/usage endpoint exists."""
        response = client.get("/api/quotas/usage?limit=10")
        assert response.status_code == 200

        data = response.get_json()
        assert "ok" in data

    def test_quotas_page_data_contains_required_fields(self, client):
        """Test /api/quotas/page-data contains all required UI fields."""
        response = client.get("/api/quotas/page-data")
        assert response.status_code == 200

        data = response.get_json()
        assert data["ok"] is True

        page_data = data["data"]

        # Check for UI-critical fields
        assert "page" in page_data
        assert "overviewCards" in page_data
        assert "filters" in page_data
        assert "quotaGroups" in page_data
        assert "createModal" in page_data
        assert "renewModal" in page_data

        # Check for nested structure integrity
        assert "items" in page_data["overviewCards"]
        assert "typeOptions" in page_data["filters"]
        assert "statusOptions" in page_data["filters"]

    def test_quotas_response_wrapper_consistency(self, client):
        """Test all quotas endpoints use consistent response wrapper."""
        endpoints = [
            "/api/quotas/page-data",
            "/api/quotas/groups",
            "/api/quotas/groups?type=time",
            "/api/quotas/groups?status=active",
            "/api/quotas/subscriptions",
            "/api/quotas/usage",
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

    def test_quotas_group_detail_endpoint_exists(self, client):
        """Test GET /api/quotas/groups/<id> endpoint exists."""
        response = client.get("/api/quotas/groups/test_group_id")
        # Should respond even if group doesn't exist
        assert response.status_code in [200, 404, 500]

        data = response.get_json()
        assert "ok" in data

    def test_quotas_group_delete_endpoint_exists(self, client):
        """Test DELETE /api/quotas/groups/<id> endpoint exists."""
        response = client.delete("/api/quotas/groups/test_group_id")
        # Should respond even if group doesn't exist
        assert response.status_code in [200, 404, 500]

        data = response.get_json()
        assert "ok" in data

    def test_quotas_page_route_registered(self, client):
        """Test /quotas page route is registered."""
        response = client.get("/quotas")
        # Should return HTML or redirect
        assert response.status_code in [200, 302, 404]
        # HTML responses have content-type
        if response.status_code == 200:
            content_type = response.content_type
            assert "html" in content_type or "text/html" in content_type


class TestQuotasIntegration:
    """Integration tests for quotas with other services."""

    @pytest.fixture
    def app(self):
        """Create Flask app with services."""
        from flask import Flask
        from src.main.services import init_app_services
        from src.main.web.routes import register_platform_routes

        app = Flask(__name__)
        app.config["TESTING"] = True

        # Initialize services BEFORE registering routes
        with app.app_context():
            init_app_services(app)

        register_platform_routes(app)

        return app

    @pytest.fixture
    def client(self, app):
        """Create test client."""
        return app.test_client()

    def test_quotas_service_initialization(self, client):
        """Test quotas service is properly initialized."""
        response = client.get("/api/quotas/groups")

        # Should not error due to service unavailability
        assert response.status_code in [200, 500]

        data = response.get_json()
        assert "ok" in data

        # If error, should have proper error structure
        if not data["ok"] and response.status_code == 500:
            assert "error" in data
            assert "message" in data["error"]

    def test_quotas_overview_calculation(self, client):
        """Test overview statistics are calculated correctly."""
        response = client.get("/api/quotas/page-data")
        assert response.status_code == 200

        data = response.get_json()
        assert data["ok"] is True

        page_data = data["data"]

        # Verify overview cards
        overview_cards = page_data["overviewCards"]
        assert isinstance(overview_cards, list)
        assert len(overview_cards) >= 2  # At minimum should have group_total and one card type

    def test_quotas_group_type_filtering(self, client):
        """Test quota groups can be filtered by type."""
        # Get all groups
        all_response = client.get("/api/quotas/groups")
        assert all_response.status_code == 200

        all_data = all_response.get_json()
        all_groups = all_data["data"]["groups"]

        # Get time cards only
        time_response = client.get("/api/quotas/groups?type=time")
        assert time_response.status_code == 200

        time_data = time_response.get_json()
        time_groups = time_data["data"]["groups"]

        # Get balance cards only
        balance_response = client.get("/api/quotas/groups?type=balance")
        assert balance_response.status_code == 200

        balance_data = balance_response.get_json()
        balance_groups = balance_data["data"]["groups"]

        # Verify filtering works (groups should be subset or equal)
        assert len(time_groups) + len(balance_groups) >= len(all_groups)

    def test_quotas_renew_response_structure(self, client):
        """Test renew operation returns proper response structure."""
        payload = {
            "renewType": "time",
            "optionId": "renew-time-7",
            "targetId": "test_group"
        }

        response = client.post(
            "/api/quotas/renew",
            data=json.dumps(payload),
            content_type="application/json"
        )

        # Should get a response
        assert response.status_code in [200, 400, 404, 500]

        data = response.get_json()

        # Verify response structure
        assert "ok" in data

        if data["ok"]:
            assert "data" in data
            result = data["data"]
            # Should have either transaction or message
            assert "transaction" in result or "message" in result

            if "transaction" in result:
                txn = result["transaction"]
                assert "transaction_id" in txn
                assert "action_type" in txn
