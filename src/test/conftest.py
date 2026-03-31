from __future__ import annotations

import json
import sys
import pytest
from pathlib import Path
from typing import Any, Dict, Generator
from unittest.mock import MagicMock, PropertyMock


PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# =============================================================================
# V1 Contract Testing Fixtures
# =============================================================================

# Path to contract and fixture directories
CONTRACTS_DIR = Path(__file__).parent / "contracts"
FIXTURES_DIR = Path(__file__).parent / "fixtures"


def load_json_snapshot(snapshot_name: str) -> Dict[str, Any]:
    """Load a JSON snapshot by name from the fixtures directory.

    Args:
        snapshot_name: Name of the snapshot file (without .json extension)

    Returns:
        Parsed JSON content as a dictionary
    """
    snapshot_path = FIXTURES_DIR / f"{snapshot_name}.json"
    if not snapshot_path.exists():
        raise FileNotFoundError(f"Snapshot not found: {snapshot_path}")
    with open(snapshot_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_json_schema(schema_name: str) -> Dict[str, Any]:
    """Load a JSON schema by name from the contracts directory.

    Args:
        schema_name: Name of the schema file (without .json extension)

    Returns:
        Parsed JSON schema as a dictionary
    """
    schema_path = CONTRACTS_DIR / f"{schema_name}.json"
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema not found: {schema_path}")
    with open(schema_path, "r", encoding="utf-8") as f:
        return json.load(f)


# List of all V1 pages with contracts
V1_PAGES = [
    "settings",
    "plugins",
    "accounts",
    "resource_repository",
    "task_queue",
    "message_center",
    "analytics",
    "overview",
    "quotas",
]


def pytest_generate_tests(metafunc: Any) -> None:
    """Parametrize tests based on V1 pages when appropriate.

    Tests using the 'v1_page' fixture will be run once for each page.
    """
    if "v1_page" in metafunc.fixturenames:
        metafunc.parametrize("v1_page", V1_PAGES, ids=V1_PAGES)


@pytest.fixture
def mock_client() -> MagicMock:
    """Create a mock Flask test client.

    This fixture provides a mock client that returns snapshot data
    based on the requested endpoint.

    Returns:
        MagicMock object configured as a test client
    """
    client = MagicMock()

    def create_mock_response(url: str, method: str = "GET", **kwargs) -> MagicMock:
        """Create a mock response with appropriate snapshot data."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.content_type = "application/json"

        # Map endpoints to snapshot files
        endpoint_to_snapshot = {
            # Mock endpoints (backward compatibility)
            "/api/mock/settings/page-data": "web_v1/settings.snapshot",
            "/api/mock/plugins/page-data": "web_v1/plugins.snapshot",
            "/api/mock/accounts/page-data": "web_v1/accounts.snapshot",
            "/api/mock/resources/page-data": "web_v1/resource_repository.snapshot",
            "/api/mock/resource-repository/page-data": "web_v1/resource_repository.snapshot",
            "/api/mock/tasks/page-data": "web_v1/task_queue.snapshot",
            "/api/mock/messages/page-data": "web_v1/message_center.snapshot",
            "/api/mock/data-analysis": "web_v1/analytics.snapshot",
            "/api/mock/overview/page-data": "web_v1/overview.snapshot",
            "/api/mock/quotas/page-data": "web_v1/quotas.snapshot",
            # Real endpoints (P6-L2)
            "/api/settings/page-data": "web_v1/settings.snapshot",
            "/api/plugins/page-data": "web_v1/plugins.snapshot",
            "/api/accounts/page-data": "web_v1/accounts.snapshot",
        }

        # For GET requests to page-data endpoints, return full snapshot
        if method == "GET":
            # Special handling for export endpoint (GET)
            if url == "/api/settings/export" or url == "/api/mock/settings/export":
                export_response = {
                    "version": "v0.1.0",
                    "exportTime": "2024-01-15T10:30:00Z",
                    "settings": {"language": "zh-CN"}
                }
                type(mock_response).json = PropertyMock(return_value=export_response)
                return mock_response

            if url == "/api/mock/settings/export":
                export_response = {
                    "version": "v0.1.0",
                    "exportTime": "2024-01-15T10:30:00Z",
                    "settings": {"language": "zh-CN"}
                }
                type(mock_response).json = PropertyMock(return_value=export_response)
                return mock_response

            if url in endpoint_to_snapshot:
                snapshot_key = endpoint_to_snapshot[url]
                try:
                    snapshot_data = load_json_snapshot(snapshot_key)
                except FileNotFoundError:
                    snapshot_data = {"page": {"title": "Test"}, "meta": {"frozenAt": "P4-L3", "schemaVersion": "1.0.0"}}
                # Use PropertyMock to make json work as a property
                type(mock_response).json = PropertyMock(return_value=snapshot_data)
                return mock_response

        # For POST requests to action endpoints, return appropriate response
        # First, handle specific action endpoints with custom responses
        if method == "POST":
            # Settings action endpoints (real API)
            if url == "/api/settings/check-update":
                check_update_response = {
                    "message": "Current version is up to date",
                    "version": "v0.1.0",
                    "isLatest": True
                }
                type(mock_response).json = PropertyMock(return_value=check_update_response)
                return mock_response

            if url == "/api/settings/save":
                save_response = {
                    "message": "Settings saved successfully",
                    "savedAt": "2024-01-15 10:30:00"
                }
                type(mock_response).json = PropertyMock(return_value=save_response)
                return mock_response

            if url == "/api/settings/reset" or url == "/api/settings/clear-all":
                snapshot_key = "web_v1/settings.snapshot"
                try:
                    page_data = load_json_snapshot(snapshot_key)
                except FileNotFoundError:
                    page_data = {"page": {"title": "Test"}, "meta": {"frozenAt": "P4-L3", "schemaVersion": "1.0.0"}}

                reset_response = {
                    "message": "Settings reset successfully",
                    "pageData": page_data
                }
                type(mock_response).json = PropertyMock(return_value=reset_response)
                return mock_response

            if url == "/api/settings/clear-cache":
                cache_response = {
                    "message": "Cache cleared successfully",
                    "releasedSpace": "0 MB",
                    "usedSpace": "0 MB"
                }
                type(mock_response).json = PropertyMock(return_value=cache_response)
                return mock_response

            if url == "/api/settings/export":
                export_response = {
                    "version": "v0.1.0",
                    "exportTime": "2024-01-15T10:30:00Z",
                    "settings": {"language": "zh-CN"}
                }
                type(mock_response).json = PropertyMock(return_value=export_response)
                return mock_response

            # Settings action endpoints (mock - backward compatibility)
            if url == "/api/mock/settings/check-update":
                check_update_response = {
                    "message": "Current version is up to date",
                    "version": "v0.1.0",
                    "isLatest": True
                }
                type(mock_response).json = PropertyMock(return_value=check_update_response)
                return mock_response

            if url == "/api/mock/settings/save":
                save_response = {
                    "message": "Settings saved successfully",
                    "savedAt": "2024-01-15 10:30:00"
                }
                type(mock_response).json = PropertyMock(return_value=save_response)
                return mock_response

            if url == "/api/mock/settings/reset" or url == "/api/mock/settings/clear-all":
                snapshot_key = "web_v1/settings.snapshot"
                try:
                    page_data = load_json_snapshot(snapshot_key)
                except FileNotFoundError:
                    page_data = {"page": {"title": "Test"}, "meta": {"frozenAt": "P4-L3", "schemaVersion": "1.0.0"}}

                reset_response = {
                    "message": "Settings reset successfully",
                    "pageData": page_data
                }
                type(mock_response).json = PropertyMock(return_value=reset_response)
                return mock_response

            if url == "/api/mock/settings/clear-cache":
                cache_response = {
                    "message": "Cache cleared successfully",
                    "releasedSpace": "0 MB",
                    "usedSpace": "0 MB"
                }
                type(mock_response).json = PropertyMock(return_value=cache_response)
                return mock_response

            # Export config endpoint
            if url == "/api/mock/settings/export":
                export_response = {
                    "version": "v0.1.0",
                    "exportTime": "2024-01-15T10:30:00Z",
                    "settings": {"language": "zh-CN"}
                }
                type(mock_response).json = PropertyMock(return_value=export_response)
                return mock_response

            # Plugins action endpoints (real API)
            if url == "/api/plugins/install":
                install_response = {
                    "message": "Plugin install request received",
                    "pluginId": "test-plugin"
                }
                type(mock_response).json = PropertyMock(return_value=install_response)
                return mock_response

            if url == "/api/plugins/uninstall":
                uninstall_response = {
                    "message": "Plugin uninstall request received",
                    "pluginId": "test-plugin"
                }
                type(mock_response).json = PropertyMock(return_value=uninstall_response)
                return mock_response

            # Plugins action endpoints (mock - backward compatibility)
            if url == "/api/mock/plugins/install":
                install_response = {
                    "message": "Plugin install request received",
                    "pluginId": "test-plugin"
                }
                type(mock_response).json = PropertyMock(return_value=install_response)
                return mock_response

            if url == "/api/mock/plugins/uninstall":
                uninstall_response = {
                    "message": "Plugin uninstall request received",
                    "pluginId": "test-plugin"
                }
                type(mock_response).json = PropertyMock(return_value=uninstall_response)
                return mock_response

            # Accounts create endpoint returns { message, account }
            if "/accounts/create" in url or url == "/api/accounts":
                account_response = {
                    "message": "Account created successfully",
                    "account": {
                        "id": "test-account-001",
                        "name": "Test Account",
                        "platformId": "test-platform",
                        "statusCode": "online"
                    }
                }
                type(mock_response).json = PropertyMock(return_value=account_response)
                return mock_response

            # Accounts test-connection endpoint returns { message }
            if url == "/api/accounts/test-connection" or url == "/api/mock/accounts/test-connection":
                test_response = {
                    "message": "Connection test successful"
                }
                type(mock_response).json = PropertyMock(return_value=test_response)
                return mock_response

        # Other POST requests return { message, pageData } wrapper
        snapshot_key = None
        if "/settings/" in url:
            snapshot_key = "web_v1/settings.snapshot"
        elif "/plugins/" in url:
            snapshot_key = "web_v1/plugins.snapshot"
        elif "/quotas/" in url:
            snapshot_key = "web_v1/quotas.snapshot"

        page_data = {}
        if snapshot_key:
            try:
                page_data = load_json_snapshot(snapshot_key)
            except FileNotFoundError:
                page_data = {"page": {"title": "Test"}, "meta": {"frozenAt": "P4-L3", "schemaVersion": "1.0.0"}}

        action_response = {
            "message": "Action completed successfully",
            "pageData": page_data
        }
        type(mock_response).json = PropertyMock(return_value=action_response)

        return mock_response

    client.get.side_effect = lambda url, **kwargs: create_mock_response(url, "GET", **kwargs)
    client.post.side_effect = lambda url, **kwargs: create_mock_response(url, "POST", **kwargs)

    return client


@pytest.fixture
def client(mock_client: MagicMock) -> MagicMock:
    """Alias for mock_client for compatibility."""
    return mock_client
