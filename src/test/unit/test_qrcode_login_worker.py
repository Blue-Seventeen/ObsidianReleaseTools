from __future__ import annotations

from pathlib import Path

from src.main.accounts.qrcode_login_service import QrcodeLoginService, QrcodeLoginStatus
from src.main.accounts import qrcode_worker
from src.main.accounts.qrcode_worker import QrcodeLoginWorker
from src.main.browser.service import PlatformBrowserProvider


class FakeTab:
    url = "https://mp.weixin.qq.com/cgi-bin/home?t=home/index&token=token-123"


class FakeSession:
    def __init__(self) -> None:
        self.profile_path = "fake-profile"
        self.closed = False
        self.provider = None
        self.key = object()
        self.browser = object()
        self.tab = FakeTab()

    def get_browser(self):
        return self.browser

    def latest_tab(self):
        return self.tab

    def close(self):
        self.closed = True


class FakeBrowserProvider:
    def __init__(self) -> None:
        self.session = FakeSession()
        self.session.provider = self
        self.created_payloads: list[dict] = []
        self.released = False

    def create_task_session(self, **kwargs):
        self.created_payloads.append(dict(kwargs))
        return self.session

    def release_session(self, session, *, close=True):
        assert session is self.session
        self.released = True
        if close:
            session.close()
        return True


class FakePluginManager:
    def __init__(self, plugin) -> None:
        self.plugin = plugin

    def get_plugin(self, plugin_id: str):
        assert plugin_id == "plugin-demo"
        return self.plugin


class FakeAccountService:
    def __init__(self) -> None:
        self.saved: list[dict] = []

    def upsert_account(self, **kwargs):
        self.saved.append(dict(kwargs))
        return kwargs


class FakeQrcodePlugin:
    def __init__(self, qr_path: Path) -> None:
        self.qr_path = qr_path
        self.calls: list[str] = []
        self.received_browser = None
        self.received_tab = None
        self.poll_count = 0

    def get_capabilities(self) -> dict:
        return {
            "challenge_types": ["qrcode"],
            "qrcode_login": {"start": True, "poll": True, "refresh": True, "cancel": True},
        }

    def start_qrcode_login(self, payload: dict) -> dict:
        self.calls.append("start_qrcode_login")
        self.received_browser = payload.get("browser")
        self.received_tab = payload.get("tab")
        return {
            "ok": True,
            "code": "WECHAT_QRCODE_STATUS",
            "message": "waiting",
            "result": {"status": "waiting_scan", "qr_image_path": str(self.qr_path)},
            "task": {"task_id": payload["task_id"], "status": "waiting_scan"},
            "challenge": {"type": "qrcode", "payload": {"qr_image_path": str(self.qr_path)}},
            "errors": [],
            "meta": {},
        }

    def poll_qrcode_login(self, payload: dict) -> dict:
        self.calls.append("poll_qrcode_login")
        self.poll_count += 1
        if self.poll_count == 1:
            return {
                "ok": True,
                "code": "WECHAT_QRCODE_STATUS",
                "message": "scanned",
                "result": {"status": "scanned"},
                "task": {"task_id": payload["task_id"], "status": "scanned"},
                "challenge": {"type": "qrcode", "payload": {"status": "scanned"}},
                "errors": [],
                "meta": {},
            }
        return {
            "ok": True,
            "code": "WECHAT_QRCODE_STATUS",
            "message": "logged in",
            "result": {
                "status": "logged_in",
                "account_id": "wechat-main",
                "display_name": "Main WeChat",
                "credentials": {"login_method": "qrcode", "token": "token-123"},
                "session_summary": {"status": "logged_in"},
            },
            "task": {"task_id": payload["task_id"], "status": "logged_in"},
            "challenge": None,
            "errors": [],
            "meta": {},
        }

    def cancel_qrcode_login(self, payload: dict) -> dict:
        self.calls.append("cancel_qrcode_login")
        return {"ok": True, "result": {"status": "cancelled"}}


def _fresh_qrcode_service() -> QrcodeLoginService:
    service = QrcodeLoginService()
    service._tasks.clear()
    return service


def test_qrcode_worker_uses_platform_browser_provider_and_saves_login(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(qrcode_worker, "POLL_INTERVAL", 0)

    qrcode_service = _fresh_qrcode_service()
    task = qrcode_service.create_task(plugin_id="plugin-demo", account_id=None, display_name=None)
    qr_path = tmp_path / "qr.png"
    qr_path.write_bytes(b"png")

    plugin = FakeQrcodePlugin(qr_path)
    provider = FakeBrowserProvider()
    account_service = FakeAccountService()
    worker = QrcodeLoginWorker(
        plugin_manager=FakePluginManager(plugin),
        account_service=account_service,
        qrcode_service=qrcode_service,
        browser_provider=provider,
    )

    worker._run_login_flow(task.task_id)
    saved_task = qrcode_service.get_task(task.task_id)

    assert provider.created_payloads[0]["plugin_id"] == "plugin-demo"
    assert provider.created_payloads[0]["task_id"] == task.task_id
    assert provider.released is True
    assert provider.session.closed is True
    assert plugin.received_browser is provider.session.browser
    assert plugin.received_tab is provider.session.tab
    assert plugin.calls == ["start_qrcode_login", "poll_qrcode_login", "poll_qrcode_login"]
    assert saved_task.status == QrcodeLoginStatus.LOGGED_IN
    assert saved_task.account_id == "wechat-main"
    assert account_service.saved[0]["credentials"]["token"] == "token-123"


def test_qrcode_worker_source_does_not_import_legacy_browser_manager() -> None:
    source = Path(qrcode_worker.__file__).read_text(encoding="utf-8")

    assert "src.main.infra.browser_manager" not in source
    assert "get_browser_manager" not in source


def test_platform_browser_provider_creates_task_scoped_temporary_session(tmp_path: Path) -> None:
    provider = PlatformBrowserProvider(state_root=tmp_path)

    session = provider.create_task_session(
        plugin_id="plugin/demo",
        account_id="acct-1",
        task_id="task-1",
    )
    profile_path = Path(session.profile_path)

    assert "_temporary" in profile_path.parts
    assert profile_path.exists()
    assert session.delete_profile_on_close is True
    assert provider.release_session(session, close=True) is True
    assert not profile_path.exists()
