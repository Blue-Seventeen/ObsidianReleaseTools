from __future__ import annotations

import json
import shutil
from pathlib import Path
from zipfile import ZipFile

from src.main.plugin_manager.service import PluginManagerService


REPO_ROOT = Path(__file__).resolve().parents[3]


def test_service_loads_wechat_plugin_and_reports_stale_zip_failure(tmp_path: Path) -> None:
    service = PluginManagerService(
        plugins_root=REPO_ROOT / "plugins",
        cache_root=tmp_path / "cache",
    )

    snapshot = service.refresh()
    plugin = service.get_plugin_details("plugin-mp.weixin.qq.com")

    assert any(item["plugin_id"] == "plugin-mp.weixin.qq.com" for item in snapshot["plugins"])
    assert plugin["source_type"] == "directory"
    assert plugin["capabilities"]["web_console"] is True
    assert "properties" in plugin["config_schema"]
    assert any(
        failure["error_code"] == "plugin_load_error"
        for failure in snapshot["failures"]
    )


def test_service_prefers_directory_over_duplicate_zip_source(tmp_path: Path) -> None:
    plugins_root = tmp_path / "plugins"
    plugins_root.mkdir(parents=True, exist_ok=True)

    _write_valid_plugin_directory(plugins_root / "plugin-demo.example", plugin_id="plugin-demo.example")
    _write_valid_plugin_archive(plugins_root / "plugin-demo.example.zip", plugin_id="plugin-demo.example")

    service = PluginManagerService(
        plugins_root=plugins_root,
        cache_root=tmp_path / "cache",
    )

    snapshot = service.refresh()
    plugin = service.get_plugin_details("plugin-demo.example")

    assert len(snapshot["plugins"]) == 1
    assert plugin["source_type"] == "directory"
    assert any(failure["error_code"] == "conflict" for failure in snapshot["failures"])


def test_service_loads_zip_only_plugin_source(tmp_path: Path) -> None:
    plugins_root = tmp_path / "plugins"
    plugins_root.mkdir(parents=True, exist_ok=True)

    _write_valid_plugin_archive(plugins_root / "plugin-demo.example.zip", plugin_id="plugin-demo.example")

    service = PluginManagerService(
        plugins_root=plugins_root,
        cache_root=tmp_path / "cache",
    )

    snapshot = service.refresh()
    plugin = service.get_plugin_details("plugin-demo.example")

    assert len(snapshot["plugins"]) == 1
    assert snapshot["failures"] == []
    assert plugin["source_type"] == "zip"
    assert plugin["status"] == "loaded"


