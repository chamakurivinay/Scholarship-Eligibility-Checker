"""Authentication, password hashing, CSRF protection, and access-control helpers."""

import hmac
import secrets
from functools import wraps

from flask import abort, current_app, flash, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from modules.database import get_user_by_id


def hash_password(password):
    """Hash a plaintext password using Werkzeug's PBKDF2/scrypt helper."""
    return generate_password_hash(password)


def verify_password(password_hash, password):
    """Verify a plaintext password against a stored hash."""
    return check_password_hash(password_hash, password)


def generate_csrf_token():
    """Return the per-session CSRF token, creating one if absent."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def validate_csrf_token():
    """Validate the submitted CSRF token on state-changing form requests."""
    if not current_app.config.get("CSRF_ENABLED", True):
        return True
    expected = session.get("_csrf_token", "")
    submitted = request.form.get("csrf_token", "") or request.headers.get("X-CSRF-Token", "")
    if not expected or not submitted or not hmac.compare_digest(expected, submitted):
        abort(403, description="Invalid or missing CSRF token. Please refresh and try again.")
    return True


def get_current_user():
    """Return the currently logged-in user dictionary, or None."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    user = get_user_by_id(user_id)
    if user is None:
        session.clear()
        return None
    return user


def login_user(user):
    """Store authenticated user metadata in the Flask session."""
    csrf_token = session.get("_csrf_token")
    session.clear()
    if csrf_token:
        session["_csrf_token"] = csrf_token
    session["user_id"] = user["id"]
    session["user_role"] = user["role"]
    session["user_name"] = user["full_name"]


def logout_user():
    """Clear the authenticated user session."""
    session.pop("user_id", None)
    session.pop("user_role", None)
    session.pop("user_name", None)


def login_required(view_func):
    """Require an authenticated user for a route."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if get_current_user() is None:
            flash("Please sign in to access that page.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped


def admin_required(view_func):
    """Require an authenticated administrator for a route."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        user = get_current_user()
        if user is None:
            flash("Please sign in with an administrator account.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        if user["role"] != "admin":
            abort(403, description="Administrator access is required for this section.")
        return view_func(*args, **kwargs)

    return wrapped
