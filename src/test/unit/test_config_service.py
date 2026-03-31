import json
from pathlib import Path

from src.main.config.catalog import get_supported_config_files
from src.main.config.repository import ConfigRepository
from src.main.config.service import ConfigService


def test_config_bootstrap_creates_template_and_formal_config_files(tmp_path: Path) -> None:
    root_path = tmp_path / "workspace"
    root_path.mkdir()

    service = ConfigService(root_path=root_path)
    config = service.get_global_config()

    config_root = root_path / "res" / "config"
    template_root = root_path / "res" / "template_config"

    for file_name in get_supported_config_files():
        assert (config_root / file_name).exists()
        assert (template_root / file_name.replace(".json", ".template.json")).exists()

    assert config["marker_name"] == "Hack3rxReleaseTools"
    assert config["general"]["article_marker_enabled"] is True
    assert config["general"]["article_marker_name"] == "Hack3rxReleaseTools"
    assert Path(config["runtime_path"]) == (root_path / "res" / "runtime").resolve()
    assert Path(config["plugin_scan_path"]) == (root_path / "plugins").resolve()


def test_bootstrap_restores_missing_template_and_supplements_missing_config_fields(tmp_path: Path) -> None:
    root_path = tmp_path / "workspace"
    root_path.mkdir()

    service = ConfigService(root_path=root_path)
    service.get_global_config()

    template_path = root_path / "res" / "template_config" / "settings.template.json"
    template_path.unlink()

    settings_path = root_path / "res" / "config" / "settings.json"
    settings_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "general": {
                    "language": "en-US",
                },
            },
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    repository = ConfigRepository(root_path=root_path)
    config = repository.read_global_config()

    assert template_path.exists()
    assert config["general"]["language"] == "en-US"
    assert config["general"]["article_marker_enabled"] is True
    assert config["appearance"]["theme_mode"] == "dark"

    stored_settings = json.loads(settings_path.read_text(encoding="utf-8"))
    assert stored_settings["general"]["language"] == "en-US"
    assert stored_settings["general"]["article_marker_name"] == "Hack3rxReleaseTools"
    assert stored_settings["appearance"]["interface_scale_percent"] == 100


def test_legacy_platform_config_is_migrated_only_on_first_bootstrap(tmp_path: Path) -> None:
    root_path = tmp_path / "workspace"
    legacy_path = root_path / "res" / "runtime" / "platform_config.json"
    legacy_path.parent.mkdir(parents=True, exist_ok=True)
    legacy_path.write_text(
        json.dumps(
            {
                "global_config": {
                    "marker_name": "LegacyMarker",
                    "default_browser_path": "tools/browser/chrome.exe",
                    "plugin_scan_path": "custom_plugins",
                    "vault_path": "vault",
                    "attachment_path": "assets",
                },
                "plugin_configs": {
                    "plugin.demo": {
                        "publish": {
                            "mode": "draft",
                        }
                    }
                },
            },
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    service = ConfigService(root_path=root_path)
    config = service.get_global_config()

    assert config["marker_name"] == "LegacyMarker"
    assert Path(config["default_browser_path"]) == (root_path / "tools" / "browser" / "chrome.exe").resolve()
    assert Path(config["plugin_scan_path"]) == (root_path / "custom_plugins").resolve()
    assert Path(config["vault_path"]) == (root_path / "vault").resolve()
    assert Path(config["attachment_path"]) == (root_path / "vault" / "assets").resolve()
    assert service.get_plugin_config("plugin.demo") == {"publish": {"mode": "draft"}}

    settings_path = root_path / "res" / "config" / "settings.json"
    stored_settings = json.loads(settings_path.read_text(encoding="utf-8"))
    assert stored_settings["general"]["article_marker_name"] == "LegacyMarker"

    service.update_global_config({"marker_name": "NewMarker"})
    reloaded = service.get_global_config()
    assert reloaded["marker_name"] == "NewMarker"


def test_get_merged_runtime_config_uses_expected_precedence(tmp_path: Path) -> None:
    root_path = tmp_path / "workspace"
    root_path.mkdir()

    repository = ConfigRepository(file_path=root_path / "res" / "runtime" / "platform_config.json")
    service = ConfigService(repository=repository, root_path=root_path)

    service.update_global_config(
        {
            "vault_path": "vault",
            "attachment_path": "assets",
            "default_browser_path": "tools/browser/chrome.exe",
        }
    )
    service.update_plugin_config(
        "plugin.demo",
        {
            "browser_path": "plugin-browser.exe",
            "publish": {
                "mode": "draft",
                "theme": "plugin-theme",
            },
        },
    )

    merged = service.get_merged_runtime_config(
        "plugin.demo",
        account_id="wechat-main",
        display_name="Main WeChat",
        account_config={
            "author": "Alice",
            "publish": {
                "theme": "account-theme",
            },
        },
        credentials={
            "appid": "wx-app-id",
            "cookie": "cookie-value",
        },
        overrides={
            "headless": True,
            "publish": {
                "mode": "one_click",
            },
        },
    )

    assert merged["plugin_id"] == "plugin.demo"
    assert merged["account_id"] == "wechat-main"
    assert merged["display_name"] == "Main WeChat"
    assert merged["marker_name"] == "Hack3rxReleaseTools"
    assert Path(merged["vault_path"]) == (root_path / "vault").resolve()
    assert Path(merged["attachment_path"]) == (root_path / "vault" / "assets").resolve()
    assert Path(merged["runtime_path"]) == (root_path / "res" / "runtime").resolve()
    assert Path(merged["plugin_scan_path"]) == (root_path / "plugins").resolve()
    assert Path(merged["global_config"]["default_browser_path"]) == (root_path / "tools" / "browser" / "chrome.exe").resolve()
    assert merged["browser_path"] == "plugin-browser.exe"
    assert merged["author"] == "Alice"
    assert merged["appid"] == "wx-app-id"
    assert merged["cookie"] == "cookie-value"
    assert merged["headless"] is True
    assert merged["publish"] == {
        "mode": "one_click",
        "theme": "account-theme",
    }
    assert merged["plugin_config"]["publish"] == {
        "mode": "draft",
        "theme": "plugin-theme",
    }
    assert merged["credentials"] == {
        "appid": "wx-app-id",
        "cookie": "cookie-value",
    }