def test_service_records_invalid_plugin_shape_as_failure(tmp_path: Path) -> None:
    plugins_root = tmp_path / "plugins"
    bad_plugin_root = plugins_root / "plugin-invalid.example"
    src_root = bad_plugin_root / "src"
    src_root.mkdir(parents=True, exist_ok=True)

    manifest = {
        "id": "plugin-invalid.example",
        "name": "Invalid Plugin",
        "version": "0.1.0",
        "platform": "invalid.example",
        "entry": "src/plugin.py",
        "capabilities": ["login"],
    }
    (bad_plugin_root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (bad_plugin_root / "README.md").write_text("# Invalid Plugin\n", encoding="utf-8")
    (src_root / "plugin.py").write_text(
        "\n".join(
            [
                "class BrokenPlugin:",
                "    def get_manifest(self):",
                "        return {",
                "            'id': 'plugin-invalid.example',",
                "            'platform': 'invalid.example',",
                "            'version': '0.1.0',",
                "            'entry': 'src/plugin.py',",
                "        }",
                "",
                "def get_plugin():",
                "    return BrokenPlugin()",
                "",
            ]
        ),
        encoding="utf-8",
    )

    service = PluginManagerService(
        plugins_root=plugins_root,
        cache_root=tmp_path / "cache",
    )

    snapshot = service.refresh()

    assert snapshot["plugins"] == []
    assert len(snapshot["failures"]) == 1
    assert snapshot["failures"][0]["error_code"] == "plugin_load_error"
    assert "missing_methods" in snapshot["failures"][0]["details"]
    assert "get_capabilities" in snapshot["failures"][0]["details"]["missing_methods"]


def _write_valid_plugin_directory(plugin_root: Path, *, plugin_id: str) -> None:
    src_root = plugin_root / "src"
    src_root.mkdir(parents=True, exist_ok=True)

    manifest = {
        "id": plugin_id,
        "name": "Demo Plugin",
        "version": "1.0.0",
        "platform": plugin_id.replace("plugin-", ""),
        "entry": "src/plugin.py",
        "capabilities": ["login", "publish"],
    }

    (plugin_root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (plugin_root / "README.md").write_text("# Demo Plugin\n", encoding="utf-8")
    (src_root / "plugin.py").write_text(_build_valid_plugin_source(plugin_id), encoding="utf-8")


def _write_valid_plugin_archive(archive_path: Path, *, plugin_id: str) -> None:
    archive_path.parent.mkdir(parents=True, exist_ok=True)

    manifest = {
        "id": plugin_id,
        "name": "Demo Plugin",
        "version": "1.0.0",
        "platform": plugin_id.replace("plugin-", ""),
        "entry": "src/plugin.py",
        "capabilities": ["login", "publish"],
    }

    with ZipFile(archive_path, "w") as archive:
        archive.writestr("manifest.json", json.dumps(manifest))
        archive.writestr("README.md", "# Demo Plugin\n")
        archive.writestr("src/plugin.py", _build_valid_plugin_source(plugin_id))


def _build_valid_plugin_source(plugin_id: str) -> str:
    platform = plugin_id.replace("plugin-", "")
    return "\n".join(
        [
            "class DemoPlugin:",
            "    def get_manifest(self):",
            f"        return {{'id': '{plugin_id}', 'platform': '{platform}', 'version': '1.0.0', 'entry': 'src/plugin.py'}}",
            "",
            "    def get_capabilities(self):",
            "        return {'demo': True}",
            "",
            "    def get_config_schema(self):",
            "        return {'properties': {}}",
            "",
            "    def get_account_schema(self):",
            "        return {'properties': {}}",
            "",
            "    def get_style_templates(self):",
            "        return {'items': [], 'active': None, 'default_style_id': 0}",
            "",
            "    def validate_config(self, payload):",
            "        return {'ok': True}",
            "",
            "    def validate_account_context(self, payload):",
            "        return {'ok': True}",
            "",
            "    def activate_account(self, payload):",
            "        return {'ok': True}",
            "",
            "    def get_active_account(self):",
            "        return {'active': False}",
            "",
            "    def get_session_state(self):",
            "        return {'logged_in': False}",
            "",
            "    def login(self, payload=None):",
            "        return {'ok': True}",
            "",
            "    def transform_content(self, payload):",
            "        return {'html': ''}",
            "",
            "    def get_publish_schema(self):",
            "        return {'properties': {}}",
            "",
            "    def validate_publish_payload(self, payload):",
            "        return {'ok': True}",
            "",
            "    def create_draft(self, payload):",
            "        return {'ok': True}",
            "",
            "    def publish(self, payload):",
            "        return {'ok': True}",
            "",
            "    def upload_asset(self, payload):",
            "        return {'ok': True}",
            "",
            "    def get_task(self, task_id):",
            "        return {'status': 'pending'}",
            "",
            "    def resolve_challenge(self, payload):",
            "        return {'ok': True}",
            "",
            "    def poll_messages(self, payload=None):",
            "        return {'messages': []}",
            "",
            "    def ack_messages(self, payload=None):",
            "        return {'ok': True}",
            "",
            "    def invoke_action_callback(self, payload):",
            "        return {'ok': True}",
            "",
            "def get_plugin():",
            "    return DemoPlugin()",
            "",
        ]
    )
