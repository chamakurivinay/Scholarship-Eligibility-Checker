"""Flask application factory and entry point for the Scholarship Eligibility Checker."""

import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler

from flask import Flask, render_template

from config import Config, LOG_FILE
from modules.database import create_tables, seed_defaults
from modules.security import generate_csrf_token, get_current_user
from routes.admin_routes import admin_bp
from routes.api_routes import api_bp
from routes.auth_routes import auth_bp
from routes.main_routes import main_bp


def format_inr(value):
    """Format a numeric value using the Indian numbering system (e.g. ₹1,50,000)."""
    if value is None:
        return "-"
    try:
        amount = int(round(float(value)))
    except (TypeError, ValueError):
        return str(value)

    sign = "-" if amount < 0 else ""
    digits = str(abs(amount))
    if len(digits) <= 3:
        return f"{sign}₹{digits}"

    last_three = digits[-3:]
    rest = digits[:-3]
    groups = []
    while len(rest) > 2:
        groups.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.append(rest)
    formatted_rest = ",".join(reversed(groups))
    return f"{sign}₹{formatted_rest},{last_three}"


def _configure_logging(app):
    """Set up rotating file logging in instance/app.log outside test mode."""
    if app.config.get("TESTING"):
        return
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    if not any(isinstance(h, RotatingFileHandler) for h in app.logger.handlers):
        handler = RotatingFileHandler(LOG_FILE, maxBytes=512_000, backupCount=3, encoding="utf-8")
        handler.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        )
        handler.setLevel(logging.INFO)
        app.logger.addHandler(handler)
        app.logger.setLevel(logging.INFO)


def create_app(config_class=Config):
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    _configure_logging(app)

    create_tables()
    seed_defaults(app.config.get("SCHOLARSHIP_FILE"))

    app.jinja_env.filters["inr"] = format_inr

    @app.context_processor
    def inject_globals():
        return {
            "current_user": get_current_user(),
            "csrf_token": generate_csrf_token,
            "current_year": datetime.now().year,
        }

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("error.html", code=403, title="Access Denied", message=error.description), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html", code=404, title="Page Not Found", message=error.description), 404

    @app.errorhandler(500)
    def server_error(error):
        app.logger.exception("Unhandled server error: %s", error)
        return (
            render_template(
                "error.html",
                code=500,
                title="Something Went Wrong",
                message="An unexpected server error occurred. Please try again.",
            ),
            500,
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
