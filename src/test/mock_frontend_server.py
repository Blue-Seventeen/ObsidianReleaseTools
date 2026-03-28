from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from flask import Flask

from src.main.articles.models import ArticlePathRecord, ArticleRecord
from src.main.parser.metadata import MetadataBlock, PublishedPlatformRecord
from src.main.web.routes.health import register_health_routes
from src.main.web.routes.register import register_platform_routes

WEB_ROOT = Path(__file__).resolve().parents[1] / "main" / "web"


def _now(offset_minutes: int = 0) -> str:
    return (datetime.now(timezone.utc) + timedelta(minutes=offset_minutes)).isoformat()


class MockPluginRuntime:
    def __init__(self, plugin_id: str) -> None:
        self.plugin_id = plugin_id

    def validate_account_context(self, payload: dict[str, Any]) -> dict[str, Any]:
        return {"valid": True, "plugin_id": self.plugin_id}

    def activate_account(self, payload: dict[str, Any]) -> dict[str, Any]:
        return {"ok": True, "plugin_id": self.plugin_id, "account_id": payload.get("account_id")}

    def get_session_state(self) -> dict[str, Any]:
        return {"logged_in": True, "plugin_id": self.plugin_id, "refreshed_at": _now()}


class MockPluginManagerService:
    def __init__(self) -> None:
        self._plugins: dict[str, dict[str, Any]] = {
            "plugin-mp.weixin.qq.com": {
                "plugin_id": "plugin-mp.weixin.qq.com",
                "name": "微信公众号插件",
                "platform": "mp.weixin.qq.com",
                "version": "2.1.0",
                "entry": "src/plugin.py",
                "status": "loaded",
                "source_type": "directory",
                "source_path": "plugins/plugin-mp.weixin.qq.com",
                "capabilities": {
                    "publish": {"draft": True, "direct": True},
                    "message_queue": {"poll": True, "ack": True},
                    "account": {"login": True},
                },
                "config_schema": {"type": "object", "properties": {"app_id": {"type": "string"}}},
                "account_schema": {"type": "object", "properties": {"cookie": {"type": "string"}}},
                "publish_schema": {"type": "object", "properties": {"title": {"type": "string"}}},
            },
            "plugin-zhihu": {
                "plugin_id": "plugin-zhihu",
                "name": "知乎专栏插件",
                "platform": "zhihu.com",
                "version": "1.7.3",
                "entry": "plugin.py",
                "status": "loaded",
                "source_type": "directory",
                "source_path": "plugins/plugin-zhihu",
                "capabilities": {
                    "publish": {"draft": True, "direct": False},
                    "message_queue": {"poll": True, "ack": True},
                },
                "config_schema": {"type": "object", "properties": {"column_id": {"type": "string"}}},
                "account_schema": {"type": "object", "properties": {"token": {"type": "string"}}},
                "publish_schema": {"type": "object", "properties": {"topics": {"type": "array"}}},
            },
            "plugin-csdn": {
                "plugin_id": "plugin-csdn",
                "name": "CSDN 发布插件",
                "platform": "csdn.net",
                "version": "1.3.1",
                "entry": "plugin.py",
                "status": "loaded",
                "source_type": "zip",
                "source_path": "plugins/plugin-csdn.zip",
                "capabilities": {
                    "publish": {"draft": True, "direct": True},
                    "message_queue": {"poll": True, "ack": True},
                },
                "config_schema": {"type": "object", "properties": {"category": {"type": "string"}}},
                "account_schema": {"type": "object", "properties": {"cookie": {"type": "string"}}},
                "publish_schema": {"type": "object", "properties": {"tags": {"type": "array"}}},
            },
            "plugin-juejin": {
                "plugin_id": "plugin-juejin",
                "name": "稀土掘金插件",
                "platform": "juejin.cn",
                "version": "0.9.8",
                "entry": "plugin.py",
                "status": "disabled",
                "source_type": "directory",
                "source_path": "plugins/plugin-juejin",
                "capabilities": {
                    "publish": {"draft": True, "direct": False},
                    "message_queue": {"poll": True, "ack": True},
                },
                "config_schema": {"type": "object", "properties": {"visibility": {"type": "string"}}},
                "account_schema": {"type": "object", "properties": {"cookie": {"type": "string"}}},
                "publish_schema": {"type": "object", "properties": {"cover_url": {"type": "string"}}},
            },
        }
        self._failures = [
            {
                "source_type": "directory",
                "source_path": "plugins/plugin-xiaohongshu",
                "error_code": "manifest_invalid",
                "message": "manifest.json 缺少 version 字段",
            }
        ]

    def _summary(self, plugin_id: str) -> dict[str, Any]:
        plugin = deepcopy(self._plugins[plugin_id])
        return plugin

    def snapshot(self) -> dict[str, Any]:
        plugins = [self._summary(plugin_id) for plugin_id in sorted(self._plugins)]
        capability_index: dict[str, list[str]] = {}
        for plugin in plugins:
            for capability_name in plugin.get("capabilities", {}).keys():
                capability_index.setdefault(capability_name, []).append(plugin["plugin_id"])
        return {"plugins": plugins, "failures": deepcopy(self._failures), "capability_index": capability_index}

    def refresh(self) -> dict[str, Any]:
        return self.snapshot()

    def list_plugins(self) -> list[dict[str, Any]]:
        return self.snapshot()["plugins"]

    def get_plugin_details(self, plugin_id: str) -> dict[str, Any]:
        return self._summary(plugin_id)

    def get_config_schema(self, plugin_id: str) -> dict[str, Any]:
        return deepcopy(self._plugins[plugin_id]["config_schema"])

    def disable_plugin(self, plugin_id: str) -> dict[str, Any]:
        self._plugins[plugin_id]["status"] = "disabled"
        return self._summary(plugin_id)

    def enable_plugin(self, plugin_id: str) -> dict[str, Any]:
        self._plugins[plugin_id]["status"] = "loaded"
        return self._summary(plugin_id)

    def get_plugin(self, plugin_id: str, *, include_disabled: bool = False):
        plugin = self._plugins[plugin_id]
        if not include_disabled and plugin["status"] == "disabled":
            raise ValueError(f"plugin {plugin_id} is disabled")
        return MockPluginRuntime(plugin_id)


