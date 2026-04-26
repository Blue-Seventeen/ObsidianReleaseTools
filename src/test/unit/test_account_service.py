from pathlib import Path
from typing import Any

from src.main.accounts.enhanced_service import EnhancedAccountService
from src.main.accounts.privacy_repository import AccountPrivacyRepository, PrivacyAccountRepository
from src.main.config.repository import ConfigRepository
from src.main.config.service import ConfigService


class StubPlugin:
    def __init__(self) -> None:
        self.validate_payloads: list[dict[str, Any]] = []
        self.activate_payloads: list[dict[str, Any]] = []

    def validate_account_context(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.validate_payloads.append(dict(payload))
        return {"valid": True}

    def activate_account(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.activate_payloads.append(dict(payload))
        return {
            "active": True,
            "account_id": payload["account_id"],
            "display_name": payload["display_name"],
        }


def test_account_service_can_select_default_and_activate_it(tmp_path: Path) -> None:
    root_path = tmp_path / "workspace"
    root_path.mkdir()

    config_service = ConfigService(
        repository=ConfigRepository(file_path=root_path / "res" / "runtime" / "platform_config.json"),
        root_path=root_path,
    )
    privacy_repository = AccountPrivacyRepository(root_path / "res" / "db" / "privacy.db")
    account_service = EnhancedAccountService(
        repository=PrivacyAccountRepository(privacy_repository=privacy_repository),
        config_service=config_service,
        privacy_repository=privacy_repository,
    )

    config_service.update_global_config({"marker_name": "CustomMarker"})
    config_service.update_plugin_config(
        "plugin.demo",
        {
            "publish": {"mode": "draft"},
            "browser_path": "plugin-browser.exe",
        },
    )

    first = account_service.upsert_account(
        "plugin.demo",
        "wechat-main",
        display_name="Main",
        credentials={"appid": "app-main"},
    )
    second = account_service.upsert_account(
        "plugin.demo",
        "wechat-backup",
        display_name="Backup",
        is_default=True,
        config={"author": "Backup Author"},
        credentials={"appid": "app-backup", "cookie": "cookie-backup"},
    )

    assert first["is_default"] is True
    assert second["is_default"] is True

    accounts = account_service.list_accounts_by_plugin("plugin.demo")
    assert [item["account_id"] for item in accounts] == ["wechat-backup", "wechat-main"]
    assert accounts[0]["is_default"] is True
    assert accounts[1]["is_default"] is False

    plugin = StubPlugin()
    activated = account_service.activate_account("plugin.demo", plugin=plugin)

    assert activated["active"] is True
    assert activated["account_id"] == "wechat-backup"
    assert activated["display_name"] == "Backup"
    assert plugin.validate_payloads[0]["marker_name"] == "CustomMarker"
    assert plugin.validate_payloads[0]["author"] == "Backup Author"
    assert plugin.validate_payloads[0]["publish"] == {"mode": "draft"}
    assert plugin.activate_payloads[0]["appid"] == "app-backup"
    assert plugin.activate_payloads[0]["cookie"] == "cookie-backup"

    active_summary = account_service.get_active_account_summary("plugin.demo")
    assert active_summary["active"] is True
    assert active_summary["account_id"] == "wechat-backup"
    assert "activated_at" in active_summary

    updated = account_service.update_session_summary(
        "plugin.demo",
        "wechat-backup",
        {"logged_in": True, "browser_session_id": "session-001"},
    )
    assert updated["session_summary"] == {
        "logged_in": True,
        "browser_session_id": "session-001",
    }

    stored = account_service.get_account("plugin.demo", "wechat-backup")
    assert stored["credentials"] == {
        "appid": "app-backup",
        "cookie": "cookie-backup",
    }
    assert stored["session_summary"] == {
        "logged_in": True,
        "browser_session_id": "session-001",
    }
