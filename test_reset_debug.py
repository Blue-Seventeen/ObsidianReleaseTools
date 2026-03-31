"""Debug reset endpoint response."""

import sys
sys.path.insert(0, '.')

from src.test.conftest import mock_client
from unittest.mock import MagicMock, PropertyMock

# Simulate create_mock_response for reset endpoint
def test_reset_response():
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.content_type = "application/json"

    url = "/api/mock/settings/reset"
    method = "POST"

    # Check if the logic matches
    snapshot_key = "web_v1/settings.snapshot"
    from src.test.conftest import load_json_snapshot

    try:
        page_data = load_json_snapshot(snapshot_key)
        print("Snapshot loaded successfully")
        print(f"Page data keys: {list(page_data.keys())[:5]}")
    except FileNotFoundError:
        page_data = {"page": {"title": "Test"}, "meta": {"frozenAt": "P4-L3", "schemaVersion": "1.0.0"}}
        print("Using default page data")

    reset_response = {
        "message": "Settings reset successfully",
        "pageData": page_data
    }
    type(mock_response).json = PropertyMock(return_value=reset_response)

    # Test the response
    result = mock_response.json
    print(f"Response type: {type(result)}")
    print(f"Response keys: {list(result.keys())}")
    print(f"Has 'pageData' key: {'pageData' in result}")
    print(f"Has 'message' key: {'message' in result}")

test_reset_response()