class MockConfigService:
    def __init__(self) -> None:
        self._global = {
            "marker_name": "Hack3rxReleaseTools",
            "vault_path": "G:/MockVault/Blog",
            "attachment_path": "G:/MockVault/Blog/assets",
            "runtime_path": "G:/MockRuntime/runtime",
            "plugin_scan_path": "G:/MockRuntime/plugins",
            "default_browser_path": "C:/Program Files/Google/Chrome/Application/chrome.exe",
        }
        self._plugin_config = {
            "plugin-mp.weixin.qq.com": {"app_id": "wx-demo-app", "draft_mode": True},
            "plugin-zhihu": {"column_id": "tech-writing"},
            "plugin-csdn": {"category": "后端开发"},
            "plugin-juejin": {"visibility": "private"},
        }

    def get_global_config(self) -> dict[str, Any]:
        return deepcopy(self._global)

    def update_global_config(self, payload: dict[str, Any]) -> dict[str, Any]:
        self._global.update({key: value for key, value in payload.items() if value is not None})
        return self.get_global_config()

    def get_plugin_config(self, plugin_id: str) -> dict[str, Any]:
        return deepcopy(self._plugin_config.get(plugin_id, {}))

    def update_plugin_config(self, plugin_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        self._plugin_config[plugin_id] = deepcopy(payload)
        return self.get_plugin_config(plugin_id)


class MockAccountService:
    def __init__(self) -> None:
        self._accounts = [
            {
                "plugin_id": "plugin-mp.weixin.qq.com",
                "account_id": "wechat-main",
                "display_name": "公众号主账号",
                "is_default": True,
                "active": True,
                "config": {"author": "Blue17"},
                "credentials": {"cookie": "***"},
                "session_summary": {"status": "online", "quota": "normal", "last_check": _now(-10)},
                "created_at": _now(-720),
                "updated_at": _now(-10),
            },
            {
                "plugin_id": "plugin-mp.weixin.qq.com",
                "account_id": "wechat-backup",
                "display_name": "公众号备份号",
                "is_default": False,
                "active": False,
                "config": {"author": "Blue17 Backup"},
                "credentials": {"cookie": "***"},
                "session_summary": {"status": "pending_login", "quota": "normal", "last_check": _now(-120)},
                "created_at": _now(-680),
                "updated_at": _now(-120),
            },
            {
                "plugin_id": "plugin-zhihu",
                "account_id": "zhihu-main",
                "display_name": "知乎专栏主账号",
                "is_default": True,
                "active": True,
                "config": {"column": "工程随笔"},
                "credentials": {"token": "***"},
                "session_summary": {"status": "online", "quota": "normal", "last_check": _now(-30)},
                "created_at": _now(-600),
                "updated_at": _now(-30),
            },
            {
                "plugin_id": "plugin-csdn",
                "account_id": "csdn-main",
                "display_name": "CSDN 主号",
                "is_default": True,
                "active": False,
                "config": {"category": "云原生"},
                "credentials": {"cookie": "***"},
                "session_summary": {"status": "needs_reauth", "quota": "warning", "last_check": _now(-240)},
                "created_at": _now(-540),
                "updated_at": _now(-240),
            },
            {
                "plugin_id": "plugin-juejin",
                "account_id": "juejin-main",
                "display_name": "掘金账号",
                "is_default": True,
                "active": False,
                "config": {"visibility": "private"},
                "credentials": {"cookie": "***"},
                "session_summary": {"status": "disabled_plugin", "quota": "unknown", "last_check": _now(-360)},
                "created_at": _now(-500),
                "updated_at": _now(-360),
            },
        ]

    def _find(self, plugin_id: str, account_id: str) -> dict[str, Any]:
        for account in self._accounts:
            if account["plugin_id"] == plugin_id and account["account_id"] == account_id:
                return account
        raise KeyError(f"unknown account: {plugin_id}/{account_id}")

    def list_all_accounts(self) -> list[dict[str, Any]]:
        return deepcopy(self._accounts)

    def list_accounts_by_plugin(self, plugin_id: str) -> list[dict[str, Any]]:
        return [deepcopy(account) for account in self._accounts if account["plugin_id"] == plugin_id]

    def get_account(self, plugin_id: str, account_id: str) -> dict[str, Any]:
        account = deepcopy(self._find(plugin_id, account_id))
        account.pop("active", None)
        return account

    def upsert_account(self, plugin_id: str, account_id: str, **payload: Any) -> dict[str, Any]:
        try:
            account = self._find(plugin_id, account_id)
            account.update({key: value for key, value in payload.items() if value is not None})
            account["updated_at"] = _now()
        except KeyError:
            account = {
                "plugin_id": plugin_id,
                "account_id": account_id,
                "display_name": payload.get("display_name") or account_id,
                "is_default": bool(payload.get("is_default")),
                "active": False,
                "config": deepcopy(payload.get("config") or {}),
                "credentials": deepcopy(payload.get("credentials") or {}),
                "session_summary": deepcopy(payload.get("session_summary") or {"status": "created"}),
                "created_at": _now(),
                "updated_at": _now(),
            }
            self._accounts.append(account)
        return deepcopy(account)

    def delete_account(self, plugin_id: str, account_id: str) -> dict[str, Any]:
        self._accounts = [item for item in self._accounts if not (item["plugin_id"] == plugin_id and item["account_id"] == account_id)]
        return {"plugin_id": plugin_id, "account_id": account_id, "deleted": True}

    def activate_account(self, plugin_id: str, account_id: str, *, plugin=None, overrides=None) -> dict[str, Any]:
        for account in self._accounts:
            if account["plugin_id"] == plugin_id:
                account["active"] = account["account_id"] == account_id
                if account["active"]:
                    account["session_summary"]["status"] = "online"
                    account["updated_at"] = _now()
        return {"active": True, "plugin_id": plugin_id, "account_id": account_id, "activated_at": _now()}

    def set_default_account(self, plugin_id: str, account_id: str) -> dict[str, Any]:
        for account in self._accounts:
            if account["plugin_id"] == plugin_id:
                account["is_default"] = account["account_id"] == account_id
        return self.get_account(plugin_id, account_id)

    def update_session_summary(self, plugin_id: str, account_id: str, session_summary=None, *, plugin=None) -> dict[str, Any]:
        account = self._find(plugin_id, account_id)
        account["session_summary"] = deepcopy(session_summary or {"status": "online", "refreshed_at": _now()})
        account["updated_at"] = _now()
        return self.get_account(plugin_id, account_id)


class MockArticleService:
    def __init__(self) -> None:
        self._articles = {
            "art-obsidian-workflow": ArticleRecord(
                id=1,
                article_id="art-obsidian-workflow",
                current_path="技术文章/2024/Obsidian 工作流.md",
                title="Obsidian 工作流自动发布实践",
                content_md5="8dcb1-workflow",
                status="tracked",
                updated_at=_now(-180),
                tags=("obsidian", "automation", "workflow"),
                published_platforms=(
                    PublishedPlatformRecord(plugin_id="plugin-mp.weixin.qq.com", account_id="wechat-main", status="published"),
                    PublishedPlatformRecord(plugin_id="plugin-zhihu", account_id="zhihu-main", status="published"),
                ),
                has_metadata_block=True,
            ),
            "art-selenium": ArticleRecord(
                id=2,
                article_id="art-selenium",
                current_path="技术文章/2024/Selenium 自动化实战.md",
                title="Selenium 自动化实战",
                content_md5="2fc31-selenium",
                status="content_updated",
                updated_at=_now(-90),
                tags=("selenium", "python", "testing"),
                published_platforms=(PublishedPlatformRecord(plugin_id="plugin-csdn", account_id="csdn-main", status="draft"),),
                has_metadata_block=True,
                content_updated=True,
            ),
            "art-release-pipeline": ArticleRecord(
                id=3,
                article_id="art-release-pipeline",
                current_path="项目文档/发布链路设计.md",
                title="发布链路设计说明",
                content_md5="91adf-pipeline",
                status="tracked",
                updated_at=_now(-40),
                tags=("architecture", "pipeline"),
                published_platforms=(),
                has_metadata_block=True,
            ),
            "art-ui-redesign": ArticleRecord(
                id=4,
                article_id="art-ui-redesign",
                current_path="设计稿/UI 重构记录.md",
                title="UI 重构记录",
                content_md5="5ab31-ui",
                status="tracked",
                updated_at=_now(-25),
                tags=("frontend", "design-system", "dashboard"),
                published_platforms=(PublishedPlatformRecord(plugin_id="plugin-mp.weixin.qq.com", account_id="wechat-main", status="published"),),
                has_metadata_block=True,
            ),
        }
        self._paths = {
            article_id: [
                ArticlePathRecord(article_id=article_id, path=record.current_path, is_current=True),
            ]
            for article_id, record in self._articles.items()
        }
        self._metadata = {
            article_id: MetadataBlock(
                article_id=article_id,
                content_md5=record.content_md5,
                published_platforms=list(record.published_platforms),
            )
            for article_id, record in self._articles.items()
        }

    def list_articles(self):
        return tuple(self._articles.values())

    def scan_vault(self, vault_path: str) -> dict[str, Any]:
        return {"vault_path": vault_path, "scanned_count": len(self._articles), "tracked_count": len(self._articles), "untracked_count": 0}

    def scan_file(self, file_path: str, vault_root: str | None = None) -> dict[str, Any]:
        article = self.get_article_by_path(file_path)
        return {"file_path": file_path, "vault_root": vault_root, "article": article}

    def get_article_by_id(self, article_id: str):
        return self._articles.get(article_id)

    def get_article_by_path(self, path: str):
        normalized = str(path).replace("\\", "/")
        for article in self._articles.values():
            if article.current_path.replace("\\", "/") == normalized:
                return article
        return None

    def list_article_paths(self, article_id: str):
        return tuple(self._paths.get(article_id, []))

    def get_metadata_block(self, file_path: str):
        article = self.get_article_by_path(file_path)
        if article is None:
            raise KeyError(file_path)
        return self._metadata.get(article.article_id or "")

    def detect_content_updated(self, file_path: str) -> bool:
        article = self.get_article_by_path(file_path)
        return bool(article and article.content_updated)

    def write_metadata_block_back_to_file(
        self,
        *,
        file_path: str,
        vault_root: str | None = None,
        article_id: str | None = None,
        published_platforms: tuple[PublishedPlatformRecord, ...] | None = None,
        marker_name: str | None = None,
    ):
        article = self.get_article_by_path(file_path)
        if article is None:
            raise KeyError(file_path)
        target_article_id = article_id or article.article_id or "mock-generated-article"
        metadata = MetadataBlock(
            article_id=target_article_id,
            content_md5=article.content_md5,
            published_platforms=list(published_platforms or article.published_platforms),
            marker_name=marker_name or article.marker_name,
        )
        self._metadata[target_article_id] = metadata
        if article.article_id != target_article_id:
            self._articles[target_article_id] = replace(article, article_id=target_article_id)
            self._articles.pop(article.article_id or "", None)
        return metadata


class MockPublishService:
    def __init__(self) -> None:
        self._tasks = [
            {
                "task_id": "publish-001",
                "plugin_id": "plugin-mp.weixin.qq.com",
                "account_id": "wechat-main",
                "article_id": "art-obsidian-workflow",
                "status": "running",
                "publish_mode": "one_click",
                "created_at": _now(-50),
                "updated_at": _now(-8),
                "challenge": None,
            },
            {
                "task_id": "publish-002",
                "plugin_id": "plugin-zhihu",
                "account_id": "zhihu-main",
                "article_id": "art-release-pipeline",
                "status": "waiting_challenge",
                "publish_mode": "draft",
                "created_at": _now(-48),
                "updated_at": _now(-5),
                "challenge": {"type": "captcha", "message": "需要人工确认验证码"},
            },
            {
                "task_id": "publish-003",
                "plugin_id": "plugin-csdn",
                "account_id": "csdn-main",
                "article_id": "art-selenium",
                "status": "pending",
                "publish_mode": "draft",
                "created_at": _now(-30),
                "updated_at": _now(-3),
                "challenge": None,
            },
            {
                "task_id": "publish-004",
                "plugin_id": "plugin-mp.weixin.qq.com",
                "account_id": "wechat-main",
                "article_id": "art-ui-redesign",
                "status": "success",
                "publish_mode": "publish",
                "created_at": _now(-120),
                "updated_at": _now(-90),
                "challenge": None,
            },
            {
                "task_id": "publish-005",
                "plugin_id": "plugin-juejin",
                "account_id": "juejin-main",
                "article_id": "art-selenium",
                "status": "failed",
                "publish_mode": "draft",
                "created_at": _now(-140),
                "updated_at": _now(-110),
                "challenge": None,
                "error_message": "插件被禁用，任务未能调度",
            },
        ]
        self._records = [
            {"record_id": "rec-001", "task_id": "publish-004", "status": "success", "platform_article_id": "wx-1001"},
            {"record_id": "rec-002", "task_id": "publish-005", "status": "failed", "error_message": "插件被禁用，任务未能调度"},
        ]
        self._messages = [
            {
                "message_id": "msg-001",
                "plugin_id": "plugin-zhihu",
                "account_id": "zhihu-main",
                "task_id": "publish-002",
                "status": "pending",
                "level": "error",
                "category": "challenge",
                "code": "captcha_required",
                "title": "知乎发布需要人工确认",
                "message": "草稿创建成功，但发布前需要处理验证码。",
                "created_at": _now(-5),
                "action": {"label": "前往任务", "callback_name": "open_publish"},
            },
            {
                "message_id": "msg-002",
                "plugin_id": "plugin-csdn",
                "account_id": "csdn-main",
                "task_id": "publish-003",
                "status": "pending",
                "level": "warning",
                "category": "quota",
                "code": "publish_quota_warning",
                "title": "CSDN 发布配额接近上限",
                "message": "建议延迟低优先级任务，避免集中触发风控。",
                "created_at": _now(-18),
                "action": {"label": "打开设置", "callback_name": "open_settings"},
            },
            {
                "message_id": "msg-003",
                "plugin_id": "plugin-mp.weixin.qq.com",
                "account_id": "wechat-main",
                "task_id": "publish-004",
                "status": "resolved",
                "level": "info",
                "category": "publish",
                "code": "published",
                "title": "微信公众号发布完成",
                "message": "文章已成功同步到微信公众号草稿箱并发布。",
                "created_at": _now(-90),
                "action": None,
            },
        ]

    def list_tasks(self) -> dict[str, Any]:
        return {"ok": True, "tasks": deepcopy(self._tasks)}

    def create_publish_task(self, payload: dict[str, Any]) -> dict[str, Any]:
        task_id = f"publish-{len(self._tasks) + 1:03d}"
        task = {
            "task_id": task_id,
            "plugin_id": payload.get("plugin_id"),
            "account_id": payload.get("account_id"),
            "article_id": payload.get("article_id"),
            "status": "pending",
            "publish_mode": payload.get("publish_mode") or "one_click",
            "created_at": _now(),
            "updated_at": _now(),
            "challenge": None,
        }
        self._tasks.insert(0, task)
        record = {"record_id": f"rec-{len(self._records) + 1:03d}", "task_id": task_id, "status": "pending"}
        self._records.append(record)
        return {"ok": True, "task": deepcopy(task), "record": deepcopy(record)}

    def get_task(self, task_id: str, *, refresh: bool = False) -> dict[str, Any]:
        for task in self._tasks:
            if task["task_id"] == task_id:
                latest_record = next((record for record in reversed(self._records) if record["task_id"] == task_id), None)
                return {"ok": True, "task": deepcopy(task), "latest_record": deepcopy(latest_record or {})}
        raise KeyError(task_id)

    def continue_challenge(self, task_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        for task in self._tasks:
            if task["task_id"] == task_id:
                task["status"] = "success"
                task["challenge"] = None
                task["updated_at"] = _now()
                return {"ok": True, "task": deepcopy(task)}
        raise KeyError(task_id)

    def list_records(self, task_id: str | None = None) -> dict[str, Any]:
        records = deepcopy(self._records)
        if task_id:
            records = [record for record in records if record["task_id"] == task_id]
        return {"ok": True, "records": records}

    def list_plugin_messages(self, **filters: Any) -> dict[str, Any]:
        messages = deepcopy(self._messages)
        for key in ("plugin_id", "account_id", "task_id", "status"):
            value = filters.get(key)
            if value:
                messages = [message for message in messages if message.get(key) == value]
        return {"ok": True, "messages": messages}

    def poll_plugin_messages(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        plugin_id = str((payload or {}).get("plugin_id") or "").strip()
        messages = [message for message in self._messages if not plugin_id or message["plugin_id"] == plugin_id]
        return {"ok": True, "messages": deepcopy(messages)}

    def ack_plugin_messages(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        message_ids = list((payload or {}).get("message_ids") or [])
        status = str((payload or {}).get("status") or "acknowledged")
        for message in self._messages:
            if message["message_id"] in message_ids:
                message["status"] = status
        return {"ok": True, "acknowledged_message_ids": message_ids}

    def invoke_action_callback(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        message_id = str((payload or {}).get("message_id") or "")
        route = "/messages"
        if message_id == "msg-001":
            route = "/publish/publish-002"
        if message_id == "msg-002":
            route = "/settings"
        return {"ok": True, "response": {"action_type": "open_page", "target": {"route": route}}}


class MockPlatformServices:
    def __init__(self) -> None:
        self.config = MockConfigService()
        self.plugin_manager = MockPluginManagerService()
        self.accounts = MockAccountService()
        self.articles = MockArticleService()
        self.publish = MockPublishService()


def build_mock_frontend_app() -> Flask:
    app = Flask(__name__, template_folder=str(WEB_ROOT / "templates"), static_folder=str(WEB_ROOT / "static"))
    app.config["JSON_AS_ASCII"] = False
    app.config["TESTING"] = True
    app.extensions["platform_services"] = MockPlatformServices()
    register_health_routes(app)
    register_platform_routes(app)
    return app


if __name__ == "__main__":
    build_mock_frontend_app().run(host="127.0.0.1", port=5012, debug=True)
