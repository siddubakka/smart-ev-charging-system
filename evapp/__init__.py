"""Application factory, configuration and error handling (Chapter 5.5).

Every route in the system funnels unexpected exceptions through the
styled 500 page so raw stack traces are never exposed to the user.
"""
import os

from flask import Flask, render_template

from .db import fmt_dt, fmt_inr


def create_app(test_config=None):
    # Templates/static live at the project root (not inside the package),
    # so point Flask at them explicitly.
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    app = Flask(__name__,
                template_folder=os.path.join(root, "templates"),
                static_folder=os.path.join(root, "static"))

    app.config.update(
        # Sessions keep the logged-in EV owner / admin identity.
        SECRET_KEY=os.environ.get("SECRET_KEY", "voltslot-dev-secret-change-in-production"),
        DB_HOST=os.environ.get("MYSQL_HOST", "127.0.0.1"),
        DB_PORT=int(os.environ.get("MYSQL_PORT", 3306)),
        DB_USER=os.environ.get("MYSQL_USER", "root"),
        DB_PASSWORD=os.environ.get("MYSQL_PASSWORD", ""),  # set via env, never committed
        DB_NAME=os.environ.get("MYSQL_DATABASE", "ev_charging_db"),
        # Booking guard rails (validated again by the CHECK constraints).
        MAX_SLOT_HOURS=8,
        ESTIMATE_LOAD_FACTOR=0.90,
    )
    if test_config:
        app.config.update(test_config)

    from . import db as db_module
    db_module.init_app(app)

    from .auth import bp as auth_bp
    from .main import bp as main_bp
    from .vehicles import bp as vehicles_bp
    from .booking import bp as booking_bp
    from .admin import bp as admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(vehicles_bp)
    app.register_blueprint(booking_bp)
    app.register_blueprint(admin_bp)

    # ------------------------------------------------------------------
    # Error handling: friendly pages instead of stack traces.
    # ------------------------------------------------------------------
    @app.errorhandler(404)
    def not_found(_err):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_err):
        return render_template("errors/500.html"), 500

    @app.errorhandler(405)
    def method_not_allowed(_err):
        return render_template("errors/404.html", reason="That action is not allowed here."), 405

    # ------------------------------------------------------------------
    # Template helpers
    # ------------------------------------------------------------------
    app.jinja_env.filters["inr"] = fmt_inr
    app.jinja_env.filters["dt"] = fmt_dt

    return app
