from __future__ import annotations

import os
import secrets
from pathlib import Path

from flask import Flask, render_template
from flask_wtf.csrf import CSRFError

from config import config_by_name

from .extensions import csrf, db, limiter, login_manager, migrate


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure a Personal Finance Tracker application instance."""
    selected_config = config_name or os.environ.get("FLASK_CONFIG", "development")
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_by_name.get(selected_config, config_by_name["development"]))

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    if selected_config == "production" and not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY must be configured in production.")
    if selected_config == "development" and not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = secrets.token_urlsafe(48)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "warning"

    from .commands import register_commands
    from .models import User  # noqa: F401
    from .routes.auth import auth_bp
    from .routes.categories import categories_bp
    from .routes.dashboard import dashboard_bp
    from .routes.budgets import budgets_bp
    from .routes.reports import reports_bp
    from .routes.settings import settings_bp
    from .routes.transactions import transactions_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(categories_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(budgets_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(transactions_bp)
    register_commands(app)

    from .services.money import format_money

    app.add_template_filter(format_money, "money")

    @app.context_processor
    def inject_settings() -> dict[str, str]:
        return {"app_name": "Personal Finance Tracker"}

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; connect-src 'self'; font-src 'self'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'",
        )
        return response

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/error.html", status_code=403, title="Access denied", message="You do not have permission to view this page."), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/error.html", status_code=404, title="Page not found", message="The page you requested does not exist or is unavailable."), 404

    @app.errorhandler(CSRFError)
    def csrf_error(_error):
        return render_template("errors/error.html", status_code=400, title="Request expired", message="Please refresh the page and try again."), 400

    @app.errorhandler(500)
    def server_error(_error):
        return render_template("errors/error.html", status_code=500, title="Something went wrong", message="An unexpected error occurred. Please try again."), 500

    return app
