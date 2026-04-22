"""Unit tests for PluginRegistry in-memory storage and lookup logic."""

from __future__ import annotations

import pytest

from src.main.common.errors import ConflictError, NotFoundError
from src.main.common.enums import PluginStatus
from src.main.common.models import PluginRecord
from src.main.plugin_manager.registry import PluginRegistry
from src.main.plugin_manager.contracts import (
    LoadedPluginBundle,
    PluginLoadFailure,
    PluginManifest,
    PluginRegistration,
    PluginSource,
    PluginValidationSnapshot,
)


@pytest.fixture
def empty_registry() -> PluginRegistry:
    """Provide an empty registry."""
    return PluginRegistry()


@pytest.fixture
def dummy_plugin() -> object:
    """Provide a dummy plugin object."""
    return type("DummyPlugin", (), {
        "get_manifest": lambda: {"id": "plugin-test.example", "platform": "test.example", "version": "1.0.0", "entry": "src/plugin.py"},
        "get_capabilities": lambda: {"login": True},
    })()


@pytest.fixture
def dummy_registration() -> PluginRegistration:
    """Provide a dummy plugin registration."""
    manifest = PluginManifest(
        plugin_id="plugin-test.example",
        name="Test Plugin",
        version="1.0.0",
        platform="test.example",
        entry="src/plugin.py",
        capabilities=["login"],
    )
    source = PluginSource(
        source_type="directory",
        source_path="/tmp/plugin-test.example",
        root_path="/tmp/plugin-test.example",
        manifest_path="/tmp/plugin-test.example/manifest.json",
        readme_path="/tmp/plugin-test.example/README.md",
    )
    record = PluginRecord(
        plugin_id="plugin-test.example",
        platform="test.example",
        version="1.0.0",
        entry="src/plugin.py",
        status=PluginStatus.LOADED.value,
        capabilities={"login": True},
    )
    return PluginRegistration(
        manifest=manifest,
        source=source,
        record=record,
        manifest_capabilities=["login"],
        runtime_manifest={"id": "plugin-test.example", "platform": "test.example", "version": "1.0.0", "entry": "src/plugin.py"},
        capabilities={"login": True},
        config_schema={},
        account_schema={},
        style_templates={"items": [], "active": None, "default_style_id": 0},
        publish_schema={},
    )


@pytest.fixture
def dummy_bundle(dummy_registration: PluginRegistration, dummy_plugin: object) -> LoadedPluginBundle:
    """Provide a dummy loaded plugin bundle."""
    return LoadedPluginBundle(registration=dummy_registration, plugin=dummy_plugin)


def test_registry_starts_empty(empty_registry: PluginRegistry) -> None:
    """New registry has no plugins or failures."""
    assert empty_registry.list_registrations() == []
    assert empty_registry.list_failures() == []
    assert empty_registry.get_capability_index() == {}


def test_register_adds_plugin_to_registry(empty_registry: PluginRegistry, dummy_bundle: LoadedPluginBundle) -> None:
    """Registering a bundle makes it available for lookup."""
    empty_registry.register(dummy_bundle)

    registrations = empty_registry.list_registrations()
    assert len(registrations) == 1
    assert registrations[0].manifest.plugin_id == "plugin-test.example"


def test_register_prevents_duplicate_plugin_ids(empty_registry: PluginRegistry, dummy_bundle: LoadedPluginBundle) -> None:
    """Registering the same plugin_id twice raises ConflictError."""
    empty_registry.register(dummy_bundle)

    with pytest.raises(ConflictError, match="already registered"):
        empty_registry.register(dummy_bundle)


def test_clear_removes_all_plugins_and_failures(empty_registry: PluginRegistry, dummy_bundle: LoadedPluginBundle) -> None:
    """Clearing removes all registered state."""
    empty_registry.register(dummy_bundle)
    failures = [PluginLoadFailure(
        source_type="directory",
        source_path="/tmp/bad",
        error_code="test_error",
        message="Test failure",
    )]
    empty_registry.replace_all([dummy_bundle], failures)

    empty_registry.clear()

    assert empty_registry.list_registrations() == []
    assert empty_registry.list_failures() == []


def test_replace_all_clears_and_rebuilds_registry(empty_registry: PluginRegistry, dummy_bundle: LoadedPluginBundle) -> None:
    """replace_all clears existing state and registers new bundles."""
    empty_registry.register(dummy_bundle)

    new_bundle = dummy_bundle
    failures = [PluginLoadFailure(
        source_type="zip",
        source_path="/tmp/bad.zip",
        error_code="test_error",
        message="Test failure",
    )]

    empty_registry.replace_all([new_bundle], failures)

    registrations = empty_registry.list_registrations()
    assert len(registrations) == 1
    assert len(empty_registry.list_failures()) == 1


