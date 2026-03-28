from __future__ import annotations

import pytest

from src.main.common.errors import PluginLoadError, ValidationError
from src.main.plugin_manager.contracts import REQUIRED_PLUGIN_METHODS
from src.main.plugin_manager.validator import validate_manifest, validate_plugin_instance


class DummyPlugin:
    def __init__(self, *, missing_methods: set[str] | None = None) -> None:
        self.missing_methods = missing_methods or set()

    def __getattr__(self, name: str):
        if name in self.missing_methods:
            raise AttributeError(name)
        if name not in REQUIRED_PLUGIN_METHODS:
            raise AttributeError(name)
        if name == "get_manifest":
            return lambda: {
                "id": "plugin-demo.example",
                "platform": "demo.example",
                "version": "1.0.0",
                "entry": "src/plugin.py",
            }
        return lambda *args, **kwargs: {}


def test_validate_manifest_normalizes_entry_path() -> None:
    manifest = validate_manifest(
        {
            "id": "plugin-demo.example",
            "name": "Demo Plugin",
            "version": "1.0.0",
            "platform": "demo.example",
            "entry": "src\\plugin.py",
            "capabilities": ["login", "publish"],
        }
    )

    assert manifest.plugin_id == "plugin-demo.example"
    assert manifest.entry == "src/plugin.py"
    assert manifest.entry_path.as_posix() == "src/plugin.py"
    assert manifest.capabilities == ["login", "publish"]


def test_validate_manifest_rejects_parent_relative_entry() -> None:
    with pytest.raises(ValidationError, match="safe relative path"):
        validate_manifest(
            {
                "id": "plugin-demo.example",
                "name": "Demo Plugin",
                "version": "1.0.0",
                "platform": "demo.example",
                "entry": "../plugin.py",
                "capabilities": ["login"],
            }
        )


def test_validate_plugin_instance_reports_missing_required_methods() -> None:
    manifest = validate_manifest(
        {
            "id": "plugin-demo.example",
            "name": "Demo Plugin",
            "version": "1.0.0",
            "platform": "demo.example",
            "entry": "src/plugin.py",
            "capabilities": ["login"],
        }
    )

    with pytest.raises(PluginLoadError, match="required platform methods"):
        validate_plugin_instance(
            DummyPlugin(missing_methods={"ack_messages"}),
            manifest=manifest,
        )
