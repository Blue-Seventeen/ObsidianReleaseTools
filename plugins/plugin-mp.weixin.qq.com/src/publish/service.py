from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import uuid4

from common.config import WechatPluginSettings, load_settings
from common.result import error_result, ok_result
from publish.automation import publish_by_automation
from publish.browser_draft import BrowserDraftPublisher, BrowserLoginRequired
from publish.direct import publish_direct
from publish.draft import WechatDraftPublisher
from publish.preview import preview_publish
from publish.runtime import (
    DEFAULT_MESSAGE_QUEUE,
    DEFAULT_TASK_STORE,
    WechatPluginMessageQueue,
    WechatPluginTaskStore,
)
from publish.validator import validate_publish_payload


class WechatPublishService:
    """Facade for WeChat draft, direct publish, challenge, and plugin messages."""

    def __init__(
        self,
        settings: WechatPluginSettings | None = None,
        *,
        draft_publisher_cls: Any = WechatDraftPublisher,
        browser_publisher_cls: Any = BrowserDraftPublisher,
        message_queue: WechatPluginMessageQueue | None = None,
        task_store: WechatPluginTaskStore | None = None,
    ) -> None:
        self.settings = settings or load_settings()
        self.draft_publisher_cls = draft_publisher_cls
        self.browser_publisher_cls = browser_publisher_cls
        self.draft_publisher = draft_publisher_cls(settings=self.settings)
        self.message_queue = message_queue or DEFAULT_MESSAGE_QUEUE
        self.task_store = task_store or DEFAULT_TASK_STORE

    def validate_publish_payload(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            return ok_result(
                validate_publish_payload(payload),
                code="WECHAT_PUBLISH_PAYLOAD_VALID",
                message="WeChat publish payload is valid.",
            )
        except Exception as exc:
            return error_result(
                str(exc),
                code="WECHAT_PUBLISH_PAYLOAD_INVALID",
                errors=[self._sanitize_exception(exc)],
            )

    def preview_publish(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        return preview_publish(payload)

    def publish_draft(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Raw OpenAPI draft publish kept for the plugin web console."""
        return self._publish_openapi_draft(payload)

    def publish_draft_with_fallback(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Create a draft using OpenAPI first and browser automation as fallback."""
        payload = dict(payload or {})
        browser_provider = payload.pop("browser_provider", None)
        payload.pop("browser_context", None)
        strategy = self._resolve_publish_strategy(payload)
        task_id = self._resolve_task_id(payload)
        account_id = str(payload.get("account_id") or "").strip()
        plugin_id = str(payload.get("plugin_id") or "plugin-mp.weixin.qq.com").strip() or "plugin-mp.weixin.qq.com"

        self.task_store.upsert(
            task_id,
            status="running",
            progress=10,
            publish_strategy=strategy,
            account_id=account_id,
            plugin_id=plugin_id,
        )

        openapi_error: Exception | None = None
        if strategy in {"openapi", "openapi_then_browser"}:
            try:
                result = self._publish_openapi_draft(payload)
                return self._success_envelope(
                    task_id=task_id,
                    result=result,
                    publish_method="openapi",
                    publish_strategy=strategy,
                    fallback_used=False,
                )
            except Exception as exc:
                openapi_error = exc
                self._enqueue_openapi_fallback_message(
                    plugin_id=plugin_id,
                    account_id=account_id,
                    task_id=task_id,
                    exc=exc,
                    fallback_enabled=strategy == "openapi_then_browser",
                )
                if strategy == "openapi":
                    return self._failed_envelope(
                        task_id=task_id,
                        message="WeChat OpenAPI draft creation failed.",
                        code=self._classify_openapi_error(exc)["code"],
                        exc=exc,
                        publish_strategy=strategy,
                    )

        try:
            result = self._publish_browser_draft(payload, browser_provider=browser_provider)
            return self._success_envelope(
                task_id=task_id,
                result=result,
                publish_method="browser",
                publish_strategy=strategy,
                fallback_used=openapi_error is not None,
                fallback_error=openapi_error,
            )
        except BrowserLoginRequired as exc:
            challenge = self._login_challenge(task_id=task_id, account_id=account_id, payload=payload)
            self.task_store.upsert(
                task_id,
                status="waiting_challenge",
                progress=70,
                challenge=challenge,
                error=str(exc),
            )
            self._enqueue_login_required_message(plugin_id, account_id, task_id, challenge)
            return ok_result(
                {
                    "status": "waiting_challenge",
                    "fallback_error": self._sanitize_exception(openapi_error) if openapi_error else None,
                },
                code="WECHAT_BROWSER_LOGIN_REQUIRED",
                message="WeChat browser login is required before continuing draft creation.",
                task={"task_id": task_id, "status": "waiting_challenge", "progress": 70},
                challenge=challenge,
                errors=[self._sanitize_exception(openapi_error)] if openapi_error else [],
                meta={
                    "publish_mode": "draft",
                    "publish_strategy": strategy,
                    "publish_method": "browser",
                    "fallback_used": openapi_error is not None,
                },
            )
        except Exception as exc:
            self._enqueue_browser_failure_message(plugin_id, account_id, task_id, exc)
            return self._failed_envelope(
                task_id=task_id,
                message="WeChat browser draft creation failed.",
                code="WECHAT_BROWSER_DRAFT_FAILED",
                exc=exc,
                publish_strategy=strategy,
                fallback_error=openapi_error,
            )

    def upload_asset(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = dict(payload or {})
        asset_path = str(payload.get("file_path") or payload.get("asset_path") or payload.get("path") or "").strip()
        if not asset_path:
            return error_result("file_path is required.", code="WECHAT_ASSET_PATH_REQUIRED")
        asset_type = str(payload.get("asset_type") or payload.get("type") or "image").strip().lower() or "image"
        api_client = self.draft_publisher.api_client
        access_token = api_client.get_access_token()
        if asset_type in {"cover", "thumb", "thumbnail"}:
            media_id = api_client.upload_thumb(access_token, asset_path)
            return ok_result(
                {"media_id": media_id, "asset_type": asset_type, "file_path": str(Path(asset_path))},
                code="WECHAT_ASSET_UPLOADED",
                message="WeChat asset uploaded.",
            )
        url = api_client.upload_article_image(access_token, asset_path)
        return ok_result(
            {"url": url, "asset_type": asset_type, "file_path": str(Path(asset_path))},
            code="WECHAT_ASSET_UPLOADED",
            message="WeChat asset uploaded.",
        )

    def publish_direct(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        return publish_direct(payload)

    def publish_one_click(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = dict(payload or {})
        mode = str(payload.get("publish_mode") or "").strip().lower()
        if mode == "full_automation":
            return publish_by_automation(payload)

        browser_provider = payload.pop("browser_provider", None)
        payload.pop("browser_context", None)
        strategy = self._resolve_publish_strategy(payload)
        task_id = self._resolve_task_id(payload)
        account_id = str(payload.get("account_id") or "").strip()
        plugin_id = str(payload.get("plugin_id") or "plugin-mp.weixin.qq.com").strip() or "plugin-mp.weixin.qq.com"

        self.task_store.upsert(
            task_id,
            status="running",
            progress=10,
            publish_mode="one_click",
            publish_strategy=strategy,
            account_id=account_id,
            plugin_id=plugin_id,
        )

        openapi_error: Exception | None = None
        if strategy in {"openapi", "openapi_then_browser"}:
            try:
                result = self._publish_openapi_one_click(payload)
                return self._success_envelope(
                    task_id=task_id,
                    result=result,
                    publish_method="openapi",
                    publish_strategy=strategy,
                    fallback_used=False,
                    publish_mode="one_click",
                    code="WECHAT_PUBLISH_SUBMITTED",
                    message="WeChat publish task submitted.",
                )
            except Exception as exc:
                openapi_error = exc
                self._enqueue_openapi_fallback_message(
                    plugin_id=plugin_id,
                    account_id=account_id,
                    task_id=task_id,
                    exc=exc,
                    fallback_enabled=strategy == "openapi_then_browser",
                )
                if strategy == "openapi":
                    return self._failed_envelope(
                        task_id=task_id,
                        message="WeChat OpenAPI one-click publish failed.",
                        code=self._classify_openapi_error(exc)["code"],
                        exc=exc,
                        publish_strategy=strategy,
                        publish_mode="one_click",
                    )

        if browser_provider is not None:
            payload["browser_provider"] = browser_provider
        draft_result = self.publish_draft_with_fallback(payload)
        if openapi_error and draft_result.get("ok"):
            meta = dict(draft_result.get("meta") or {})
            meta["one_click_openapi_error"] = self._sanitize_exception(openapi_error)
            draft_result["meta"] = meta
        if not draft_result.get("ok"):
            return draft_result
        if draft_result.get("challenge"):
            return draft_result

        task = dict(draft_result.get("task") or {})
        task["status"] = "waiting_challenge"
        challenge_payload = dict(draft_result.get("result") or {})
        challenge_payload.update({"task_id": task.get("task_id"), "account_id": payload.get("account_id")})
        return ok_result(
            dict(draft_result.get("result") or {}),
            code="WECHAT_MANUAL_PUBLISH_REQUIRED",
            message="Draft created. Manual publish confirmation is required.",
            task=task,
            challenge={
                "challenge_id": f"wechat-manual-publish-{task.get('task_id')}",
                "type": "manual_confirm",
                "message": "Open WeChat backend and confirm the final publish manually.",
                "payload": challenge_payload,
                "actions": [
                    {
                        "label": "Open Draft Editor",
                        "callback_name": "open_draft_editor",
                        "callback_payload": challenge_payload,
                        "primary": True,
                    }
                ],
            },
            meta=dict(draft_result.get("meta") or {}),
        )

    def resolve_challenge(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = dict(payload or {})
        browser_provider = payload.pop("browser_provider", None)
        payload.pop("browser_context", None)
        action = str(payload.get("action") or payload.get("callback_name") or "").strip()
        if action == "open_login_page":
            task_id = self._resolve_task_id(payload)
            account_id = str(payload.get("account_id") or "").strip()
            return ok_result(
                self._create_browser_publisher(browser_provider=browser_provider).open_login_page(payload),
                code="WECHAT_LOGIN_PAGE_OPENED",
                message="WeChat login page opened.",
                task={"task_id": task_id, "status": "waiting_challenge", "progress": 70},
                challenge=self._login_challenge(task_id=task_id, account_id=account_id, payload=payload),
                meta={"publish_method": "browser"},
            )

        payload["publish_strategy"] = "browser"
        if browser_provider is not None:
            payload["browser_provider"] = browser_provider
        return self.publish_draft_with_fallback(payload)

    def get_task(self, task_id: str) -> dict[str, Any]:
        task = self.task_store.get(str(task_id or "").strip())
        if task is None:
            return ok_result(
                {"task_id": task_id, "status": "pending"},
                code="WECHAT_TASK_NOT_FOUND",
                message="Plugin task snapshot was not found; platform task remains authoritative.",
                task={"task_id": task_id, "status": "pending"},
            )
        return ok_result(task, code="WECHAT_TASK_SNAPSHOT", message="WeChat task snapshot.", task=task)

    def invoke_action_callback(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        request = dict(payload or {})
        callback_name = str(request.get("callback_name") or "").strip()
        callback_payload = request.get("callback_payload")
        if not isinstance(callback_payload, dict):
            callback_payload = {}
        callback_payload = dict(callback_payload)
        browser_provider = callback_payload.pop("browser_provider", None)
        callback_payload.pop("browser_context", None)

        if callback_name == "open_login_page":
            result = self._create_browser_publisher(browser_provider=browser_provider).open_login_page(callback_payload)
            return ok_result(result, code="WECHAT_LOGIN_PAGE_OPENED", message="WeChat login page opened.")
        if callback_name == "resume_browser_draft_publish":
            callback_payload["publish_strategy"] = "browser"
            if browser_provider is not None:
                callback_payload["browser_provider"] = browser_provider
            return self.publish_draft_with_fallback(callback_payload)
        if callback_name == "open_draft_editor":
            return self._open_draft_editor_callback(callback_payload, browser_provider=browser_provider)
        if callback_name == "refresh_backend_draft":
            return self._refresh_backend_draft_callback(callback_payload, browser_provider=browser_provider)

        return error_result(
            f"Unsupported callback_name: {callback_name}",
            code="WECHAT_UNSUPPORTED_ACTION_CALLBACK",
        )

    def poll_messages(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        return self.message_queue.poll(payload)

    def ack_messages(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        return self.message_queue.ack(payload)

    def _publish_openapi_draft(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.draft_publisher.publish_to_draft(
            article_path=str(payload.get("article_path") or "").strip(),
            article_html=str(payload.get("article_html") or "").strip(),
            article_markdown=str(payload.get("article_markdown") or "").strip(),
            article_ast=payload.get("article_ast"),
            title=str(payload.get("title") or "").strip(),
            digest=str(payload.get("digest") or "").strip(),
            thumb_image=str(payload.get("thumb_image") or "").strip(),
            mapping_template=str(payload.get("mapping_template") or "").strip(),
            attachment_directory_path=str(payload.get("attachment_directory_path") or "").strip(),
            marktrans_style_id=int(payload.get("marktrans_style_id") or 0),
        )

    def _publish_openapi_one_click(self, payload: dict[str, Any]) -> dict[str, Any]:
        kwargs: dict[str, Any] = {
            "marktrans_style_id": int(payload.get("marktrans_style_id") or 0),
        }
        for key in (
            "article_path",
            "article_html",
            "article_markdown",
            "title",
            "digest",
            "thumb_image",
            "mapping_template",
            "attachment_directory_path",
        ):
            value = str(payload.get(key) or "").strip()
            if value:
                kwargs[key] = value
        if payload.get("article_ast") is not None:
            kwargs["article_ast"] = payload.get("article_ast")
        return self.draft_publisher.publish_one_click(**kwargs)

    def _publish_browser_draft(
        self,
        payload: dict[str, Any],
        *,
        browser_provider: Any | None = None,
    ) -> dict[str, Any]:
        return self._create_browser_publisher(browser_provider=browser_provider).create_draft(payload)

    def _create_browser_publisher(self, *, browser_provider: Any | None = None) -> Any:
        try:
            return self.browser_publisher_cls(settings=self.settings, browser_provider=browser_provider)
        except TypeError:
            return self.browser_publisher_cls(settings=self.settings)

    def _resolve_publish_strategy(self, payload: dict[str, Any]) -> str:
        raw = str(
            payload.get("publish_strategy")
            or payload.get("strategy")
            or self.settings.default_publish_strategy
            or "openapi_then_browser"
        ).strip().lower()
        aliases = {
            "auto": "openapi_then_browser",
            "default": "openapi_then_browser",
            "api": "openapi",
            "openapi_only": "openapi",
            "browser_only": "browser",
        }
        normalized = aliases.get(raw, raw)
        if normalized not in {"openapi", "browser", "openapi_then_browser"}:
            return "openapi_then_browser"
        return normalized

    def _resolve_task_id(self, payload: dict[str, Any]) -> str:
        return str(payload.get("task_id") or payload.get("plugin_task_id") or "").strip() or f"wechat-task-{uuid4().hex[:12]}"

    def _success_envelope(
        self,
        *,
        task_id: str,
        result: dict[str, Any],
        publish_method: str,
        publish_strategy: str,
        fallback_used: bool,
        fallback_error: Exception | None = None,
        publish_mode: str = "draft",
        code: str = "WECHAT_DRAFT_CREATED",
        message: str = "WeChat draft created.",
    ) -> dict[str, Any]:
        task = self.task_store.upsert(
            task_id,
            status="success",
            progress=100,
            publish_mode=publish_mode,
            publish_method=publish_method,
            publish_strategy=publish_strategy,
            result=result,
        )
        errors = [self._sanitize_exception(fallback_error)] if fallback_error else []
        return ok_result(
            result,
            code=code,
            message=message,
            task={"task_id": task_id, "status": "success", "progress": 100},
            errors=errors,
            meta={
                "publish_mode": publish_mode,
                "publish_method": publish_method,
                "publish_strategy": publish_strategy,
                "fallback_used": fallback_used,
                "plugin_task": task,
            },
        )

    def _failed_envelope(
        self,
        *,
        task_id: str,
        message: str,
        code: str,
        exc: Exception,
        publish_strategy: str,
        fallback_error: Exception | None = None,
        publish_mode: str = "draft",
    ) -> dict[str, Any]:
        error_payloads = []
        if fallback_error is not None:
            error_payloads.append(self._sanitize_exception(fallback_error))
        error_payloads.append(self._sanitize_exception(exc))
        task = self.task_store.upsert(
            task_id,
            status="failed",
            progress=100,
            error=str(exc),
            publish_mode=publish_mode,
            publish_strategy=publish_strategy,
        )
        return error_result(
            message,
            code=code,
            result={"status": "failed"},
            task={"task_id": task_id, "status": "failed", "progress": 100},
            errors=error_payloads,
            meta={"publish_mode": publish_mode, "publish_strategy": publish_strategy, "plugin_task": task},
        )

    def _login_challenge(self, *, task_id: str, account_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        callback_payload = dict(payload)
        callback_payload["task_id"] = task_id
        callback_payload["account_id"] = account_id
        return {
            "challenge_id": f"wechat-login-{task_id}",
            "type": "manual_confirm",
            "message": "WeChat backend login is required before browser automation can create the draft.",
            "payload": callback_payload,
            "actions": [
                {
                    "label": "Open WeChat Login",
                    "callback_name": "open_login_page",
                    "callback_payload": callback_payload,
                    "primary": True,
                },
                {
                    "label": "Continue Draft Publish",
                    "callback_name": "resume_browser_draft_publish",
                    "callback_payload": callback_payload,
                },
            ],
            "display": {"tone": "warning"},
        }

    def _enqueue_openapi_fallback_message(
        self,
        *,
        plugin_id: str,
        account_id: str,
        task_id: str,
        exc: Exception,
        fallback_enabled: bool,
    ) -> None:
        info = self._classify_openapi_error(exc)
        self.message_queue.add(
            plugin_id=plugin_id,
            account_id=account_id,
            task_id=task_id,
            level="warning" if fallback_enabled else "error",
            category="publish",
            code=info["code"],
            title="WeChat OpenAPI draft path failed",
            message=(
                "OpenAPI failed; browser automation fallback will be used."
                if fallback_enabled
                else "OpenAPI failed and fallback is disabled."
            ),
            detail=info["detail"],
            action={
                "callback_name": "resume_browser_draft_publish",
                "callback_payload": {"task_id": task_id, "account_id": account_id, "publish_strategy": "browser"},
            }
            if fallback_enabled
            else None,
            raw={"error": self._sanitize_exception(exc)},
        )

    def _enqueue_login_required_message(
        self,
        plugin_id: str,
        account_id: str,
        task_id: str,
        challenge: dict[str, Any],
    ) -> None:
        self.message_queue.add(
            plugin_id=plugin_id,
            account_id=account_id,
            task_id=task_id,
            level="warning",
            category="challenge",
            code="WECHAT_BROWSER_LOGIN_REQUIRED",
            title="WeChat browser login required",
            message="Open the WeChat login page and continue the draft publish task after login.",
            action=challenge["actions"][0],
            display={"tone": "warning"},
            raw={"challenge": challenge},
        )

    def _enqueue_browser_failure_message(
        self,
        plugin_id: str,
        account_id: str,
        task_id: str,
        exc: Exception,
    ) -> None:
        self.message_queue.add(
            plugin_id=plugin_id,
            account_id=account_id,
            task_id=task_id,
            level="error",
            category="publish",
            code="WECHAT_BROWSER_DRAFT_FAILED",
            title="WeChat browser draft fallback failed",
            message="Browser automation could not create the WeChat draft.",
            detail=str(exc),
            raw={"error": self._sanitize_exception(exc)},
        )

    def _classify_openapi_error(self, exc: Exception) -> dict[str, str]:
        text = str(exc)
        lowered = text.lower()
        quota_markers = ("quota", "45009", "rate", "limit", "insufficient")
        if any(marker in lowered or marker in text for marker in quota_markers):
            return {"code": "WECHAT_OPENAPI_QUOTA_INSUFFICIENT", "detail": text}
        credential_markers = ("appid", "appsecret", "access_token", "credential", "invalid credential", "40001")
        if any(marker in lowered for marker in credential_markers):
            return {"code": "WECHAT_OPENAPI_CREDENTIAL_INVALID", "detail": text}
        return {"code": "WECHAT_OPENAPI_DRAFT_FAILED", "detail": text}

    def _sanitize_exception(self, exc: Exception | None) -> dict[str, Any]:
        if exc is None:
            return {}
        message = str(exc)
        for secret in (self.settings.appsecret, self.settings.stable_access_token):
            if secret:
                message = message.replace(secret, "***")
        return {"type": exc.__class__.__name__, "message": message}

    def _open_draft_editor_callback(
        self,
        payload: dict[str, Any],
        *,
        browser_provider: Any | None = None,
    ) -> dict[str, Any]:
        edit_url = str(payload.get("backend_edit_url") or "").strip()
        app_id = str(payload.get("backend_app_id") or payload.get("draft_id") or "").strip()
        if not edit_url and app_id:
            edit_url = f"https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit&action=edit&type=10&appmsgid={app_id}"
        if not edit_url:
            return error_result("backend_edit_url or backend_app_id is required.", code="WECHAT_DRAFT_EDIT_URL_REQUIRED")
        result = self._create_browser_publisher(browser_provider=browser_provider).open_backend_url(edit_url, payload)
        return ok_result(
            result,
            code="WECHAT_DRAFT_EDITOR_OPENED",
            message="WeChat draft editor target is ready.",
        )

    def _refresh_backend_draft_callback(
        self,
        payload: dict[str, Any],
        *,
        browser_provider: Any | None = None,
    ) -> dict[str, Any]:
        title = str(payload.get("title") or "").strip()
        if not title:
            return error_result("title is required to refresh backend draft state.", code="WECHAT_DRAFT_TITLE_REQUIRED")
        item = self._create_browser_publisher(browser_provider=browser_provider).find_draft_by_title(title)
        return ok_result(
            {"found": item is not None, "draft": item},
            code="WECHAT_BACKEND_DRAFT_REFRESHED",
            message="WeChat backend draft state refreshed.",
        )


__all__ = ["WechatDraftPublisher", "WechatPublishService"]
