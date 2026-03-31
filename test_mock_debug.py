"""Debug script to understand mock client behavior."""

import sys
sys.path.insert(0, '.')

from src.test.conftest import load_json_snapshot

# Load the accounts snapshot to verify it exists
try:
    snapshot = load_json_snapshot('web_v1/accounts.snapshot')
    print("Accounts snapshot loaded successfully")
    print(f"Keys: {list(snapshot.keys())[:10]}")
    print(f"Has 'page' key: {'page' in snapshot}")

    if 'page' in snapshot:
        print(f"Page title: {snapshot['page'].get('title')}")
except Exception as e:
    print(f"Error loading snapshot: {e}")
    import traceback
    traceback.print_exc()
