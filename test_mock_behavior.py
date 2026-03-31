"""Test mock response behavior."""

from unittest.mock import MagicMock, PropertyMock

# Simulate conftest behavior
mock_response = MagicMock()
mock_response.status_code = 200
mock_response.content_type = "application/json"

# Set json return value using PropertyMock
test_data = {"page": {"title": "Test"}, "meta": {"frozenAt": "P4-L3"}}
type(mock_response).json = PropertyMock(return_value=test_data)

# Access json as property (not method)
result = mock_response.json

print(f"Result type: {type(result)}")
print(f"Result: {result}")
print(f"Has 'page' key: {'page' in result if isinstance(result, dict) else 'N/A'}")

# If result is MagicMock, it means the mock didn't work as expected
if isinstance(result, MagicMock):
    print("ERROR: response.json returned MagicMock instead of data!")
    print("This means mock_response.json.return_value was not set correctly")
else:
    print("SUCCESS: response.json returned the expected data")
