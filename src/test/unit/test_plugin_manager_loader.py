"""Unit tests for PluginLoader filesystem scanning and loading logic."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from zipfile import ZipFile

import pytest

from src.main.common.errors import PluginLoadError, ValidationError
from src.main.plugin_manager.loader import PluginLoader
from src.main.plugin_manager.contracts import PLUGIN_SOURCE_DIRECTORY, PLUGIN_SOURCE_ZIP


@pytest.fixture
def clean_plugins_root(tmp_path: Path) -> Path:
    """Provide an empty plugins root directory."""
    plugins_root = tmp_path / "plugins"
    plugins_root.mkdir(parents=True, exist_ok=True)
    return plugins_root


@pytest.fixture
def loader(clean_plugins_root: Path, tmp_path: Path) -> PluginLoader:
    """Provide a PluginLoader instance."""
    return PluginLoader(plugins_root=clean_plugins_root, cache_root=tmp_path / "cache")


def test_scan_candidates_returns_empty_list_for_nonexistent_root(loader: PluginLoader) -> None:
    """Scanning a nonexistent root returns an empty list."""
    loader.plugins_root = Path("/nonexistent/path/that/does/not/exist")
    candidates = loader.scan_candidates()
    assert candidates == []


def test_scan_candidates_finds_plugin_directories(loader: PluginLoader) -> None:
    """Directory candidates starting with 'plugin-' are discovered."""
    (loader.plugins_root / "plugin-demo.example").mkdir()
    (loader.plugins_root / "plugin-another.demo").mkdir()
    (loader.plugins_root / "not-a-plugin").mkdir()

    candidates = loader.scan_candidates()

    assert len(candidates) == 2
    assert all(c.source_type == PLUGIN_SOURCE_DIRECTORY for c in candidates)
    assert {c.source_path.name for c in candidates} == {"plugin-demo.example", "plugin-another.demo"}


def test_scan_candidates_finds_plugin_zip_archives(loader: PluginLoader) -> None:
    """Zip archive candidates starting with 'plugin-' are discovered."""
    (loader.plugins_root / "plugin-demo.example.zip").touch()
    (loader.plugins_root / "plugin-another.demo.zip").touch()
    (loader.plugins_root / "not-a-plugin.zip").touch()

    candidates = loader.scan_candidates()

    assert len(candidates) == 2
    assert all(c.source_type == PLUGIN_SOURCE_ZIP for c in candidates)
    assert {c.source_path.name for c in candidates} == {"plugin-demo.example.zip", "plugin-another.demo.zip"}


def test_scan_candidates_sorts_by_priority(loader: PluginLoader) -> None:
    """Directory sources are prioritized over zip sources."""
    (loader.plugins_root / "plugin-demo.example").mkdir()
    (loader.plugins_root / "plugin-demo.example.zip").touch()

    candidates = loader.scan_candidates()

    assert len(candidates) == 2
    assert candidates[0].source_type == PLUGIN_SOURCE_DIRECTORY
    assert candidates[1].source_type == PLUGIN_SOURCE_ZIP


def test_load_candidate_fails_without_manifest(loader: PluginLoader) -> None:
    """Loading a candidate without manifest.json raises PluginLoadError."""
    plugin_root = loader.plugins_root / "plugin-missing.manifest"
    plugin_root.mkdir()
    (plugin_root / "README.md").write_text("# Test\n")

    with pytest.raises(PluginLoadError, match="manifest was not found"):
        loader.load_candidate(
            loader.scan_candidates()[0] if loader.scan_candidates()
            else type("Obj", (), {"source_type": "directory", "source_path": plugin_root})()
        )


def test_load_candidate_fails_without_readme(loader: PluginLoader) -> None:
    """Loading a candidate without README.md raises PluginLoadError."""
    plugin_root = loader.plugins_root / "plugin-missing.readme"
    src_root = plugin_root / "src"
    src_root.mkdir(parents=True, exist_ok=True)

    manifest = {
        "id": "plugin-missing.readme",
        "name": "Missing README",
        "version": "1.0.0",
        "platform": "missing.readme",
        "entry": "src/plugin.py",
        "capabilities": ["login"],
    }
    (plugin_root / "manifest.json").write_text(json.dumps(manifest))

    with pytest.raises(PluginLoadError, match="README.md was not found"):
        loader.load_candidate(
            loader.scan_candidates()[0] if loader.scan_candidates()
            else type("Obj", (), {"source_type": "directory", "source_path": plugin_root})()
        )


def test_load_candidate_fails_with_invalid_entry_path(loader: PluginLoader) -> None:
    """Loading a candidate with a nonexistent entry path raises PluginLoadError."""
    plugin_root = _write_minimal_plugin_structure(
        loader.plugins_root / "plugin-bad.entry",
        plugin_id="plugin-bad.entry",
        manifest_entry="nonexistent/plugin.py",
    )

    with pytest.raises(PluginLoadError, match="entry file.*not found"):
        loader.load_candidate(
            loader.scan_candidates()[0] if loader.scan_candidates()
            else type("Obj", (), {"source_type": "directory", "source_path": plugin_root})()
        )


def test_load_candidate_fails_with_invalid_manifest_json(loader: PluginLoader) -> None:
    """Loading a candidate with malformed manifest.json raises PluginLoadError."""
    plugin_root = loader.plugins_root / "plugin-bad.json"
    plugin_root.mkdir()
    (plugin_root / "manifest.json").write_text("{invalid json}")

    with pytest.raises(PluginLoadError, match="not valid JSON"):
        loader.load_candidate(
            loader.scan_candidates()[0] if loader.scan_candidates()
            else type("Obj", (), {"source_type": "directory", "source_path": plugin_root})()
        )


def test_load_all_returns_bundles_and_failures(loader: PluginLoader) -> None:
    """load_all separates successfully loaded plugins from failures."""
    _write_minimal_plugin_structure(
        loader.plugins_root / "plugin-good.example",
        plugin_id="plugin-good.example",
    )

    bad_plugin = loader.plugins_root / "plugin-bad.example"
    bad_plugin.mkdir()
    (bad_plugin / "manifest.json").write_text("{invalid}")

    bundles, failures = loader.load_all()

    assert len(bundles) == 1
    assert bundles[0].registration.manifest.plugin_id == "plugin-good.example"
    assert len(failures) == 1
    assert failures[0].error_code == "plugin_load_error"


def test_resolve_source_for_directory_candidate(loader: PluginLoader) -> None:
    """Resolving a directory candidate returns expected PluginSource."""
    plugin_root = loader.plugins_root / "plugin-demo.example"
    plugin_root.mkdir()

    candidate = type("Candidate", (), {"source_type": PLUGIN_SOURCE_DIRECTORY, "source_path": plugin_root})()
    source = loader.resolve_source(candidate)

    assert source.source_type == PLUGIN_SOURCE_DIRECTORY
    assert source.root_path == plugin_root
    assert source.manifest_path == plugin_root / "manifest.json"
    assert source.readme_path == plugin_root / "README.md"


def test_prepare_zip_source_extracts_to_cache(loader: PluginLoader) -> None:
    """Zip sources are extracted to cache and PluginSource is returned."""
    archive_path = loader.plugins_root / "plugin-zip.example.zip"
    _write_valid_plugin_zip(archive_path, plugin_id="plugin-zip.example")

    candidate = type("Candidate", (), {"source_type": PLUGIN_SOURCE_ZIP, "source_path": archive_path})()
    source = loader._prepare_zip_source(candidate)

    assert source.source_type == PLUGIN_SOURCE_ZIP
    assert source.root_path.exists()
    assert (source.root_path / "manifest.json").exists()
    assert source.extracted_path is not None


def test_resolve_duplicate_keeps_lower_priority_source(loader: PluginLoader) -> None:
    """When duplicate plugin_ids exist, the higher-priority source is kept."""
    dir_plugin_root = _write_minimal_plugin_structure(
        loader.plugins_root / "plugin-duplicate.example",
        plugin_id="plugin-duplicate.example",
    )
    zip_plugin_path = loader.plugins_root / "plugin-duplicate.example.zip"
    _write_valid_plugin_zip(zip_plugin_path, plugin_id="plugin-duplicate.example")

    bundles, failures = loader.load_all()

    assert len(bundles) == 1
    assert bundles[0].registration.source.source_type == PLUGIN_SOURCE_DIRECTORY
    assert len(failures) == 1
    assert failures[0].error_code == "conflict"


def _write_minimal_plugin_structure(plugin_root: Path, *, plugin_id: str, manifest_entry: str = "src/plugin.py") -> Path:
    """Write minimal plugin structure for testing."""
    src_root = plugin_root / "src"
    src_root.mkdir(parents=True, exist_ok=True)

    manifest = {
        "id": plugin_id,
        "name": "Test Plugin",
        "version": "1.0.0",
        "platform": plugin_id.replace("plugin-", ""),
        "entry": manifest_entry,
        "capabilities": ["login"],
    }
    (plugin_root / "manifest.json").write_text(json.dumps(manifest))
    (plugin_root / "README.md").write_text(f"# {plugin_id}\n")

    if manifest_entry == "src/plugin.py":
        (src_root / "plugin.py").write_text(_build_dummy_plugin_source(plugin_id))

    return plugin_root


def _write_valid_plugin_zip(archive_path: Path, *, plugin_id: str) -> Path:
    """Write a valid plugin zip archive for testing."""
    archive_path.parent.mkdir(parents=True, exist_ok=True)

    manifest = {
        "id": plugin_id,
        "name": "Test Plugin",
        "version": "1.0.0",
        "platform": plugin_id.replace("plugin-", ""),
        "entry": "src/plugin.py",
        "capabilities": ["login"],
    }

    with ZipFile(archive_path, "w") as archive:
        archive.writestr("manifest.json", json.dumps(manifest))
        archive.writestr("README.md", f"# {plugin_id}\n")
        archive.writestr("src/plugin.py", _build_dummy_plugin_source(plugin_id))

    return archive_path


def _build_dummy_plugin_source(plugin_id: str) -> str:
    """Build minimal plugin source that passes validation."""
    return "\n".join([
        "class DummyPlugin:",
        "    def get_manifest(self):",
        f"        return {{'id': '{plugin_id}', 'platform': '{plugin_id.replace('plugin-', '')}', 'version': '1.0.0', 'entry': 'src/plugin.py'}}",
        "",
        "    def get_capabilities(self):",
        "        return {}",
        "",
        "    def get_config_schema(self):",
        "        return {}",
        "",
        "    def get_account_schema(self):",
        "        return {}",
        "",
        "    def get_style_templates(self):",
        "        return {'items': [], 'active': None, 'default_style_id': 0}",
        "",
        "    def validate_config(self, payload):",
        "        return {}",
        "",
        "    def validate_account_context(self, payload):",
        "        return {}",
        "",
        "    def activate_account(self, payload):",
        "        return {}",
        "",
        "    def get_active_account(self):",
        "        return {}",
        "",
        "    def get_session_state(self):",
        "        return {}",
        "",
        "    def login(self, payload):",
        "        return {}",
        "",
        "    def transform_content(self, payload):",
        "        return {}",
        "",
        "    def get_publish_schema(self):",
        "        return {}",
        "",
        "    def validate_publish_payload(self, payload):",
        "        return {}",
        "",
        "    def create_draft(self, payload):",
        "        return {}",
        "",
        "    def publish(self, payload):",
        "        return {}",
        "",
        "    def upload_asset(self, payload):",
        "        return {}",
        "",
        "    def get_task(self, task_id):",
        "        return {}",
        "",
        "    def resolve_challenge(self, payload):",
        "        return {}",
        "",
        "    def poll_messages(self, payload):",
        "        return {}",
        "",
        "    def ack_messages(self, payload):",
        "        return {}",
        "",
        "    def invoke_action_callback(self, payload):",
        "        return {}",
        "",
        "def get_plugin():",
        "    return DummyPlugin()",
        "",
    ])
