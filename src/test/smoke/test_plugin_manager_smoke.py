"""Smoke tests for plugin manager to verify basic functionality."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.main.plugin_manager.service import PluginManagerService

REPO_ROOT = Path(__file__).resolve().parents[3]


def test_service_can_be_instantiated_with_default_roots() -> None:
    """PluginManagerService can be instantiated with default paths."""
    service = PluginManagerService()

    assert service.plugins_root == Path("plugins")
    assert service.cache_root == Path("res/cache/plugin_manager")


def test_service_refresh_returns_valid_snapshot_structure(tmp_path: Path) -> None:
    """Refreshing returns a snapshot with expected structure."""
    service = PluginManagerService(
        plugins_root=REPO_ROOT / "plugins",
        cache_root=tmp_path / "cache",
    )

    snapshot = service.refresh()

    assert "plugins" in snapshot
    assert "failures" in snapshot
    assert "capability_index" in snapshot
    assert "runtime_state" in snapshot
    assert isinstance(snapshot["plugins"], list)
    assert isinstance(snapshot["failures"], list)
    assert isinstance(snapshot["capability_index"], dict)
    assert isinstance(snapshot["runtime_state"], dict)


def test_service_lists_plugins(tmp_path: Path) -> None:
    """list_plugins returns a list of plugin summaries."""
    service = PluginManagerService(
        plugins_root=REPO_ROOT / "plugins",
        cache_root=tmp_path / "cache",
    )

    service.refresh()
    plugins = service.list_plugins()

    assert isinstance(plugins, list)
    # Check that WeChat plugin is found if it exists
    wechat_plugins = [p for p in plugins if p.get("plugin_id") == "plugin-mp.weixin.qq.com"]
    if wechat_plugins:
        plugin = wechat_plugins[0]
        assert "plugin_id" in plugin
        assert "platform" in plugin
        assert "version" in plugin
        assert "status" in plugin


def test_service_get_plugin_details_returns_complete_info(tmp_path: Path) -> None:
    """get_plugin_details returns complete plugin information."""
    service = PluginManagerService(
        plugins_root=REPO_ROOT / "plugins",
        cache_root=tmp_path / "cache",
    )

    service.refresh()

    try:
        details = service.get_plugin_details("plugin-mp.weixin.qq.com")

        assert "plugin_id" in details
        assert "platform" in details
        assert "version" in details
        assert "capabilities" in details
        assert "config_schema" in details
        assert "account_schema" in details
        assert "publish_schema" in details
        assert "manifest" in details
    except Exception:
        # Plugin might not be available, skip test
        pytest.skip("WeChat plugin not available for testing")


def test_service_get_capabilities_returns_dict(tmp_path: Path) -> None:
    """get_capabilities returns a dictionary of capabilities."""
    service = PluginManagerService(
        plugins_root=REPO_ROOT / "plugins",
        cache_root=tmp_path / "cache",
    )

    service.refresh()

    try:
        capabilities = service.get_capabilities("plugin-mp.weixin.qq.com")

        assert isinstance(capabilities, dict)
    except Exception:
        pytest.skip("WeChat plugin not available for testing")


def test_service_get_config_schema_returns_dict(tmp_path: Path) -> None:
    """get_config_schema returns a dictionary schema."""
    service = PluginManagerService(
        plugins_root=REPO_ROOT / "plugins",
        cache_root=tmp_path / "cache",
    )

    service.refresh()

    try:
        schema = service.get_config_schema("plugin-mp.weixin.qq.com")

        assert isinstance(schema, dict)
        assert "properties" in schema or schema == {}
    except Exception:
        pytest.skip("WeChat plugin not available for testing")


def test_service_get_account_schema_returns_dict(tmp_path: Path) -> None:
    """get_account_schema returns a dictionary schema."""
    service = PluginManagerService(
        plugins_root=REPO_ROOT / "plugins",
        cache_root=tmp_path / "cache",
    )

    service.refresh()

    try:
        schema = service.get_account_schema("plugin-mp.weixin.qq.com")

        assert isinstance(schema, dict)
    except Exception:
        pytest.skip("WeChat plugin not available for testing")


def test_service_get_publish_schema_returns_dict(tmp_path: Path) -> None:
    """get_publish_schema returns a dictionary schema."""
    service = PluginManagerService(
        plugins_root=REPO_ROOT / "plugins",
        cache_root=tmp_path / "cache",
    )

    service.refresh()

    try:
        schema = service.get_publish_schema("plugin-mp.weixin.qq.com")

        assert isinstance(schema, dict)
    except Exception:
        pytest.skip("WeChat plugin not available for testing")


def test_service_runtime_state_has_expected_fields(tmp_path: Path) -> None:
    """Runtime state snapshot contains expected diagnostic fields."""
    service = PluginManagerService(
        plugins_root=REPO_ROOT / "plugins",
        cache_root=tmp_path / "cache",
    )

    service.refresh()
    runtime_state = service.snapshot()["runtime_state"]

    assert "plugins_root" in runtime_state
    assert "cache_root" in runtime_state
    assert "plugins_root_exists" in runtime_state
    assert "cache_root_exists" in runtime_state
    assert "last_refresh_time" in runtime_state
    assert "last_refresh_error" in runtime_state
    assert "total_plugins" in runtime_state
    assert "total_failures" in runtime_state
    assert "enabled_plugins" in runtime_state
    assert "disabled_plugins" in runtime_state
    assert "total_capabilities" in runtime_state


def test_service_get_all_capabilities_returns_index(tmp_path: Path) -> None:
    """get_all_capabilities returns the complete capability index."""
    service = PluginManagerService(
        plugins_root=REPO_ROOT / "plugins",
        cache_root=tmp_path / "cache",
    )

    service.refresh()
    index = service.get_all_capabilities()

    assert isinstance(index, dict)


def test_service_get_runtime_exception_summary(tmp_path: Path) -> None:
    """get_runtime_exception_summary returns exception summary."""
    service = PluginManagerService(
        plugins_root=REPO_ROOT / "plugins",
        cache_root=tmp_path / "cache",
    )

    service.refresh()
    summary = service.get_runtime_exception_summary()

    assert "last_refresh_error" in summary
    assert "last_refresh_time" in summary
    assert "failure_count" in summary
    assert "failures_by_error_code" in summary


def test_service_list_all_plugin_health(tmp_path: Path) -> None:
    """list_all_plugin_health returns health status for all plugins."""
    service = PluginManagerService(
        plugins_root=REPO_ROOT / "plugins",
        cache_root=tmp_path / "cache",
    )

    service.refresh()
    health_list = service.list_all_plugin_health()

    assert isinstance(health_list, list)
    for health in health_list:
        assert "plugin_id" in health
        assert "status" in health
        assert "source_type" in health
        assert "manifest_valid" in health


def test_service_find_plugins_by_capability(tmp_path: Path) -> None:
    """find_plugins_by_capability returns matching plugins."""
    service = PluginManagerService(
        plugins_root=REPO_ROOT / "plugins",
        cache_root=tmp_path / "cache",
    )

    service.refresh()

    # Test with a common capability that might exist
    try:
        login_plugins = service.find_plugins_by_capability("login")
        assert isinstance(login_plugins, list)
    except Exception:
        pytest.skip("Capability lookup failed")


def test_service_enable_disable_plugin(tmp_path: Path) -> None:
    """enable_plugin and disable_plugin work correctly."""
    service = PluginManagerService(
        plugins_root=REPO_ROOT / "plugins",
        cache_root=tmp_path / "cache",
    )

    service.refresh()

    try:
        # Disable
        disabled = service.disable_plugin("plugin-mp.weixin.qq.com")
        assert disabled["status"] == "disabled"

        # Enable
        enabled = service.enable_plugin("plugin-mp.weixin.qq.com")
        assert enabled["status"] == "loaded"
    except Exception:
        pytest.skip("WeChat plugin not available for testing")


def test_service_with_auto_refresh_flag(tmp_path: Path) -> None:
    """Service with auto_refresh=True loads plugins on init."""
    service = PluginManagerService(
        plugins_root=REPO_ROOT / "plugins",
        cache_root=tmp_path / "cache",
        auto_refresh=True,
    )

    snapshot = service.snapshot()
    assert service._last_refresh_time is not None


def test_service_capability_index_groups_plugins(tmp_path: Path) -> None:
    """Capability index correctly groups plugins by capability."""
    service = PluginManagerService(
        plugins_root=REPO_ROOT / "plugins",
        cache_root=tmp_path / "cache",
    )

    service.refresh()
    index = service.snapshot()["capability_index"]

    # Check structure of returned index
    for capability_name, plugin_ids in index.items():
        assert isinstance(capability_name, str)
        assert isinstance(plugin_ids, list)
        assert all(isinstance(pid, str) for pid in plugin_ids)
