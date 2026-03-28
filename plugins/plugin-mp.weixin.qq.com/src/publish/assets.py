from __future__ import annotations

import copy
import hashlib
import mimetypes
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import unquote, urlparse

from api.wechat_client import WechatApiClient
from common.constants import TMP_DIR
from marktrans.integration import normalize_marktrans_ast


WECHAT_SUPPORTED_IMAGE_SUFFIXES = {
    ".bmp",
    ".gif",
    ".jpeg",
    ".jpg",
    ".png",
}


def _load_requests():
    """按需导入 `requests`，用于下载远程图片。"""
    try:
        import requests
    except ImportError as exc:
        raise RuntimeError("Current environment does not have requests installed, so remote images cannot be downloaded.") from exc
    return requests


class WechatArticleAssetProcessor:
    """把 AST 中的图片类节点改写成微信图床 URL。"""

    def __init__(
        self,
        *,
        api_client: WechatApiClient,
        access_token: str,
        attachment_directory_path: str = "",
        article_path: str = "",
    ) -> None:
        """初始化素材处理器。"""
        self.api_client = api_client
        self.access_token = access_token.strip()
        self.attachment_directory_path = attachment_directory_path.strip()
        self.article_path = article_path.strip()
        self._uploaded_cache: dict[str, str] = {}

    def rewrite_ast(self, article_ast: Any | None) -> list[dict[str, Any]] | None:
        """深拷贝并改写整棵 AST 中的资源节点。"""
        normalized_ast = normalize_marktrans_ast(article_ast)
        if normalized_ast is None:
            return None

        rewritten_ast = copy.deepcopy(normalized_ast)
        for token in self._iter_tokens(rewritten_ast):
            self._rewrite_token(token)
        return rewritten_ast

    def _rewrite_token(self, token: dict[str, Any]) -> None:
        """根据 token 类型分派具体的资源改写逻辑。"""
        token_type = str(token.get("type") or "").strip()
        if token_type == "image":
            self._rewrite_image_token(token)
        elif token_type == "embed":
            self._rewrite_embed_token(token)

    def _rewrite_image_token(self, token: dict[str, Any]) -> None:
        """改写普通图片节点的 `src`。"""
        source = str(token.get("src") or "").strip()
        if not source:
            return

        upload_target = self._prepare_upload_target(source)
        if upload_target is None:
            return

        token["src"] = self._upload_target(upload_target)

    def _rewrite_embed_token(self, token: dict[str, Any]) -> None:
        """改写嵌入图片节点的目标路径与最终 `src`。"""
        # 1. 从 embed token 中拿到 target 字段（本地图片存放地址）
        target = str(token.get("target") or "").strip()
        if not target:
            return
        
        # 2. 对 taraget 进行校验，看是否是本地文件，且是否是支持的图片格式
        upload_target = self._prepare_upload_target(target)
        if upload_target is None:
            return

        resolved_target = str(upload_target.resolve())
        token["target"] = resolved_target
        token["src"] = self._upload_target(resolved_target)
        

    def _prepare_upload_target(self, source: str) -> Path | None:
        """把本地路径或远程 URL 解析成可上传的本地文件路径。"""
        normalized_source = str(source or "").strip()
        if not normalized_source:
            return None

        if self._is_remote_url(normalized_source):
            return self._download_remote_image(normalized_source)

        resolved_local_path = self._resolve_local_path(normalized_source)
        if resolved_local_path is None:
            return None

        if resolved_local_path.suffix.lower() not in WECHAT_SUPPORTED_IMAGE_SUFFIXES:
            return None

        return resolved_local_path

    def _download_remote_image(self, source: str) -> Path | None:
        """下载远程图片到临时目录，供后续上传。"""
        requests = _load_requests()
        response = requests.get(source, timeout=60)
        response.raise_for_status()

        header_content_type = str(response.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
        suffix = self._resolve_remote_suffix(source, header_content_type)
        if suffix not in WECHAT_SUPPORTED_IMAGE_SUFFIXES:
            return None

        TMP_DIR.mkdir(parents=True, exist_ok=True)
        file_name = f"wechat-asset-{hashlib.sha1(source.encode('utf-8')).hexdigest()}{suffix}"
        target_path = TMP_DIR / file_name
        target_path.write_bytes(response.content)
        return target_path

    def _resolve_remote_suffix(self, source: str, header_content_type: str) -> str:
        """推断远程图片应该使用的文件后缀。"""
        parsed = urlparse(source)
        path_name = Path(unquote(parsed.path)).name
        if Path(path_name).suffix.lower() in WECHAT_SUPPORTED_IMAGE_SUFFIXES:
            return Path(path_name).suffix.lower()

        if header_content_type.startswith("image/"):
            guessed_extension = mimetypes.guess_extension(header_content_type) or ""
            if guessed_extension.lower() == ".jpe":
                return ".jpeg"
            return guessed_extension.lower()

        return ""

    def _resolve_local_path(self, source: str) -> Path | None:
        """按附件目录、文章目录等规则解析本地文件路径。"""
        normalized_source = str(source or "").strip()
        if not normalized_source:
            return None

        source_path = Path(normalized_source)
        candidates: list[Path] = []

        if source_path.is_absolute():
            candidates.append(source_path)
        else:
            if self.attachment_directory_path:
                attachment_dir = Path(self.attachment_directory_path)
                candidates.append(attachment_dir / normalized_source)
                candidates.append(attachment_dir / source_path.name)
            if self.article_path:
                candidates.append(Path(self.article_path).resolve().parent / normalized_source)
            candidates.append(source_path)

        for candidate in candidates:
            if candidate.exists() and candidate.is_file():
                return candidate
        return None

    def _upload_target(self, target_path: str | Path) -> str:
        """上传目标文件并缓存返回的微信图床地址。"""
        normalized_target = str(target_path).strip()
        if normalized_target in self._uploaded_cache:
            return self._uploaded_cache[normalized_target]

        uploaded_url = self.api_client.upload_article_image(self.access_token, normalized_target)
        self._uploaded_cache[normalized_target] = uploaded_url
        return uploaded_url

    def _iter_tokens(self, value: Any) -> Iterator[dict[str, Any]]:
        """递归遍历 AST 中的所有 token 节点。"""
        if isinstance(value, list):
            for item in value:
                yield from self._iter_tokens(item)
            return

        if not isinstance(value, dict):
            return

        if "type" in value:
            yield value

        for nested_value in value.values():
            if isinstance(nested_value, (list, dict)):
                yield from self._iter_tokens(nested_value)

    def _is_remote_url(self, value: str) -> bool:
        """判断给定字符串是否为远程 URL。"""
        parsed = urlparse(value)
        return parsed.scheme.lower() in {"http", "https"} and bool(parsed.netloc)
