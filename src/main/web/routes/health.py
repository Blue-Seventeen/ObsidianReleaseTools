from flask import Flask


def register_health_routes(app: Flask) -> None:
    """Register lightweight routes used for local sanity checks."""

    @app.get("/health")
    def health() -> tuple[dict[str, str], int]:
        return {"service": "ObsidianReleaseTools", "status": "ok"}, 200
