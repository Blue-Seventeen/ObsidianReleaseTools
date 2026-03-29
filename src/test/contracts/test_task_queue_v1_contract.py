"""
Task Queue Page V1 Contract Tests

Frozen at P4-L3 for task queue page contract validation.
"""

import pytest
import json
from pathlib import Path
from typing import Any, Dict


class TestTaskQueueV1Contract:
    """Contract tests for task queue page V1 API."""

    PAGE_DATA_ENDPOINT = "/api/mock/tasks/page-data"

    @staticmethod
    def load_snapshot() -> Dict[str, Any]:
        """Load the V1 snapshot fixture."""
        snapshot_path = Path(__file__).parent.parent / "fixtures" / "web_v1" / "task_queue.snapshot.json"
        with open(snapshot_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def test_page_data_response_structure(self, client):
        """Test GET /api/mock/tasks/page-data returns valid V1 structure."""
        response = client.get(self.PAGE_DATA_ENDPOINT)
        assert response.status_code == 200
        assert response.content_type == "application/json"

        data = response.json  # response.json is a property in Flask test client, not a method
        self._assert_page_valid(data.get("page"))
        self._assert_queue_overview_valid(data.get("queueOverview"))
        self._assert_tasks_valid(data.get("tasks"))
        self._assert_platform_loads_valid(data.get("platformLoads"))
        self._assert_recent_completed_valid(data.get("recentCompleted"))

    def _assert_page_valid(self, page: Dict[str, Any]) -> None:
        """Assert page metadata is valid."""
        assert page is not None
        assert "title" in page
        assert "subtitle" in page

    def _assert_queue_overview_valid(self, overview: Dict[str, Any]) -> None:
        """Assert queue overview is valid."""
        assert overview is not None
        assert "status" in overview
        assert "summaryCards" in overview
        assert isinstance(overview["summaryCards"], list)

    def _assert_tasks_valid(self, tasks: Dict[str, Any]) -> None:
        """Assert tasks structure is valid."""
        assert tasks is not None
        assert "running" in tasks
        assert "pending" in tasks
        for task in tasks["running"]:
            assert "id" in task
            assert "progress" in task
            assert 0 <= task["progress"] <= 100

    def _assert_platform_loads_valid(self, loads: list) -> None:
        """Assert platform loads is valid."""
        assert isinstance(loads, list)
        for load in loads:
            assert "name" in load
            assert "usagePercent" in load

    def _assert_recent_completed_valid(self, completed: list) -> None:
        """Assert recent completed is valid."""
        assert isinstance(completed, list)
        for item in completed:
            assert "id" in item
            assert "result" in item
