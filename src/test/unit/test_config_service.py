from pathlib import Path

from src.main.config.repository import ConfigRepository
from src.main.config.service import ConfigService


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
