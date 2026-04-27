from __future__ import annotations

from typing import Any, Mapping

from src.main.publish.challenge import extract_challenge
from src.main.publish.executor import PluginExecutor, PublishExecutionError
from src.main.publish.repository import PublishRepository, PublishTaskRecord
from src.main.publish.tasks import STATUS_FAILED, STATUS_RUNNING, TERMINAL_TASK_STATUSES, derive_task_status


class PublishOrchestrator:
    """Coordinate validation, transformation, publish execution, and challenge continuation."""

    def __init__(
        self,
        plugin_provider: Any,
        repository: PublishRepository | None = None,
        browser_provider: Any | None = None,
    ) -> None:
        self.repository = repository or PublishRepository()
        self.executor = PluginExecutor(plugin_provider)
        self.browser_provider = browser_provider

    def create_publish_task(self, command: Mapping[str, Any]) -> dict[str, Any]:
        normalized = self._normalize_command(command)
        task = self.repository.create_task(
            plugin_id=normalized["plugin_id"],
            account_id=normalized["account_id"],
            article_id=normalized["article_id"],
            publish_mode=normalized["publish_mode"],
            request_payload=normalized["payload"],
            account_context=normalized["account_context"],
            login_payload=normalized["login_payload"],
            metadata=normalized["metadata"],
            task_id=normalized["task_id"],
        )
        normalized["payload"].setdefault("task_id", task.task_id)
        normalized["login_payload"].setdefault("task_id", task.task_id)
        normalized["metadata"].setdefault("platform_task_id", task.task_id)
        task = self.repository.update_task(
            task.task_id,
            status=STATUS_RUNNING,
            request_payload=normalized["payload"],
            login_payload=normalized["login_payload"],
            metadata=normalized["metadata"],
            progress_percent=5,
            current_step_code="publish_started",
            current_step_text="发布任务已启动",
            history_event="publish_started",
        )

        try:
            plugin = self.executor.resolve(task.plugin_id)

            validation = self.executor.validate_publish_payload(plugin, normalized["payload"])
            if not validation.get("ok", False):
                raise PublishExecutionError(validation.get("message") or "Publish payload validation failed.")
            task = self.repository.update_task(
                task.task_id,
                validated_payload=dict(validation.get("result") or {}),
                progress_percent=20,
                current_step_code="payload_validated",
                current_step_text="发布参数已校验",
                history_event="payload_validated",
            )

            activation_payload = dict(normalized["account_context"])
            if task.account_id and "account_id" not in activation_payload:
                activation_payload["account_id"] = task.account_id
            activation = self.executor.activate_account(plugin, activation_payload)
            if not activation.get("ok", False):
                raise PublishExecutionError(activation.get("message") or "Plugin account activation failed.")

            session_state = self.executor.ensure_session(plugin, normalized["login_payload"])
            task = self.repository.update_task(
                task.task_id,
                metadata={
                    **task.metadata,
                    "session": session_state.get("session") or {},
                    "active_account": activation.get("result") or {},
                },
                progress_percent=40,
                current_step_code="session_checked",
                current_step_text="账号会话已确认",
                history_event="session_checked",
            )

            transformed = self.executor.transform_content(plugin, normalized["payload"])
            if not transformed.get("ok", False):
                raise PublishExecutionError(transformed.get("message") or "Content transformation failed.")
            transformed_content = dict(transformed.get("result") or {})
            task = self.repository.update_task(
                task.task_id,
                transformed_content=transformed_content,
                progress_percent=65,
                current_step_code="content_transformed",
                current_step_text="正文已转换",
                history_event="content_transformed",
            )

            execution_payload = self._build_execution_payload(normalized["payload"], transformed_content)
            execution_payload = self._inject_runtime_context(
                plugin_id=task.plugin_id,
                account_id=task.account_id,
                task_id=task.task_id,
                payload=execution_payload,
            )
            publish_response = self.executor.execute_publish(plugin, execution_payload, task.publish_mode)
            return self._persist_execution_result(
                task.task_id,
                response=publish_response["response"],
                source="publish",
                publish_method=publish_response["method"],
            )
        except Exception as exc:
            return self._persist_exception(task.task_id, exc, source="publish_exception")

    def continue_challenge(self, task_id: str, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        task = self.repository.require_task(task_id)
        continuation_payload = self._build_challenge_payload(task, payload)
        task = self.repository.update_task(
            task.task_id,
            status=STATUS_RUNNING,
            challenge=None,
            challenge_type=None,
            history_event="challenge_continued",
        )

        try:
            plugin = self.executor.resolve(task.plugin_id)

            activation_payload = dict(task.account_context or {})
            if task.account_id and "account_id" not in activation_payload:
                activation_payload["account_id"] = task.account_id
            if activation_payload:
                activation = self.executor.activate_account(plugin, activation_payload)
                if not activation.get("ok", False):
                    raise PublishExecutionError(activation.get("message") or "Plugin account activation failed.")

            continuation_payload = self._inject_runtime_context(
                plugin_id=task.plugin_id,
                account_id=task.account_id,
                task_id=task.task_id,
                payload=continuation_payload,
            )
            response = self.executor.resolve_challenge(plugin, continuation_payload)
            return self._persist_execution_result(
                task.task_id,
                response=response,
                source="challenge_resolution",
                publish_method="resolve_challenge",
            )
        except Exception as exc:
            return self._persist_exception(task.task_id, exc, source="challenge_resolution_exception")

    def get_task(self, task_id: str, *, refresh: bool = False) -> dict[str, Any]:
        task = self.repository.require_task(task_id)
        refresh_error = None

        if refresh and task.plugin_task_id and task.status not in TERMINAL_TASK_STATUSES:
            try:
                plugin = self.executor.resolve(task.plugin_id)
                self._persist_execution_result(
                    task.task_id,
                    response=self.executor.get_task(plugin, task.plugin_task_id),
                    source="task_refresh",
                    publish_method="get_task",
                )
                task = self.repository.require_task(task.task_id)
            except Exception as exc:
                refresh_error = str(exc)

        latest_record = self.repository.latest_record(task.task_id)
        return {
            "ok": True,
            "task": task.to_dict(),
            "records": [record.to_dict() for record in self.repository.list_records(task_id=task.task_id)],
            "latest_record": latest_record.to_dict() if latest_record else None,
            "refresh_error": refresh_error,
        }

    def _persist_execution_result(
        self,
        task_id: str,
        *,
        response: Mapping[str, Any],
        source: str,
        publish_method: str,
    ) -> dict[str, Any]:
        task = self.repository.require_task(task_id)
        challenge = extract_challenge(response)
        next_status = derive_task_status(response, challenge_present=challenge is not None)
        error_message = None if next_status != STATUS_FAILED else self._resolve_error_message(response)
        plugin_task = response.get("task")
        plugin_task_id = None
        if isinstance(plugin_task, Mapping):
            plugin_task_id = str(plugin_task.get("task_id") or "").strip() or None

        normalized_result = {
            "ok": bool(response.get("ok", True)),
            "code": str(response.get("code") or "").strip(),
            "message": str(response.get("message") or "").strip(),
            "result": dict(response.get("result") or {}),
            "task": dict(plugin_task or {}),
            "challenge": challenge,
            "errors": list(response.get("errors") or []),
            "meta": dict(response.get("meta") or {}),
            "source": source,
            "publish_method": publish_method,
        }

        task = self.repository.update_task(
            task.task_id,
            status=next_status,
            challenge=challenge,
            challenge_type=challenge.get("type") if challenge else None,
            error_message=error_message,
            plugin_task_id=plugin_task_id or task.plugin_task_id,
            result=normalized_result,
            raw_response=dict(response.get("raw") or response),
            progress_percent=80 if challenge else (100 if next_status != STATUS_FAILED else task.progress_percent),
            current_step_code="waiting_challenge" if challenge else ("publish_failed" if next_status == STATUS_FAILED else "publish_completed"),
            current_step_text="等待人工处理" if challenge else ("发布失败" if next_status == STATUS_FAILED else "发布完成"),
            history_event=f"{source}_completed",
            history_details={"publish_method": publish_method, "status": next_status},
        )

        identifiers = self._extract_publish_identifiers(response)
        record = self.repository.create_record(
            task_id=task.task_id,
            plugin_id=task.plugin_id,
            account_id=task.account_id,
            article_id=task.article_id,
            status=task.status,
            source=source,
            publish_method=publish_method,
            draft_id=identifiers["draft_id"],
            platform_article_id=identifiers["platform_article_id"],
            challenge_type=task.challenge_type,
            error_message=task.error_message,
            result=normalized_result,
            raw_response=dict(response.get("raw") or response),
        )

        return {
            "ok": task.status != STATUS_FAILED,
            "task": task.to_dict(),
            "record": record.to_dict(),
            "challenge": challenge,
            "plugin_response": normalized_result,
        }

    def _persist_exception(self, task_id: str, exc: Exception, *, source: str) -> dict[str, Any]:
        task = self.repository.require_task(task_id)
        error_message = str(exc).strip() or exc.__class__.__name__
        task = self.repository.update_task(
            task.task_id,
            status=STATUS_FAILED,
            error_message=error_message,
            history_event=source,
            history_details={"exception_type": exc.__class__.__name__},
        )
        record = self.repository.create_record(
            task_id=task.task_id,
            plugin_id=task.plugin_id,
            account_id=task.account_id,
            article_id=task.article_id,
            status=task.status,
            source=source,
            error_message=error_message,
            result={"ok": False, "message": error_message},
            raw_response={"exception_type": exc.__class__.__name__, "message": error_message},
        )
        return {
            "ok": False,
            "task": task.to_dict(),
            "record": record.to_dict(),
            "error": error_message,
        }

    def _normalize_command(self, command: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(command, Mapping):
            raise TypeError("Publish command must be a mapping.")

        plugin_id = str(command.get("plugin_id") or "").strip()
        if not plugin_id:
            raise ValueError("plugin_id is required.")

        account_id = str(command.get("account_id") or "").strip()
        article_id = str(command.get("article_id") or "").strip()
        publish_mode = str(command.get("publish_mode") or "auto").strip().lower() or "auto"
        task_id = str(command.get("task_id") or "").strip() or None

        reserved_keys = {
            "plugin_id",
            "account_id",
            "article_id",
            "publish_mode",
            "payload",
            "account_context",
            "login_payload",
            "metadata",
            "task_id",
        }
        payload = dict(command.get("payload") or {})
        for key, value in command.items():
            if key not in reserved_keys and key not in payload:
                payload[key] = value

        if account_id and "account_id" not in payload:
            payload["account_id"] = account_id
        if article_id and "article_id" not in payload:
            payload["article_id"] = article_id
        if publish_mode and "publish_mode" not in payload:
            payload["publish_mode"] = publish_mode

        account_context = dict(command.get("account_context") or {})
        if account_id and "account_id" not in account_context:
            account_context["account_id"] = account_id

        login_payload = dict(command.get("login_payload") or {})
        if account_id and "account_id" not in login_payload:
            login_payload["account_id"] = account_id

        metadata = dict(command.get("metadata") or {})

        return {
            "plugin_id": plugin_id,
            "account_id": account_id,
            "article_id": article_id,
            "publish_mode": publish_mode,
            "task_id": task_id,
            "payload": payload,
            "account_context": account_context,
            "login_payload": login_payload,
            "metadata": metadata,
        }

    def _build_execution_payload(
        self,
        payload: Mapping[str, Any],
        transformed_content: Mapping[str, Any],
    ) -> dict[str, Any]:
        execution_payload = dict(payload)
        if transformed_content.get("html") and not execution_payload.get("article_html"):
            execution_payload["article_html"] = transformed_content.get("html")
        if transformed_content.get("ast") is not None and execution_payload.get("article_ast") is None:
            execution_payload["article_ast"] = transformed_content.get("ast")
        if transformed_content.get("markdown") and not execution_payload.get("article_markdown"):
            execution_payload["article_markdown"] = transformed_content.get("markdown")
        if transformed_content.get("marktrans_style_id") and not execution_payload.get("marktrans_style_id"):
            execution_payload["marktrans_style_id"] = transformed_content.get("marktrans_style_id")
        if transformed_content.get("active_marktrans_style") and not execution_payload.get("active_marktrans_style"):
            execution_payload["active_marktrans_style"] = transformed_content.get("active_marktrans_style")
        return execution_payload

    def build_runtime_context(
        self,
        *,
        plugin_id: str,
        account_id: str = "",
        task_id: str = "",
        payload: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Build non-persistent runtime handles injected at plugin-call time."""

        if self.browser_provider is None:
            return {}
        request = dict(payload or {})
        actual_plugin_id = str(plugin_id or request.get("plugin_id") or "").strip()
        actual_account_id = str(account_id or request.get("account_id") or "default").strip() or "default"
        actual_task_id = str(task_id or request.get("task_id") or "").strip()
        return {
            "browser_provider": self.browser_provider,
            "browser_context": {
                "managed_by": "platform",
                "plugin_id": actual_plugin_id,
                "account_id": actual_account_id,
                "task_id": actual_task_id,
            },
        }

    def _inject_runtime_context(
        self,
        *,
        plugin_id: str,
        account_id: str,
        task_id: str,
        payload: Mapping[str, Any],
    ) -> dict[str, Any]:
        runtime_context = self.build_runtime_context(
            plugin_id=plugin_id,
            account_id=account_id,
            task_id=task_id,
            payload=payload,
        )
        if not runtime_context:
            return dict(payload)
        enriched = dict(payload)
        enriched.update(runtime_context)
        return enriched

    def _build_challenge_payload(
        self,
        task: PublishTaskRecord,
        payload: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        merged = dict(task.request_payload or {})
        if task.challenge and isinstance(task.challenge.get("payload"), Mapping):
            merged.update(task.challenge.get("payload") or {})
        merged.update(dict(payload or {}))
        if task.plugin_task_id and "plugin_task_id" not in merged:
            merged["plugin_task_id"] = task.plugin_task_id
        if task.task_id and "task_id" not in merged:
            merged["task_id"] = task.task_id
        if task.account_id and "account_id" not in merged:
            merged["account_id"] = task.account_id
        if task.article_id and "article_id" not in merged:
            merged["article_id"] = task.article_id
        return merged

    def _extract_publish_identifiers(self, response: Mapping[str, Any]) -> dict[str, str | None]:
        result = response.get("result")
        if not isinstance(result, Mapping):
            result = {}

        draft_id = (
            str(result.get("draft_id") or "").strip()
            or str(result.get("draft_media_id") or "").strip()
            or str(result.get("media_id") or "").strip()
            or str(response.get("draft_id") or "").strip()
            or str(response.get("draft_media_id") or "").strip()
            or str(response.get("media_id") or "").strip()
            or None
        )
        platform_article_id = (
            str(result.get("platform_article_id") or "").strip()
            or str(result.get("published_article_id") or "").strip()
            or str(response.get("platform_article_id") or "").strip()
            or None
        )
        return {
            "draft_id": draft_id,
            "platform_article_id": platform_article_id,
        }

    def _resolve_error_message(self, response: Mapping[str, Any]) -> str | None:
        if response.get("message"):
            return str(response.get("message")).strip()

        errors = response.get("errors")
        if isinstance(errors, list) and errors:
            return str(errors[0]).strip()

        return None


__all__ = ["PublishOrchestrator"]
