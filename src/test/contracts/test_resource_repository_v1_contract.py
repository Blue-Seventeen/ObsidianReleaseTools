"""
Resource Repository Page V1 Contract Tests

Frozen at P4-L3 for resource repository page contract validation.
"""

import pytest
import json
from pathlib import Path
from typing import Any, Dict


class TestResourceRepositoryV1Contract:
    """Contract tests for resource repository page V1 API."""

    PAGE_DATA_ENDPOINT = "/api/mock/resource-repository/page-data"

    @staticmethod
    def load_snapshot() -> Dict[str, Any]:
        """Load the V1 snapshot fixture."""
        snapshot_path = Path(__file__).parent.parent / "fixtures" / "web_v1" / "resource_repository.snapshot.json"
        with open(snapshot_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def test_page_data_response_structure(self, client):
        """Test GET /api/mock/resource-repository/page-data returns valid V1 structure."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        assert response.status_code == 200
        assert response.content_type == "application/json"

        data = response.json  # response.json is a property in Flask test client, not a method
        self._assert_page_valid(data.get("page"))
        self._assert_directory_browser_valid(data.get("directoryBrowser"))
        self._assert_files_valid(data.get("files"))
        self._assert_tags_panel_valid(data.get("tagsPanel"))
        self._assert_notifications_valid(data.get("notifications"))

    def test_file_structure(self, client):
        """Test individual file data structure matches V1 contract."""
        data = self.load_snapshot()
        for file_data in data.get("files", []):
            self._assert_file_structure_valid(file_data)

    def _assert_page_valid(self, page: Dict[str, Any]) -> None:
        """Assert page metadata is valid."""
        assert page is not None
        assert "title" in page
        assert "repositoryCards" in page

    def _assert_directory_browser_valid(self, browser: Dict[str, Any]) -> None:
        """Assert directory browser structure is valid."""
        assert browser is not None
        assert "nodes" in browser
        for node in browser["nodes"]:
            assert "path" in node
            assert "name" in node

    def _assert_files_valid(self, files: list) -> None:
        """Assert files list is valid."""
        assert isinstance(files, list)
        for file_data in files:
            self._assert_file_structure_valid(file_data)

    def _assert_file_structure_valid(self, file_data: Dict[str, Any]) -> None:
        """Assert single file structure is valid."""
        assert file_data is not None
        assert "id" in file_data
        assert "name" in file_data
        assert "status" in file_data
        assert isinstance(file_data.get("tags", []), list)
        if "preview" in file_data:
            assert "contentLines" in file_data["preview"]

    def _assert_tags_panel_valid(self, panel: Dict[str, Any]) -> None:
        """Assert tags panel is valid."""
        assert panel is not None
        assert "tags" in panel

    def _assert_notifications_valid(self, notifications: Dict[str, Any]) -> None:
        """Assert notification messages are valid."""
        assert notifications is not None
        assert "syncSuccess" in notifications
