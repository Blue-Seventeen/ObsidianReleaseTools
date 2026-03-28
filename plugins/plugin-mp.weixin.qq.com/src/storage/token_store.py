from __future__ import annotations

from common.config import WechatPluginSettings, upsert_env_values


class TokenStore:
    def save_stable_token(self, settings: WechatPluginSettings, token: str, expires_at: int) -> None:
        """把 stable token 写入本地配置文件。"""
        if not settings.persist_tokens:
            return
        upsert_env_values(
            settings.env_file,
            {
                "WECHAT_STABLE_ACCESS_TOKEN": token,
                "WECHAT_STABLE_ACCESS_TOKEN_EXPIRES_AT": str(expires_at),
            },
        )
