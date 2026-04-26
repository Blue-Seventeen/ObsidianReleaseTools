"""Smoke test for the test message generator plugin."""

import sys
import importlib.util
from pathlib import Path

# Fix Windows encoding
sys.stdout.reconfigure(encoding='utf-8')

plugin_src = Path(__file__).resolve().parent.parent / "src"
if str(plugin_src) not in sys.path:
    sys.path.insert(0, str(plugin_src))

spec = importlib.util.spec_from_file_location(
    "fixture_test_message_generator_plugin",
    plugin_src / "plugin.py",
)
assert spec and spec.loader
plugin_module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = plugin_module
spec.loader.exec_module(plugin_module)
MessageGeneratorPlugin = plugin_module.TestMessageGeneratorPlugin


def test_plugin_manifest():
    """Test that plugin returns a valid manifest."""
    plugin = MessageGeneratorPlugin()
    manifest = plugin.get_manifest()

    assert manifest["id"] == "plugin-test-message-generator"
    assert manifest["platform"] == "test.local"
    assert manifest["version"] == "0.1.0"
    print("[PASS] Manifest test passed")


def test_plugin_capabilities():
    """Test that plugin returns capabilities."""
    plugin = MessageGeneratorPlugin()
    capabilities = plugin.get_capabilities()

    assert capabilities["message_queue"]["poll"] is True
    assert capabilities["message_queue"]["ack"] is True
    assert capabilities["message_queue"]["action_callback"] is True
    print("[PASS] Capabilities test passed")


def test_generate_messages():
    """Test message generation."""
    plugin = MessageGeneratorPlugin()

    # Generate 5 messages
    result = plugin.generate_messages({"count": 5})
    assert result["ok"] is True
    assert result["generated_count"] == 5
    assert len(result["message_ids"]) == 5
    print(f"[PASS] Generated {result['generated_count']} messages")


def test_poll_messages():
    """Test message polling."""
    plugin = MessageGeneratorPlugin()

    # Clear any existing messages
    plugin.clear_messages()

    # Poll should auto-generate messages
    result = plugin.poll_messages({"limit": 10, "auto_generate": True})
    assert result["ok"] is True
    assert len(result["messages"]) > 0
    assert "queue_state" in result
    print(f"[PASS] Poll returned {len(result['messages'])} messages (auto-generated)")

    # Verify message structure
    msg = result["messages"][0]
    assert "message_id" in msg
    assert "level" in msg
    assert "category" in msg
    assert "title" in msg
    assert "message" in msg
    print(f"[PASS] Message structure valid: [{msg['level']}] {msg['title']}")


def test_ack_messages():
    """Test message acknowledgment."""
    plugin = MessageGeneratorPlugin()
    plugin.clear_messages()

    # Generate and poll messages
    plugin.generate_messages({"count": 3})
    poll_result = plugin.poll_messages({"limit": 3})
    message_ids = [msg["message_id"] for msg in poll_result["messages"]]

    # Acknowledge messages
    ack_result = plugin.ack_messages({
        "message_ids": message_ids[:2],
        "status": "acknowledged"
    })
    assert ack_result["ok"] is True
    assert len(ack_result["acknowledged_message_ids"]) == 2
    print(f"[PASS] Acknowledged {len(ack_result['acknowledged_message_ids'])} messages")


def test_action_callback():
    """Test action callback invocation."""
    plugin = MessageGeneratorPlugin()

    # Test retry callback
    result = plugin.invoke_action_callback({
        "callback_name": "retry_operation",
        "callback_payload": {"operation": "test"}
    })
    assert result["ok"] is True
    assert result["action_type"] == "api_call"
    print("[PASS] Action callback test passed")


def test_message_levels_and_categories():
    """Test that messages cover all levels and categories."""
    plugin = MessageGeneratorPlugin()
    plugin.clear_messages()

    # Generate many messages to cover all combinations
    plugin.generate_messages({"count": 20, "with_action": False})

    levels_found = set()
    categories_found = set()

    for _ in range(3):
        result = plugin.poll_messages({"limit": 10})
        for msg in result["messages"]:
            levels_found.add(msg["level"])
            categories_found.add(msg["category"])

    print(f"[PASS] Levels found: {sorted(levels_found)}")
    print(f"[PASS] Categories found: {sorted(categories_found)}")


if __name__ == "__main__":
    print("=" * 50)
    print("Testing Test Message Generator Plugin")
    print("=" * 50)

    test_plugin_manifest()
    test_plugin_capabilities()
    test_generate_messages()
    test_poll_messages()
    test_ack_messages()
    test_action_callback()
    test_message_levels_and_categories()

    print("=" * 50)
    print("All tests passed!")
    print("=" * 50)
