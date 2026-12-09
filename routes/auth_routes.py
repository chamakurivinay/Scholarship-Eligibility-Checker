"""Authentication routes (login, register, logout)."""

import re

from flask import Blueprint, flash, redirect, render_template, request, url_for

from config import (
    DEFAULT_ADMIN_EMAIL,
    DEFAULT_ADMIN_PASSWORD,
    DEFAULT_STUDENT_EMAIL,
    DEFAULT_STUDENT_PASSWORD,
)
from modules.database import create_user, get_user_by_email
from modules.security import (
    get_current_user,
    hash_password,
    login_user,
    logout_user,
    validate_csrf_token,
    verify_password,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate a student or administrator."""
    if get_current_user() is not None:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        validate_csrf_token()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = get_user_by_email(email)
        if user is None or not verify_password(user["password_hash"], password):
            flash("Invalid email or password. Please check your credentials.", "danger")
            return render_template(
                "login.html",
                email=email,
                demo_student=(DEFAULT_STUDENT_EMAIL, DEFAULT_STUDENT_PASSWORD),
                demo_admin=(DEFAULT_ADMIN_EMAIL, DEFAULT_ADMIN_PASSWORD),
            )

        login_user(user)
        flash(f"Welcome back, {user['full_name']}!", "success")

        next_url = request.args.get("next", "")
        if next_url.startswith("/"):
            return redirect(next_url)
        if user["role"] == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("main.dashboard"))

    return render_template(
        "login.html",
        email="",
        demo_student=(DEFAULT_STUDENT_EMAIL, DEFAULT_STUDENT_PASSWORD),
        demo_admin=(DEFAULT_ADMIN_EMAIL, DEFAULT_ADMIN_PASSWORD),
    )


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new student account."""
    if get_current_user() is not None:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        validate_csrf_token()
        full_name = " ".join(request.form.get("full_name", "").split())
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        errors = []
        if len(full_name) < 2:
            errors.append("Please enter your full name (at least 2 characters).")
        if not EMAIL_PATTERN.match(email):
            errors.append("Please enter a valid email address.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters long.")
        if password != confirm_password:
            errors.append("Passwords do not match.")
        if not errors and get_user_by_email(email) is not None:
            errors.append("An account with this email already exists.")

        if errors:
            for error in errors:
                flash(error, "danger")
            return render_template("register.html", full_name=full_name, email=email)

        user = create_user(full_name, email, hash_password(password), role="student")
        login_user(user)
        flash("Account created successfully! Welcome to Scholarship Eligibility Checker.", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("register.html", full_name="", email="")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Sign out the current user."""
    validate_csrf_token()
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("main.index"))
