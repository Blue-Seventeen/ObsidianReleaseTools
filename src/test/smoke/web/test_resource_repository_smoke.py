"""
Smoke tests for Resource Repository page API.

Validates that the API returns valid V1 contract-compliant data.
"""

import pytest
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from flask import Flask
from src.main.web.routes.articles import register_article_routes
from src.main.web.routes.utils import api_success


class TestResourceRepositorySmoke:
    """Smoke tests for resource repository page API."""

    @pytest.fixture
    def client(self):
        """Create minimal test client without service initialization."""
        app = Flask(__name__)
        app.config["TESTING"] = True
        app.config["JSON_AS_ASCII"] = False
        # Only register the routes being tested, skip service initialization
        register_article_routes(app)
        return app.test_client()

    def test_page_data_endpoint_exists(self, client):
        """Test GET /api/mock/resource-repository/page-data returns 200."""
        response = client.get("/api/mock/resource-repository/page-data")
        assert response.status_code == 200
        assert response.content_type == "application/json"

    def test_page_data_returns_valid_structure(self, client):
        """Test page data response has required V1 fields."""
        response = client.get("/api/mock/resource-repository/page-data")
        data = response.json

        # Unwrap api_success response: {"ok": true, "data": {...}}
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        # Check required top-level fields
        assert "page" in result
        assert "directoryBrowser" in result
        assert "filesPanel" in result
        assert "meta" in result

        # Check page metadata
        page = result["page"]
        assert "title" in page
        assert "description" in page
        assert page["title"] == "资源仓库"

        # Check meta field
        meta = result["meta"]
        assert meta["frozenAt"] == "P4-L3"
        assert "schemaVersion" in meta

    def test_returns_files_list(self, client):
        """Test that files array is present and valid."""
        response = client.get("/api/mock/resource-repository/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "files" in result
        files = result["files"]
        assert isinstance(files, list)

        # Check file structure if any files present
        if len(files) > 0:
            file_item = files[0]
            assert "id" in file_item
            assert "name" in file_item
            assert "status" in file_item

    def test_directory_browser_structure(self, client):
        """Test directory browser has valid structure."""
        response = client.get("/api/mock/resource-repository/page-data")
        data = response.json

        # Unwrap api_success response
        if "ok" in data and "data" in data:
            result = data["data"]
        else:
            result = data

        assert "directoryBrowser" in result
        browser = result["directoryBrowser"]
        assert "rootLabel" in browser
        assert "nodes" in browser
        assert isinstance(browser["nodes"], list)

    def test_filters_configuration(self, client):
        """Test files panel filters are properly configured."""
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

        # Check filter categories
        assert "categories" in filters
        assert "properties" in filters
        assert "statuses" in filters
