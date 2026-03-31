import os
import signal
import threading

from flask import Flask, jsonify


def register_health_routes(app: Flask) -> None:
    """Register lightweight routes used for local sanity checks."""

    @app.get("/health")
    def health() -> tuple[dict[str, str], int]:
        return {"service": "ObsidianReleaseTools", "status": "ok"}, 200

    @app.post("/api/system/shutdown")
    def shutdown() -> tuple[dict[str, str], int]:
        """优雅关闭 Flask 服务器"""
        response = jsonify({"status": "shutting_down"})
        response.status_code = 200

        def delayed_shutdown():
            # 给响应足够时间返回给客户端
            threading.Event().wait(0.5)
            os.kill(os.getpid(), signal.SIGTERM)

        threading.Thread(target=delayed_shutdown, daemon=True).start()
        return response