def test_get_registration_returns_plugin_by_id(empty_registry: PluginRegistry, dummy_bundle: LoadedPluginBundle) -> None:
    """get_registration returns the matching plugin registration."""
    empty_registry.register(dummy_bundle)

    registration = empty_registry.get_registration("plugin-test.example")

    assert registration.manifest.plugin_id == "plugin-test.example"
    assert registration.record.status == PluginStatus.LOADED.value


def test_get_registration_raises_for_unknown_plugin(empty_registry: PluginRegistry) -> None:
    """get_registration raises NotFoundError for unknown plugin_id."""
    with pytest.raises(NotFoundError, match="was not found"):
        empty_registry.get_registration("plugin-unknown.example")


def test_get_plugin_record_returns_record_by_id(empty_registry: PluginRegistry, dummy_bundle: LoadedPluginBundle) -> None:
    """get_plugin_record returns the plugin record."""
    empty_registry.register(dummy_bundle)

    record = empty_registry.get_plugin_record("plugin-test.example")

    assert record.plugin_id == "plugin-test.example"
    assert record.status == PluginStatus.LOADED.value


def test_get_plugin_returns_plugin_instance(empty_registry: PluginRegistry, dummy_bundle: LoadedPluginBundle) -> None:
    """get_plugin returns the actual plugin instance."""
    empty_registry.register(dummy_bundle)

    plugin = empty_registry.get_plugin("plugin-test.example")

    assert plugin is not None
    assert callable(getattr(plugin, "get_manifest"))


def test_get_plugin_raises_for_disabled_plugin(empty_registry: PluginRegistry, dummy_bundle: LoadedPluginBundle) -> None:
    """get_plugin raises ConflictError for disabled plugins unless include_disabled=True."""
    empty_registry.register(dummy_bundle)
    empty_registry.disable("plugin-test.example")

    with pytest.raises(ConflictError, match="currently disabled"):
        empty_registry.get_plugin("plugin-test.example", include_disabled=False)

    plugin = empty_registry.get_plugin("plugin-test.example", include_disabled=True)
    assert plugin is not None


def test_get_capabilities_returns_capabilities_dict(empty_registry: PluginRegistry, dummy_bundle: LoadedPluginBundle) -> None:
    """get_capabilities returns the plugin's capabilities dictionary."""
    empty_registry.register(dummy_bundle)

    capabilities = empty_registry.get_capabilities("plugin-test.example")

    assert capabilities == {"login": True}


def test_get_config_schema_returns_schema_dict(empty_registry: PluginRegistry, dummy_bundle: LoadedPluginBundle) -> None:
    """get_config_schema returns the plugin's config schema."""
    empty_registry.register(dummy_bundle)

    schema = empty_registry.get_config_schema("plugin-test.example")

    assert isinstance(schema, dict)


def test_get_account_schema_returns_schema_dict(empty_registry: PluginRegistry, dummy_bundle: LoadedPluginBundle) -> None:
    """get_account_schema returns the plugin's account schema."""
    empty_registry.register(dummy_bundle)

    schema = empty_registry.get_account_schema("plugin-test.example")

    assert isinstance(schema, dict)


def test_get_publish_schema_returns_schema_dict(empty_registry: PluginRegistry, dummy_bundle: LoadedPluginBundle) -> None:
    """get_publish_schema returns the plugin's publish schema."""
    empty_registry.register(dummy_bundle)

    schema = empty_registry.get_publish_schema("plugin-test.example")

    assert isinstance(schema, dict)


def test_get_style_templates_returns_dict(empty_registry: PluginRegistry, dummy_bundle: LoadedPluginBundle) -> None:
    """get_style_templates returns the plugin's style template payload."""
    empty_registry.register(dummy_bundle)

    payload = empty_registry.get_style_templates("plugin-test.example")

    assert isinstance(payload, dict)
    assert "items" in payload


def test_get_capability_index_groups_plugins_by_capability(empty_registry: PluginRegistry) -> None:
    """get_capability_index returns a mapping of capability names to plugin_ids."""
    bundle1 = _create_bundle_with_capability("plugin-one.example", ["login", "publish"])
    bundle2 = _create_bundle_with_capability("plugin-two.example", ["login", "analytics"])

    empty_registry.register(bundle1)
    empty_registry.register(bundle2)

    index = empty_registry.get_capability_index()

    assert "login" in index
    assert set(index["login"]) == {"plugin-one.example", "plugin-two.example"}
    assert "publish" in index
    assert index["publish"] == ["plugin-one.example"]
    assert "analytics" in index
    assert index["analytics"] == ["plugin-two.example"]


