from __future__ import annotations

import json
import mimetypes
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

from common.config import WechatPluginSettings, load_settings
from storage.token_store import TokenStore


class WechatApiClient:
    """微信公众号 OpenAPI 轻量客户端。"""

    def __init__(self, settings: WechatPluginSettings | None = None) -> None:
        """使用当前插件设置初始化 API 客户端。"""
        self.settings = settings or load_settings()
        self.token_store = TokenStore()

    def _requests(self):
        """延迟导入 `requests`，避免在未安装时直接失败。"""
        try:
            import requests
        except ImportError as exc:
            raise RuntimeError("当前环境未安装 requests，无法调用微信公众号 API。") from exc
        return requests

    def ensure_credentials(self) -> None:
        """确保当前设置中存在可调用 OpenAPI 的凭据。"""
        if not self.settings.appid or not self.settings.appsecret:
            raise ValueError(
                "请先在 plugins/plugin-mp.weixin.qq.com/config/.env 中配置 WECHAT_APPID 和 WECHAT_APPSECRET"
            )

    def _save_stable_token(self, token: str, expires_in: int) -> None:
        """保存 stable token 到内存与可选的本地配置。"""
        expires_at = int(time.time()) + max(1, int(expires_in))
        self.token_store.save_stable_token(self.settings, token, expires_at)
        self.settings = replace(
            self.settings,
            stable_access_token=token,
            stable_access_token_expires_at=expires_at,
        )

    def _cached_token_valid(self) -> bool:
        """判断当前缓存的 stable token 是否仍然有效。"""
        expires_at = self.settings.stable_access_token_expires_at
        if expires_at <= 0:
            return False
        return int(time.time()) < max(0, expires_at - self.settings.stable_token_safe_gap)

    def _post_json(self, url: str, *, params: dict[str, Any], payload: dict[str, Any], timeout: int = 30) -> dict[str, Any]:
        """发送 JSON POST 请求并返回 JSON 结果。"""
        requests = self._requests()
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = {"Content-Type": "application/json; charset=utf-8"}
        response = requests.post(url, params=params, data=body, headers=headers, timeout=timeout)
        return response.json()

    def _guess_content_type(self, file_name: str, fallback: str = "application/octet-stream") -> str:
        """根据文件名推断 MIME 类型。"""
        guessed_type = mimetypes.guess_type(file_name)[0] or ""
        return guessed_type or fallback

    def _post_media(
        self,
        url: str,
        *,
        params: dict[str, Any],
        file_name: str,
        file_source: Any,
        content_type: str,
        timeout: int = 60,
    ) -> dict[str, Any]:
        """以 multipart/form-data 方式上传媒体文件。"""
        requests = self._requests()
        files = {"media": (file_name, file_source, content_type)}
        return requests.post(url, params=params, files=files, timeout=timeout).json()

    def get_stable_access_token(self, force_refresh: bool = False) -> str:
        """获取并缓存 stable access_token。"""
        self.ensure_credentials()
        url = f"{self.settings.api_base}/stable_token"
        payload = {
            "grant_type": "client_credential",
            "appid": self.settings.appid,
            "secret": self.settings.appsecret,
            "force_refresh": force_refresh,
        }
        data = self._post_json(url, params={}, payload=payload, timeout=20)
        if "access_token" not in data:
            raise RuntimeError(f"获取 stable access_token 失败: {json.dumps(data, ensure_ascii=False)}")
        self._save_stable_token(data["access_token"], int(data.get("expires_in", 7200)))
        return data["access_token"]

    def get_access_token(self) -> str:
        """获取可用 access_token，优先复用 stable token。"""
        self.ensure_credentials()
        if self.settings.use_stable_token:
            if (
                self.settings.stable_access_token
                and not self.settings.stable_force_refresh
                and self._cached_token_valid()
            ):
                return self.settings.stable_access_token
            return self.get_stable_access_token(force_refresh=self.settings.stable_force_refresh)

        requests = self._requests()
        url = f"{self.settings.api_base}/token"
        params = {
            "grant_type": "client_credential",
            "appid": self.settings.appid,
            "secret": self.settings.appsecret,
        }
        data = requests.get(url, params=params, timeout=20).json()
        if "access_token" not in data:
            raise RuntimeError(f"获取 access_token 失败: {json.dumps(data, ensure_ascii=False)}")
        return data["access_token"]

    def upload_thumb(self, access_token: str, image_path: str) -> str:
        """上传封面图并返回微信素材 media_id。"""
        return self._upload_material(access_token, image_path, upload_type="image")

    def _upload_material(self, access_token: str, image_path: str, upload_type: str) -> str:
        """上传永久素材。"""
        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"封面图片不存在: {image_path}")

        url = f"{self.settings.api_base}/material/add_material"
        params = {"access_token": access_token, "type": upload_type}
        with path.open("rb") as file_stream:
            data = self._post_media(
                url,
                params=params,
                file_name=path.name,
                file_source=file_stream,
                content_type=self._guess_content_type(path.name, fallback="image/jpeg"),
                timeout=60,
            )
        if "media_id" not in data:
            raise RuntimeError(f"上传封面失败: {json.dumps(data, ensure_ascii=False)}")
        return data["media_id"]

    def upload_article_image(self, access_token: str, image_path: str) -> str:
        """上传正文图片并返回微信图床 URL。"""
        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"正文图片不存在: {image_path}")

        url = f"{self.settings.api_base}/media/uploadimg"
        params = {"access_token": access_token}
        with path.open("rb") as file_stream:
            data = self._post_media(
                url,
                params=params,
                file_name=path.name,
                file_source=file_stream,
                content_type=self._guess_content_type(path.name, fallback="image/jpeg"),
                timeout=60,
            )
        if "url" not in data:
            raise RuntimeError(f"上传正文图片失败: {json.dumps(data, ensure_ascii=False)}")
        return data["url"]

    def upload_article_image_bytes(
        self,
        access_token: str,
        file_name: str,
        content: bytes,
        *,
        content_type: str = "image/jpeg",
    ) -> str:
        """直接上传图片字节并返回微信图床 URL。"""
        if not content:
            raise ValueError("图片字节内容不能为空")

        url = f"{self.settings.api_base}/media/uploadimg"
        params = {"access_token": access_token}
        data = self._post_media(
            url,
            params=params,
            file_name=file_name,
            file_source=content,
            content_type=content_type,
            timeout=60,
        )
        if "url" not in data:
            raise RuntimeError(f"上传正文图片失败: {json.dumps(data, ensure_ascii=False)}")
        return data["url"]

    def add_draft(
        self,
        *,
        access_token: str,
        thumb_media_id: str,
        title: str,
        author: str,
        content: str,
        digest: str = "",
    ) -> str:
        """调用微信公众号草稿接口创建单篇图文草稿。"""
        url = f"{self.settings.api_base}/draft/add"
        params = {"access_token": access_token}
        payload = {
            "articles": [
                {
                    "title": title,
                    "author": author,
                    "digest": digest,
                    "content": content,
                    "content_source_url": "",
                    "thumb_media_id": thumb_media_id,
                    "need_open_comment": 0,
                    "only_fans_can_comment": 0,
                }
            ]
        }
        data = self._post_json(url, params=params, payload=payload, timeout=30)
        if "media_id" not in data:
            raise RuntimeError(f"创建草稿失败: {json.dumps(data, ensure_ascii=False)}")
        return data["media_id"]

    def submit_freepublish(self, *, access_token: str, media_id: str) -> dict[str, Any]:
        """Submit a draft media id to WeChat free publish and return the publish task payload."""
        if not media_id:
            raise ValueError("media_id is required to submit freepublish.")

        url = f"{self.settings.api_base}/freepublish/submit"
        params = {"access_token": access_token}
        data = self._post_json(url, params=params, payload={"media_id": media_id}, timeout=30)
        if "publish_id" not in data and "msg_data_id" not in data:
            raise RuntimeError(f"Submit freepublish failed: {json.dumps(data, ensure_ascii=False)}")
        return data

    def query_api_quota(self, cgi_paths: list[str]) -> dict[str, Any]:
        """批量查询指定 CGI 路径的 OpenAPI 配额。"""
        access_token = self.get_access_token()
        quota_result: dict[str, Any] = {"quota": {}}
        for cgi_path in cgi_paths:
            url = f"{self.settings.api_base}/openapi/quota/get"
            params = {"access_token": access_token}
            payload = {"cgi_path": cgi_path}
            quota_result["quota"][cgi_path] = self._post_json(url, params=params, payload=payload, timeout=30)
        return quota_result
