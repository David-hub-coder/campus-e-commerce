import secrets
from datetime import timedelta

from flask import Flask, g, session

from config import Config
from app.extensions import db
from app.models import User
from app.utils.security import generate_csrf_token


def create_app():
    """Initializes and configures the Flask application, setting up routing and database."""
    app = Flask(__name__)
    app.config.from_object(Config)
    app.permanent_session_lifetime = timedelta(seconds=app.config["PERMANENT_SESSION_LIFETIME"])

    db.init_app(app)

    from app.routes.auth import auth_bp
    from app.routes.shop import shop_bp
    from app.routes.admin import admin_bp
    from app.routes.main import main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(shop_bp)
    app.register_blueprint(admin_bp)

    @app.before_request
    def load_current_user():
        """Loads the current user from the session and sets up the CSRF token before each request."""
        g.current_user = None
        user_id = session.get("user_id")
        if user_id:
            g.current_user = db.session.get(User, user_id)
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)

    @app.context_processor
    def inject_security_helpers():
        """Injects the current user and CSRF token into all template contexts."""
        return {
            "current_user": g.get("current_user"),
            "csrf_token": generate_csrf_token,
        }

    with app.app_context():
        db.create_all()

    return app
