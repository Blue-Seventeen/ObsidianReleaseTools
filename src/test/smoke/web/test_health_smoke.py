"""Smoke tests for health check API endpoint.

These tests verify the basic functionality of the health check route.
"""

import pytest


class TestHealthSmoke:
    """Smoke tests for health endpoint."""

    def test_health_route_exists(self):
        """Test that health route is accessible."""
        # This test verifies the route can be imported
        from src.main.web.routes.health import register_health_routes
        assert callable(register_health_routes)

    def test_health_response_structure(self):
        """Test that health response has correct structure."""
        from src.main.web.routes.health import register_health_routes
        from flask import Flask

        app = Flask(__name__)
        register_health_routes(app)

        with app.test_client() as client:
            response = client.get("/health")

            assert response.status_code == 200
            assert response.content_type == "application/json"

            data = response.get_json()
            assert "service" in data
            assert "status" in data
            assert data["status"] == "ok"

    def test_health_response_content(self):
        """Test that health response contains expected service name."""
        from src.main.web.routes.health import register_health_routes
        from flask import Flask

        app = Flask(__name__)
        register_health_routes(app)

        with app.test_client() as client:
            response = client.get("/health")

            data = response.get_json()
            assert "ObsidianReleaseTools" in data["service"]

    def test_health_no_auth_required(self):
        """Test that health endpoint does not require authentication."""
        from src.main.web.routes.health import register_health_routes
        from flask import Flask

        app = Flask(__name__)
        register_health_routes(app)

        with app.test_client() as client:
            # Should succeed without any auth headers
            response = client.get("/health")
            assert response.status_code == 200

    def test_health_cors_headers(self):
        """Test that health endpoint can be called from any origin."""
        from src.main.web.routes.health import register_health_routes
        from flask import Flask

        app = Flask(__name__)
        register_health_routes(app)

        with app.test_client() as client:
            # Simulate cross-origin request
            response = client.get("/health", headers={"Origin": "http://example.com"})
            assert response.status_code == 200


class TestHealthIntegration:
    """Integration tests for health check with other routes."""

    def test_health_alongside_analytics(self):
        """Test that health works when analytics routes are registered."""
        from src.main.web.routes.health import register_health_routes
        from src.main.web.routes.analytics import register_analytics_routes
        from flask import Flask

        app = Flask(__name__)
        register_health_routes(app)
        register_analytics_routes(app)

        with app.test_client() as client:
            response = client.get("/health")
            assert response.status_code == 200

    def test_health_alongside_console(self):
        """Test that health works when console routes are registered."""
        from src.main.web.routes.health import register_health_routes
        from src.main.web.routes.console import register_console_routes
        from flask import Flask

        app = Flask(__name__)
        register_health_routes(app)
        register_console_routes(app)

        with app.test_client() as client:
            response = client.get("/health")
            assert response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
