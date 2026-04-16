import re
from urllib.parse import urlparse

import bcrypt
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.extensions import db
from app.models import User
from app.utils.security import validate_csrf


auth_bp = Blueprint("auth", __name__)

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{3,30}$")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ALLOWED_SELF_ROLE = "customer"


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Handles user registration logic and form rendering."""
    if request.method == "POST":
        if not validate_csrf():
            flash("Invalid CSRF token. Please try again.", "danger")
            return redirect(url_for("auth.register"))

        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not USERNAME_PATTERN.fullmatch(username):
            flash("Username must be 3-30 characters and contain only letters, numbers, or underscores.", "danger")
            return render_template("auth/register.html", form_data={"username": username, "email": email})

        if not EMAIL_PATTERN.fullmatch(email) or len(email) > 120:
            flash("Please provide a valid email address.", "danger")
            return render_template("auth/register.html", form_data={"username": username, "email": request.form.get("email", "")})

        if len(password) < 8:
            flash("Password must be at least 8 characters long.", "danger")
            return render_template("auth/register.html", form_data={"username": username, "email": email})

        # Check if the desired username or email is already taken
        existing_user = User.query.filter((User.username == username) | (User.email == email)).first()
        if existing_user:
            flash("That username or email is already registered.", "danger")
            return render_template("auth/register.html", form_data={"username": username, "email": email})

        # Hash the password securely using bcrypt with a generated salt before saving
        password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        user = User(username=username, email=email, password=password_hash, role=ALLOWED_SELF_ROLE)
        db.session.add(user)
        db.session.commit()

        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form_data={})


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Handles user login logic, authentication and session management."""
    if request.method == "POST":
        if not validate_csrf():
            flash("Invalid CSRF token. Please try again.", "danger")
            return redirect(url_for("auth.login"))

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()

        # Verify the provided password against the stored bcrypt hash
        if user and bcrypt.checkpw(password.encode("utf-8"), user.password.encode("utf-8")):
            # Clear any existing session data to prevent session fixation attacks
            session.clear()
            session.permanent = True
            session["user_id"] = user.id
            session["role"] = user.role
            next_url = request.args.get("next")
            if not _is_safe_redirect_target(next_url):
                next_url = url_for("main.index")
            flash("Logged in successfully.", "success")
            return redirect(next_url)

        flash("Invalid username or password.", "danger")

    return render_template("auth/login.html")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Clears the user session to log them out."""
    if not validate_csrf():
        flash("Invalid CSRF token. Please try again.", "danger")
        return redirect(url_for("main.index"))

    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.index"))


def _is_safe_redirect_target(target):
    """Validates that a given redirect target is safe (relative URL)."""
    if not target:
        return False
    parsed = urlparse(target)
    return parsed.scheme == "" and parsed.netloc == ""
