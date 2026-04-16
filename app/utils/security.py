from functools import wraps

from flask import abort, g, redirect, request, session, url_for


def generate_csrf_token():
    """Generates and retrieves the CSRF token from the session."""
    return session.get("csrf_token", "")


def validate_csrf():
    """Validates the submitted CSRF token against the session token."""
    submitted_token = request.form.get("csrf_token", "")
    session_token = session.get("csrf_token", "")
    return bool(submitted_token) and submitted_token == session_token


def login_required(view):
    """Decorator to require a logged-in user for a given view."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not g.get("current_user"):
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped_view


def admin_required(view):
    """Decorator to require a logged-in admin user for a given view."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        user = g.get("current_user")
        if not user:
            return redirect(url_for("auth.login", next=request.path))
        if user.role != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped_view
