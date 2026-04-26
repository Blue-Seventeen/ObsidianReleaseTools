from flask import Flask

from src.main.services import init_app_services
from src.main.web.routes.health import register_health_routes
from src.main.web.routes.register import register_platform_routes


def create_app(
    *,
    root_path=None,
    service_config_overrides=None,
    repo_context=None,
    testing: bool = False,
) -> Flask:
    """Create the Flask application used by the platform side."""

    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config["JSON_AS_ASCII"] = False
    app.config["TESTING"] = testing

    init_app_services(
        app,
        root_path=root_path,
        config_overrides=service_config_overrides,
        repo_context=repo_context,
    )
    register_health_routes(app)
    register_platform_routes(app)

    return app
