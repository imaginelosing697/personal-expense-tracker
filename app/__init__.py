import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from flask_login import current_user

from app.config import CONFIG_MAP
from app.extensions import csrf, db, login_manager
from app.services.category_service import ensure_predefined_categories
from app.services.notification_service import (
    get_recent_notifications,
    get_unread_count,
)
from app.utils.formatters import format_currency, get_currency_symbol


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    load_dotenv()

    flask_app = Flask(__name__)
    env_name = config_name or os.getenv("FLASK_ENV", "development")
    flask_app.config.from_object(CONFIG_MAP.get(env_name, CONFIG_MAP["development"]))

    db.init_app(flask_app)
    login_manager.init_app(flask_app)
    csrf.init_app(flask_app)

    _register_blueprints(flask_app)
    _register_context_processors(flask_app)
    _register_error_handlers(flask_app)

    with flask_app.app_context():
        # Import models so SQLAlchemy metadata is aware of all tables
        import app.models  # noqa: F401

        db.create_all()
        ensure_predefined_categories()

    return flask_app


def _register_blueprints(app: Flask) -> None:
    """Register all modular route blueprints."""
    from app.routes.analytics import analytics_bp
    from app.routes.auth import auth_bp
    from app.routes.budgets import budgets_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.goals import goals_bp
    from app.routes.recurring import recurring_bp
    from app.routes.reports import reports_bp
    from app.routes.settings import settings_bp
    from app.routes.transactions import transactions_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(budgets_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(goals_bp)
    app.register_blueprint(recurring_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(settings_bp)


def _register_context_processors(app: Flask) -> None:
    """Inject currency formatting and notification helpers into Jinja2 templates."""

    @app.context_processor
    def inject_globals():
        currency_code = (
            current_user.currency if current_user.is_authenticated else "INR"
        )
        unread_count = (
            get_unread_count(current_user.id) if current_user.is_authenticated else 0
        )
        notifications = (
            get_recent_notifications(current_user.id, limit=10)
            if current_user.is_authenticated
            else []
        )
        return {
            "currency_code": currency_code,
            "currency_symbol": get_currency_symbol(currency_code),
            "format_money": lambda amt: format_currency(amt, currency_code),
            "unread_notifications_count": unread_count,
            "recent_notifications": notifications,
        }


def _register_error_handlers(app: Flask) -> None:
    """Return user-friendly HTML or JSON responses for common HTTP errors."""

    def _handle_error(code: int, title: str, message: str):
        if request.path.startswith("/api/"):
            return jsonify({"error": message}), code
        return render_template("layouts/error.html", code=code, title=title, message=message), code

    @app.errorhandler(400)
    def bad_request(_err):
        return _handle_error(400, "Bad Request", "The request could not be processed. Please check your input.")

    @app.errorhandler(403)
    def forbidden(_err):
        return _handle_error(403, "Access Denied", "You do not have permission to view this resource.")

    @app.errorhandler(404)
    def not_found(_err):
        return _handle_error(404, "Page Not Found", "The page you are looking for does not exist.")

    @app.errorhandler(500)
    def server_error(_err):
        db.session.rollback()
        return _handle_error(500, "Server Error", "An unexpected error occurred. Please try again later.")
