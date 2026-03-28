import sys
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from api.wechat_client import WechatApiClient
from common.config import build_settings, clear_persisted_settings, has_persisted_settings, persist_settings


def test_ephemeral_token_cache_does_not_write_env_file(tmp_path) -> None:
    env_file = tmp_path / ".env"
    settings = build_settings(
        {
            "appid": "appid",
            "appsecret": "secret",
        },
        env_file=env_file,
        persist_to_env=False,
        persist_tokens=False,
    )
    client = WechatApiClient(settings=settings)

    client._save_stable_token("token-value", 60)

    assert not env_file.exists()
    assert client.settings.stable_access_token == "token-value"


def test_persist_settings_and_clear(tmp_path) -> None:
    env_file = tmp_path / ".env"
    settings = build_settings(
        {
            "appid": "appid",
            "appsecret": "secret",
            "author": "tester",
            "marktrans_style_id": 3,
        },
        env_file=env_file,
        persist_to_env=True,
        persist_tokens=True,
    )

    persist_settings(settings, env_file)

    assert has_persisted_settings(env_file)
    assert "WECHAT_MARKTRANS_STYLE_ID=3" in env_file.read_text(encoding="utf-8")

    clear_persisted_settings(env_file)

    assert not env_file.exists()
