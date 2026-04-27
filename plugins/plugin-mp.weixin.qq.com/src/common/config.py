from __future__ import annotations

import json
import os
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from common.constants import DEFAULT_CONFIG_FILE, DEFAULT_ENV_FILE, ENV_TEMPLATE_FILE, WECHAT_API_BASE, WECHAT_LOGIN_URL


@dataclass(frozen=True)
class WechatPluginSettings:
    browser_path: str = ""
    browser_profile_path: str = ""
    headless: bool = False
    login_url: str = WECHAT_LOGIN_URL
    api_base: str = WECHAT_API_BASE
    appid: str = ""
    appsecret: str = ""
    env_file: Path = DEFAULT_ENV_FILE
    use_stable_token: bool = True
    stable_force_refresh: bool = False
    stable_access_token: str = ""
    stable_access_token_expires_at: int = 0
    stable_token_safe_gap: int = 120
    author: str = "Hack3rX"
    default_thumb_image: str = ""
    default_article_digest: str = ""
    default_marktrans_style_id: int = 0
    attachment_directory_path: str = ""
    default_publish_strategy: str = "openapi_then_browser"
    persist_to_env: bool = True
    persist_tokens: bool = True


RUNTIME_OVERRIDE_MAP: dict[str, str] = {
    "appid": "appid",
    "appsecret": "appsecret",
    "browser_path": "browser_path",
    "browser_profile_path": "browser_profile_path",
    "headless": "headless",
    "login_url": "login_url",
    "api_base": "api_base",
    "use_stable_token": "use_stable_token",
    "stable_force_refresh": "stable_force_refresh",
    "stable_access_token": "stable_access_token",
    "stable_access_token_expires_at": "stable_access_token_expires_at",
    "stable_token_safe_gap": "stable_token_safe_gap",
    "author": "author",
    "thumb_image": "default_thumb_image",
    "default_thumb_image": "default_thumb_image",
    "digest": "default_article_digest",
    "default_article_digest": "default_article_digest",
    "marktrans_style_id": "default_marktrans_style_id",
    "default_marktrans_style_id": "default_marktrans_style_id",
    "attachment_directory_path": "attachment_directory_path",
    "publish_strategy": "default_publish_strategy",
    "default_publish_strategy": "default_publish_strategy",
}


def _parse_bool(value: Any, default: bool = False) -> bool:
    """把输入值解析成布尔值。"""
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: Any, default: int = 0) -> int:
    """把输入值解析成整数。"""
    try:
        return int(str(value).strip())
    except Exception:
        return default


def read_json_file(file_path: Path) -> dict[str, Any]:
    """读取 JSON 文件，不存在时返回空字典。"""
    if not file_path.exists():
        return {}
    return json.loads(file_path.read_text(encoding="utf-8"))


def read_env_file(file_path: Path) -> dict[str, str]:
    """读取 `.env` 文件并解析为键值对。"""
    if not file_path.exists():
        return {}

    values: dict[str, str] = {}
    for raw_line in file_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def upsert_env_values(file_path: Path, values: dict[str, str]) -> None:
    """把一组键值写入 `.env` 文件，不存在则新增，存在则更新。"""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    lines = file_path.read_text(encoding="utf-8").splitlines() if file_path.exists() else []

    for key, value in values.items():
        prefix = f"{key}="
        replaced = False
        for index, line in enumerate(lines):
            if line.startswith(prefix):
                lines[index] = f"{prefix}{value}"
                replaced = True
                break
        if not replaced:
            lines.append(f"{prefix}{value}")

    file_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def load_settings(
    env_file: Path | None = None,
    config_file: Path = DEFAULT_CONFIG_FILE,
    *,
    persist_to_env: bool = True,
    persist_tokens: bool | None = None,
) -> WechatPluginSettings:
    """从默认配置、`.env` 和系统环境变量加载插件设置。"""
    config = read_json_file(config_file)
    env_path = env_file or DEFAULT_ENV_FILE

    env_values = read_env_file(ENV_TEMPLATE_FILE)
    env_values.update(read_env_file(env_path))

    merged_env = dict(env_values)
    merged_env.update({key: value for key, value in os.environ.items() if key.startswith("WECHAT_")})

    browser_config = config.get("browser", {})
    auth_config = config.get("auth", {})
    publish_config = config.get("publish", {})
    resolved_persist_tokens = persist_to_env if persist_tokens is None else persist_tokens

    return WechatPluginSettings(
        browser_path=str(merged_env.get("WECHAT_BROWSER_PATH", browser_config.get("path", ""))).strip(),
        browser_profile_path=str(
            merged_env.get("WECHAT_BROWSER_PROFILE_PATH", browser_config.get("profile_path", ""))
        ).strip(),
        headless=_parse_bool(merged_env.get("WECHAT_HEADLESS", browser_config.get("headless", False))),
        login_url=str(config.get("login_url", WECHAT_LOGIN_URL)).strip(),
        api_base=str(config.get("api_base", WECHAT_API_BASE)).strip(),
        appid=str(merged_env.get("WECHAT_APPID", "")).strip(),
        appsecret=str(merged_env.get("WECHAT_APPSECRET", "")).strip(),
        env_file=env_path,
        use_stable_token=_parse_bool(merged_env.get("WECHAT_USE_STABLE_TOKEN", auth_config.get("use_stable_token", True)), True),
        stable_force_refresh=_parse_bool(merged_env.get("WECHAT_STABLE_FORCE_REFRESH", auth_config.get("stable_force_refresh", False)), False),
        stable_access_token=str(merged_env.get("WECHAT_STABLE_ACCESS_TOKEN", "")).strip(),
        stable_access_token_expires_at=_parse_int(merged_env.get("WECHAT_STABLE_ACCESS_TOKEN_EXPIRES_AT", 0), 0),
        stable_token_safe_gap=_parse_int(
            merged_env.get("WECHAT_STABLE_TOKEN_SAFE_GAP", auth_config.get("stable_token_safe_gap", 120)),
            120,
        ),
        author=str(merged_env.get("WECHAT_AUTHOR", publish_config.get("author", "Hack3rX"))).strip(),
        default_thumb_image=str(merged_env.get("WECHAT_THUMB_IMAGE", publish_config.get("default_thumb_image", ""))).strip(),
        default_article_digest=str(merged_env.get("WECHAT_ARTICLE_DIGEST", publish_config.get("default_article_digest", ""))).strip(),
        default_marktrans_style_id=_parse_int(
            merged_env.get("WECHAT_MARKTRANS_STYLE_ID", publish_config.get("default_marktrans_style_id", 0)),
            0,
        ),
        attachment_directory_path=str(
            merged_env.get("WECHAT_ATTACHMENT_DIRECTORY", publish_config.get("attachment_directory_path", ""))
        ).strip(),
        default_publish_strategy=str(
            merged_env.get("WECHAT_PUBLISH_STRATEGY", publish_config.get("default_publish_strategy", "openapi_then_browser"))
        ).strip()
        or "openapi_then_browser",
        persist_to_env=persist_to_env,
        persist_tokens=resolved_persist_tokens,
    )


