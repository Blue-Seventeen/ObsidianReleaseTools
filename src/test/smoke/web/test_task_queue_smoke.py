"""
Smoke tests for Task Queue page API.

Validates that the API returns valid V1 contract-compliant data.
"""

import pytest
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from flask import Flask
from src.main.web.routes.publish import register_publish_routes
from src.main.web.routes.utils import api_success


class TestTaskQueueSmoke:
    """Smoke tests for task queue page API."""

    @pytest.fixture
    def client(self):
        """Create minimal test client without service initialization."""
        app = Flask(__name__)
        app.config["TESTING"] = True
        app.config["JSON_AS_ASCII"] = False
        # Only register the routes being tested, skip service initialization
        register_publish_routes(app)
        return app.test_client()

    def test_page_data_endpoint_exists(self, client):
        """Test GET /api/mock/tasks/page-data returns 200."""
        response = client.get("/api/mock/tasks/page-data")
        assert response.status_code == 200
        assert response.content_type == "application/json"

    def test_page_data_returns_valid_structure(self, client):
        """Test page data response has required V1 fields."""
        response = client.get("/api/mock/tasks/page-data")
        data = response.json

        # Unwrap api_success response: {"ok": true, "data": {...}}
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        # Check required top-level fields
        assert "page" in result
        assert "queueOverview" in result
        assert "tasks" in result
        assert "meta" in result

        # Check page metadata
        page = result["page"]
        assert "title" in page
        assert "subtitle" in page
        assert page["title"] == "任务队列"

        # Check meta field
        meta = result["meta"]
        assert meta["frozenAt"] == "P4-L3"
        assert "schemaVersion" in meta

    def test_queue_overview_structure(self, client):
        """Test queue overview has valid structure."""
        response = client.get("/api/mock/tasks/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "queueOverview" in result
        overview = result["queueOverview"]

        # Check status
        assert "status" in overview
        status = overview["status"]
        assert "isPaused" in status
        assert "text" in status
        assert "activeWorkers" in status
        assert "maxWorkers" in status

        # Check summary cards
        assert "summaryCards" in overview
        cards = overview["summaryCards"]
        assert isinstance(cards, list)

    def test_tasks_structure(self, client):
        """Test tasks data structure is valid."""
        response = client.get("/api/mock/tasks/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "tasks" in result
        tasks = result["tasks"]

        # Check running and pending arrays
        assert "running" in tasks
        assert "pending" in tasks
        assert isinstance(tasks["running"], list)
        assert isinstance(tasks["pending"], list)

    def test_platform_loads(self, client):
        """Test platform loads array is present."""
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

    def test_recent_completed(self, client):
        """Test recent completed tasks array."""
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

    def test_filters_configuration(self, client):
        """Test task filters are properly configured."""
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
        assert isinstance(filters["items"], list)