def test_find_by_capability_returns_matching_plugins(empty_registry: PluginRegistry) -> None:
    """find_by_capability returns all plugins that declare a capability."""
    bundle1 = _create_bundle_with_capability("plugin-one.example", ["login", "publish"])
    bundle2 = _create_bundle_with_capability("plugin-two.example", ["login", "analytics"])

    empty_registry.register(bundle1)
    empty_registry.register(bundle2)

    login_plugins = empty_registry.find_by_capability("login")

    assert len(login_plugins) == 2
    assert {r.manifest.plugin_id for r in login_plugins} == {"plugin-one.example", "plugin-two.example"}

    publish_plugins = empty_registry.find_by_capability("publish")
    assert len(publish_plugins) == 1
    assert publish_plugins[0].manifest.plugin_id == "plugin-one.example"


def test_disable_plugin_changes_status_to_disabled(empty_registry: PluginRegistry, dummy_bundle: LoadedPluginBundle) -> None:
    """disable sets the plugin status to DISABLED."""
    empty_registry.register(dummy_bundle)

    registration = empty_registry.disable("plugin-test.example")

    assert registration.record.status == PluginStatus.DISABLED.value


def test_enable_plugin_changes_status_to_loaded(empty_registry: PluginRegistry, dummy_bundle: LoadedPluginBundle) -> None:
    """enable sets the plugin status to LOADED."""
    empty_registry.register(dummy_bundle)
    empty_registry.disable("plugin-test.example")

    registration = empty_registry.enable("plugin-test.example")

    assert registration.record.status == PluginStatus.LOADED.value


def test_list_registrations_sorts_by_plugin_id(empty_registry: PluginRegistry) -> None:
    """list_registrations returns plugins sorted by plugin_id."""
    bundle1 = _create_bundle_with_capability("plugin-zebra.example", ["login"])
    bundle2 = _create_bundle_with_capability("plugin-alpha.example", ["login"])

    empty_registry.register(bundle1)
    empty_registry.register(bundle2)

    registrations = empty_registry.list_registrations()

    assert registrations[0].manifest.plugin_id == "plugin-alpha.example"
    assert registrations[1].manifest.plugin_id == "plugin-zebra.example"


def test_list_plugin_records_returns_records_only(empty_registry: PluginRegistry, dummy_bundle: LoadedPluginBundle) -> None:
    """list_plugin_records returns only PluginRecord objects."""
    empty_registry.register(dummy_bundle)

    records = empty_registry.list_plugin_records()

    assert len(records) == 1
    assert isinstance(records[0], PluginRecord)
    assert records[0].plugin_id == "plugin-test.example"


def _create_bundle_with_capability(plugin_id: str, capabilities: list[str]) -> LoadedPluginBundle:
    """Create a test LoadedPluginBundle with specified capabilities."""
    manifest = PluginManifest(
        plugin_id=plugin_id,
        name="Test Plugin",
        version="1.0.0",
        platform=plugin_id.replace("plugin-", ""),
        entry="src/plugin.py",
        capabilities=capabilities,
    )
    source = PluginSource(
        source_type="directory",
        source_path=f"/tmp/{plugin_id}",
        root_path=f"/tmp/{plugin_id}",
        manifest_path=f"/tmp/{plugin_id}/manifest.json",
        readme_path=f"/tmp/{plugin_id}/README.md",
    )
    record = PluginRecord(
        plugin_id=plugin_id,
        platform=plugin_id.replace("plugin-", ""),
        version="1.0.0",
        entry="src/plugin.py",
        status=PluginStatus.LOADED.value,
        capabilities={cap: True for cap in capabilities},
    )
    registration = PluginRegistration(
        manifest=manifest,
        source=source,
        record=record,
        manifest_capabilities=capabilities,
        runtime_manifest={"id": plugin_id, "platform": plugin_id.replace("plugin-", ""), "version": "1.0.0", "entry": "src/plugin.py"},
        capabilities={cap: True for cap in capabilities},
        config_schema={},
        account_schema={},
        style_templates={"items": [], "active": None, "default_style_id": 0},
        publish_schema={},
    )
    plugin = type("Plugin", (), {
        "get_manifest": lambda: {"id": plugin_id, "platform": plugin_id.replace("plugin-", ""), "version": "1.0.0", "entry": "src/plugin.py"},
        "get_capabilities": lambda: {cap: True for cap in capabilities},
    })()
    return LoadedPluginBundle(registration=registration, plugin=plugin)