def build_settings(
    overrides: dict[str, Any] | None = None,
    *,
    base_settings: WechatPluginSettings | None = None,
    env_file: Path | None = None,
    persist_to_env: bool | None = None,
    persist_tokens: bool | None = None,
) -> WechatPluginSettings:
    """在基础设置上叠加一组运行时覆盖参数。"""
    settings = base_settings or load_settings(
        env_file=env_file,
        persist_to_env=True if persist_to_env is None else persist_to_env,
        persist_tokens=persist_tokens,
    )
    overrides = overrides or {}

    replacements: dict[str, Any] = {}
    for source_key, target_key in RUNTIME_OVERRIDE_MAP.items():
        if source_key not in overrides:
            continue
        value = overrides.get(source_key)
        if target_key in {
            "headless",
            "use_stable_token",
            "stable_force_refresh",
        }:
            replacements[target_key] = _parse_bool(value, getattr(settings, target_key))
        elif target_key in {
            "stable_access_token_expires_at",
            "stable_token_safe_gap",
            "default_marktrans_style_id",
        }:
            replacements[target_key] = _parse_int(value, getattr(settings, target_key))
        else:
            replacements[target_key] = str(value).strip()

    if env_file is not None:
        replacements["env_file"] = env_file
    if persist_to_env is not None:
        replacements["persist_to_env"] = persist_to_env
    if persist_tokens is not None:
        replacements["persist_tokens"] = persist_tokens

    return replace(settings, **replacements)


def settings_to_env_values(settings: WechatPluginSettings) -> dict[str, str]:
    """把设置对象转换成可写入 `.env` 的键值结构。"""
    return {
        "WECHAT_APPID": settings.appid,
        "WECHAT_APPSECRET": settings.appsecret,
        "WECHAT_USE_STABLE_TOKEN": "1" if settings.use_stable_token else "0",
        "WECHAT_STABLE_FORCE_REFRESH": "1" if settings.stable_force_refresh else "0",
        "WECHAT_STABLE_ACCESS_TOKEN": settings.stable_access_token,
        "WECHAT_STABLE_ACCESS_TOKEN_EXPIRES_AT": str(settings.stable_access_token_expires_at),
        "WECHAT_STABLE_TOKEN_SAFE_GAP": str(settings.stable_token_safe_gap),
        "WECHAT_AUTHOR": settings.author,
        "WECHAT_THUMB_IMAGE": settings.default_thumb_image,
        "WECHAT_ARTICLE_DIGEST": settings.default_article_digest,
        "WECHAT_MARKTRANS_STYLE_ID": str(settings.default_marktrans_style_id),
        "WECHAT_ATTACHMENT_DIRECTORY": settings.attachment_directory_path,
        "WECHAT_BROWSER_PATH": settings.browser_path,
        "WECHAT_BROWSER_PROFILE_PATH": settings.browser_profile_path,
        "WECHAT_HEADLESS": "1" if settings.headless else "0",
        "WECHAT_PUBLISH_STRATEGY": settings.default_publish_strategy,
    }


def persist_settings(settings: WechatPluginSettings, env_file: Path | None = None) -> Path:
    """把设置对象持久化保存到 `.env` 文件。"""
    target_file = env_file or settings.env_file
    upsert_env_values(target_file, settings_to_env_values(settings))
    return target_file


def has_persisted_settings(env_file: Path = DEFAULT_ENV_FILE) -> bool:
    """判断 `.env` 中是否存在任何非空配置值。"""
    values = read_env_file(env_file)
    return any(value for value in values.values())


def clear_persisted_settings(env_file: Path = DEFAULT_ENV_FILE) -> None:
    """删除本地持久化的 `.env` 文件。"""
    if env_file.exists():
        env_file.unlink()
