"""Test Message Generator Web Console."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from flask import Flask, render_template, request, jsonify

# Setup path for plugin imports
SRC_DIR = Path(__file__).resolve().parents[1]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from shared_queue import get_shared_queue, _new_message_id, _new_timestamp

# Default port for this web console
DEFAULT_PORT = 9020


class TestMessageWebConsole:
    """Web console for the test message generator plugin.

    This console uses the shared message queue, so messages added here
    will be visible when the platform polls the plugin.
    """

    def __init__(self) -> None:
        """Initialize the web console with shared queue."""
        self._queue = get_shared_queue()
        self.templates: list[dict[str, Any]] = []
        self._load_templates()

        # Create Flask app
        self.app = Flask(
            __name__,
            template_folder=str(Path(__file__).resolve().parent / "templates"),
            static_folder=str(Path(__file__).resolve().parent / "static"),
        )
        self._register_routes()

    def _load_templates(self) -> None:
        """Load message templates from config file."""
        config_path = Path(__file__).resolve().parents[2] / "config" / "message_templates.json"
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                config = json.load(f)
                self.templates = config.get("templates", [])
        except Exception:
            # Default templates if file not found
            self.templates = []

    def _json_response(self, data: dict[str, Any], status: int = 200) -> tuple:
        """Create a JSON response."""
        return jsonify(data), status, {"Content-Type": "application/json"}

    def _register_routes(self) -> None:
        """Register all routes."""

        @self.app.get("/")
        def index():
            """Render the main page."""
            return render_template("index.html")

        @self.app.get("/api/health")
        def health():
            """Health check endpoint."""
            return self._json_response({
                "ok": True,
                "plugin": "plugin-test-message-generator",
                "version": "0.1.0",
            })

        @self.app.get("/api/templates")
        def list_templates():
            """List all available message templates."""
            return self._json_response({
                "ok": True,
                "templates": self.templates,
            })

        @self.app.get("/api/templates/<template_id>")
        def get_template(template_id: str):
            """Get a specific template by ID."""
            for template in self.templates:
                if template["id"] == template_id:
                    return self._json_response({"ok": True, "template": template})
            return self._json_response({"ok": False, "error": f"Template {template_id} not found"}, 404)

        @self.app.post("/api/messages/generate")
        def generate_messages():
            """Generate random test messages."""
            from plugin import TestMessageGeneratorPlugin

            payload = request.get_json(silent=True) or {}
            count = min(int(payload.get("count", 5)), 50)
            levels = payload.get("levels") or ["info", "warning", "error", "success"]
            categories = payload.get("categories") or ["log", "auth", "publish"]
            with_action = payload.get("with_action", True)

            # Use a temporary plugin instance that shares the same queue
            plugin = TestMessageGeneratorPlugin()
            result = plugin.generate_messages({
                "count": count,
                "levels": levels,
                "categories": categories,
                "with_action": with_action,
            })

            return self._json_response({
                "ok": True,
                "message": f"成功生成 {result['generated_count']} 条消息",
                "generated_count": result["generated_count"],
                "message_ids": result["message_ids"],
                "total_messages": result["total_messages"],
            })

        @self.app.post("/api/messages/from-template")
        def generate_from_template():
            """Generate a message from a template."""
            payload = request.get_json(silent=True) or {}
            template_id = payload.get("template_id")

            if not template_id:
                return self._json_response({"ok": False, "error": "template_id is required"}, 400)

            # Find the template
            template = None
            for t in self.templates:
                if t["id"] == template_id:
                    template = t
                    break

            if not template:
                return self._json_response({"ok": False, "error": f"Template {template_id} not found"}, 404)

            # Get variable values from payload
            variables = payload.get("variables", {})
            message_text = template["message"]
            detail_text = template.get("detail", "")

            # Replace variables in message and detail
            try:
                message_text = message_text.format(**variables)
            except (KeyError, ValueError):
                pass

            try:
                detail_text = detail_text.format(**variables)
            except (KeyError, ValueError):
                pass

            # Create the message with template source marker
            message = {
                "message_id": _new_message_id(),
                "plugin_id": "plugin-test-message-generator",
                "account_id": payload.get("account_id", "test-account"),
                "task_id": payload.get("task_id", ""),
                "level": template["level"],
                "category": template["category"],
                "code": template["code"],
                "title": template["title"],
                "message": message_text,
                "detail": detail_text or f"[模板: {template['name']}] 通过 Web 控制台添加的消息",
                "created_at": _new_timestamp(),
                "status": "pending",
                "source": "template",  # Mark as template-added
                "display": {
                    "channel": "notification" if template["level"] in ("error", "warning") else "toast",
                    "sticky": template["level"] == "error",
                    "priority": "high" if template["level"] == "error" else "medium" if template["level"] == "warning" else "low",
                },
                "raw": {
                    "source": "web_console",
                    "template_id": template_id,
                    "variables": variables,
                },
            }

            # Add action if present in template
            if "action" in template:
                message["action"] = template["action"]

            # Add to shared queue
            self._queue.add_message(message)

            return self._json_response({
                "ok": True,
                "message": "消息已添加到队列",
                "created_message": message,
                "total_messages": self._queue.get_count(),
            })

        @self.app.post("/api/messages/custom")
        def add_custom_message():
            """Add a custom message with all fields specified."""
            payload = request.get_json(silent=True) or {}

            # Required fields
            level = payload.get("level", "info")
            category = payload.get("category", "log")
            title = payload.get("title", "自定义消息")
            message_text = payload.get("message", "")

            if not message_text:
                return self._json_response({"ok": False, "error": "message is required"}, 400)

            # Determine which blocks to include
            qr_image_base64 = payload.get("qr_image_base64", "")
            qr_title = payload.get("qr_title", "扫码验证")
            qr_expires_at = payload.get("qr_expires_at")  # QR code expiration time
            flow_steps = payload.get("flow_steps", [])
            error_title = payload.get("error_title", "")
            error_subtitle = payload.get("error_subtitle", "")
            error_lines = payload.get("error_lines", [])

            include_qr = bool(qr_image_base64)
            include_flow = bool(flow_steps)
            include_error = bool(error_title or error_lines)

            # Create the message with manual source marker
            message = {
                "message_id": _new_message_id(),
                "plugin_id": "plugin-test-message-generator",
                "account_id": payload.get("account_id", "test-account"),
                "task_id": payload.get("task_id", ""),
                "level": level,
                "category": category,
                "code": payload.get("code", "MANUAL"),
                "title": title,
                "message": message_text,
                "detail": payload.get("detail", "") or "[手动添加] 通过 Web 控制台添加的消息",
                "created_at": _new_timestamp(),
                "status": "pending",
                "source": "manual",  # Mark as manually added
                "display": {
                    "channel": payload.get("display_channel", "notification" if level in ("error", "warning") else "toast"),
                    "sticky": payload.get("display_sticky", level == "error"),
                    "priority": payload.get("display_priority", "high" if level == "error" else "medium" if level == "warning" else "low"),
                },
                # Custom blocks configuration
                "blocks": {
                    "qr": include_qr,
                    "flow": include_flow,
                    "error": include_error,
                    "qr_image_base64": qr_image_base64,
                    "qr_title": qr_title,
                    "qr_expires_at": qr_expires_at,
                    "flow_steps": flow_steps,
                    "error_title": error_title,
                    "error_subtitle": error_subtitle,
                    "error_lines": error_lines,
                },
                "raw": {
                    "source": "web_console",
                    **payload.get("raw", {}),
                },
            }

            # Add action if present
            if "action" in payload:
                message["action"] = payload["action"]

            # Add to shared queue
            self._queue.add_message(message)

            return self._json_response({
                "ok": True,
                "message": "自定义消息已添加到队列",
                "created_message": message,
                "total_messages": self._queue.get_count(),
            })

        @self.app.get("/api/messages")
        def list_messages():
            """List all messages in the queue."""
            payload = request.args.to_dict()
            limit = int(payload.get("limit", 50))
            levels = payload.get("levels", "").split(",") if payload.get("levels") else []
            categories = payload.get("categories", "").split(",") if payload.get("categories") else []
            status = payload.get("status")

            # Get messages from shared queue
            messages = self._queue.get_messages()

            # Filter messages
            filtered = []
            for msg in messages:
                if levels and msg.get("level") not in levels:
                    continue
                if categories and msg.get("category") not in categories:
                    continue
                if status and msg.get("status") != status:
                    continue
                filtered.append(msg)

            # Sort by created_at (newest first)
            filtered.sort(key=lambda x: x.get("created_at", ""), reverse=True)
            filtered = filtered[:limit]

            return self._json_response({
                "ok": True,
                "messages": filtered,
                "total": len(messages),
                "filtered": len(filtered),
            })

        @self.app.post("/api/messages/clear")
        def clear_messages():
            """Clear all messages from the queue."""
            count = self._queue.clear()
            return self._json_response({
                "ok": True,
                "message": f"已清空 {count} 条消息",
                "cleared_count": count,
            })

        @self.app.post("/api/messages/<message_id>/ack")
        def ack_message(message_id: str):
            """Acknowledge a specific message."""
            payload = request.get_json(silent=True) or {}
            status = payload.get("status", "acknowledged")

            acknowledged = self._queue.update_status([message_id], status)

            return self._json_response({
                "ok": True,
                "message": f"消息已标记为 {status}",
                "acknowledged_message_ids": acknowledged,
            })

        @self.app.post("/api/messages/ack-all")
        def ack_all_messages():
            """Acknowledge all pending messages."""
            messages = self._queue.get_messages()
            pending_ids = [m.get("message_id") for m in messages if m.get("status") == "pending" and m.get("message_id")]

            if not pending_ids:
                return self._json_response({
                    "ok": True,
                    "message": "没有待处理的消息",
                    "acknowledged_count": 0,
                })

            acknowledged = self._queue.update_status(pending_ids, "acknowledged")

            return self._json_response({
                "ok": True,
                "message": f"已确认 {len(acknowledged)} 条消息",
                "acknowledged_count": len(acknowledged),
            })

        @self.app.get("/api/messages/<message_id>")
        def get_message(message_id: str):
            """Get a specific message by ID."""
            messages = self._queue.get_messages()
            message = next((m for m in messages if m.get("message_id") == message_id), None)
            if not message:
                return self._json_response({"ok": False, "error": f"Message {message_id} not found"}, 404)
            return self._json_response({"ok": True, "message": message})

        @self.app.put("/api/messages/<message_id>")
        def update_message(message_id: str):
            """Update a message's content, including blocks like QR code."""
            payload = request.get_json(silent=True) or {}

            # Find the message in the queue
            messages = self._queue.get_messages()
            message = next((m for m in messages if m.get("message_id") == message_id), None)

            if not message:
                return self._json_response({"ok": False, "error": f"Message {message_id} not found"}, 404)

            # Update allowed fields
            if "title" in payload:
                message["title"] = payload["title"]
            if "message" in payload:
                message["message"] = payload["message"]
            if "level" in payload:
                message["level"] = payload["level"]
            if "category" in payload:
                message["category"] = payload["category"]
            if "detail" in payload:
                message["detail"] = payload["detail"]

            # Update blocks
            if "blocks" in payload:
                blocks = payload["blocks"]
                current_blocks = message.get("blocks", {})

                # Update QR data
                if "qr_image_base64" in blocks:
                    current_blocks["qr"] = bool(blocks.get("qr_image_base64"))
                    current_blocks["qr_image_base64"] = blocks["qr_image_base64"]
                if "qr_title" in blocks:
                    current_blocks["qr_title"] = blocks["qr_title"]
                if "qr_expires_at" in blocks:
                    current_blocks["qr_expires_at"] = blocks["qr_expires_at"]

                # Update flow steps
                if "flow_steps" in blocks:
                    current_blocks["flow"] = bool(blocks["flow_steps"])
                    current_blocks["flow_steps"] = blocks["flow_steps"]

                # Update error data
                if "error_title" in blocks:
                    current_blocks["error"] = bool(blocks.get("error_title") or blocks.get("error_lines"))
                    current_blocks["error_title"] = blocks.get("error_title", "")
                    current_blocks["error_subtitle"] = blocks.get("error_subtitle", "")
                    current_blocks["error_lines"] = blocks.get("error_lines", [])

                message["blocks"] = current_blocks

            # Update the message in the queue
            self._queue.update_message(message)

            return self._json_response({
                "ok": True,
                "message": "消息已更新",
                "updated_message": message,
            })

        @self.app.delete("/api/messages/<message_id>")
        def delete_message(message_id: str):
            """Delete a specific message."""
            deleted = self._queue.delete_message(message_id)
            if deleted:
                return self._json_response({"ok": True, "message": f"消息 {message_id} 已删除"})
            return self._json_response({"ok": False, "error": f"Message {message_id} not found"}, 404)

        @self.app.get("/api/stats")
        def get_stats():
            """Get queue statistics."""
            messages = self._queue.get_messages()
            by_level = {}
            by_category = {}
            by_status = {}
            by_source = {}

            for msg in messages:
                level = msg.get("level", "unknown")
                category = msg.get("category", "unknown")
                status = msg.get("status", "unknown")
                source = msg.get("source", "unknown")

                by_level[level] = by_level.get(level, 0) + 1
                by_category[category] = by_category.get(category, 0) + 1
                by_status[status] = by_status.get(status, 0) + 1
                by_source[source] = by_source.get(source, 0) + 1

            return self._json_response({
                "ok": True,
                "total": len(messages),
                "by_level": by_level,
                "by_category": by_category,
                "by_status": by_status,
                "by_source": by_source,
            })

        @self.app.errorhandler(Exception)
        def handle_error(exc: Exception):
            """Handle unexpected errors."""
            return self._json_response({
                "ok": False,
                "error": str(exc),
            }, 500)


def create_web_app() -> Flask:
    """Create the Flask application."""
    console = TestMessageWebConsole()
    return console.app


def run_server(port: int = DEFAULT_PORT, debug: bool = False) -> None:
    """Run the web server."""
    app = create_web_app()
    print(f"Test Message Generator Web Console running at http://127.0.0.1:{port}")
    app.run(host="0.0.0.0", port=port, debug=debug)


if __name__ == "__main__":
    run_server(debug=True)
