"""Administrator dashboard, scholarship CRUD, and CSV export routes."""

import csv
import io

from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for

from config import VALID_CATEGORIES
from modules.database import (
    create_db_scholarship,
    delete_db_scholarship,
    get_admin_stats,
    get_db_scholarship_by_id,
    get_db_scholarships,
    get_history,
    update_db_scholarship,
)
from modules.scholarship import days_until_deadline, validate_scholarship_data
from modules.security import admin_required, validate_csrf_token

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/", methods=["GET"])
@admin_required
def dashboard():
    """Render the administrator dashboard with KPIs, schemes, and recent checks."""
    stats = get_admin_stats()
    schemes = get_db_scholarships(active_only=False)
    for scheme in schemes:
        scheme["days_left"] = days_until_deadline(scheme["deadline"])
    recent_checks = get_history(user_id=None)[:15]
    return render_template(
        "admin_dashboard.html",
        stats=stats,
        schemes=schemes,
        recent_checks=recent_checks,
    )


@admin_bp.route("/scholarships/new", methods=["GET", "POST"])
@admin_required
def create_scholarship():
    """Create a new scholarship scheme."""
    if request.method == "POST":
        validate_csrf_token()
        payload, errors = validate_scholarship_data(
            name=request.form.get("name"),
            provider=request.form.get("provider"),
            description=request.form.get("description"),
            min_marks_raw=request.form.get("min_marks"),
            max_income_raw=request.form.get("max_income"),
            amount_raw=request.form.get("amount"),
            deadline_raw=request.form.get("deadline"),
            categories_list=request.form.getlist("categories"),
            states_raw=request.form.get("states"),
            is_active=request.form.get("is_active") == "on",
        )
        if errors:
            for error in errors:
                flash(error, "danger")
            return render_template(
                "admin_scholarship_form.html",
                mode="create",
                categories=VALID_CATEGORIES,
                form_data=request.form,
                selected_categories=request.form.getlist("categories"),
            )

        create_db_scholarship(payload)
        flash(f"Scholarship '{payload['name']}' created successfully.", "success")
        return redirect(url_for("admin.dashboard"))

    return render_template(
        "admin_scholarship_form.html",
        mode="create",
        categories=VALID_CATEGORIES,
        form_data={"is_active": "on", "states": "All"},
        selected_categories=list(VALID_CATEGORIES),
    )


@admin_bp.route("/scholarships/<int:scholarship_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_scholarship(scholarship_id):
    """Edit an existing scholarship scheme."""
    scheme = get_db_scholarship_by_id(scholarship_id)
    if scheme is None:
        abort(404, description="Scholarship scheme not found.")

    if request.method == "POST":
        validate_csrf_token()
        payload, errors = validate_scholarship_data(
            name=request.form.get("name"),
            provider=request.form.get("provider"),
            description=request.form.get("description"),
            min_marks_raw=request.form.get("min_marks"),
            max_income_raw=request.form.get("max_income"),
            amount_raw=request.form.get("amount"),
            deadline_raw=request.form.get("deadline"),
            categories_list=request.form.getlist("categories"),
            states_raw=request.form.get("states"),
            is_active=request.form.get("is_active") == "on",
        )
        if errors:
            for error in errors:
                flash(error, "danger")
            return render_template(
                "admin_scholarship_form.html",
                mode="edit",
                scheme_id=scholarship_id,
                categories=VALID_CATEGORIES,
                form_data=request.form,
                selected_categories=request.form.getlist("categories"),
            )

        update_db_scholarship(scholarship_id, payload)
        flash(f"Scholarship '{payload['name']}' updated successfully.", "success")
        return redirect(url_for("admin.dashboard"))

    form_data = {
        "name": scheme["name"],
        "provider": scheme["provider"],
        "description": scheme["description"],
        "min_marks": scheme["min_marks"],
        "max_income": scheme["max_income"],
        "amount": scheme["amount"],
        "deadline": scheme["deadline"],
        "states": ", ".join(scheme["states"]),
        "is_active": "on" if scheme["is_active"] else "",
    }
    return render_template(
        "admin_scholarship_form.html",
        mode="edit",
        scheme_id=scholarship_id,
        categories=VALID_CATEGORIES,
        form_data=form_data,
        selected_categories=scheme["categories"],
    )


@admin_bp.route("/scholarships/<int:scholarship_id>/toggle", methods=["POST"])
@admin_required
def toggle_scholarship(scholarship_id):
    """Activate or pause a scholarship scheme."""
    validate_csrf_token()
    scheme = get_db_scholarship_by_id(scholarship_id)
    if scheme is None:
        abort(404, description="Scholarship scheme not found.")

    scheme["is_active"] = not scheme["is_active"]
    update_db_scholarship(scholarship_id, scheme)
    state_label = "activated" if scheme["is_active"] else "paused"
    flash(f"Scholarship '{scheme['name']}' has been {state_label}.", "info")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/scholarships/<int:scholarship_id>/delete", methods=["POST"])
@admin_required
def delete_scholarship(scholarship_id):
    """Delete a scholarship scheme."""
    validate_csrf_token()
    scheme = get_db_scholarship_by_id(scholarship_id)
    if scheme is None:
        abort(404, description="Scholarship scheme not found.")

    delete_db_scholarship(scholarship_id)
    flash(f"Scholarship '{scheme['name']}' deleted.", "info")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/export/history.csv", methods=["GET"])
@admin_required
def export_history_csv():
    """Export all eligibility check history as a CSV file."""
    rows = get_history(user_id=None)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Check ID",
            "Student Name",
            "Marks (%)",
            "Income (INR)",
            "Category",
            "State",
            "Matched Scholarship",
            "Amount (INR)",
            "Deadline",
            "Checked At",
        ]
    )
    for row in rows:
        writer.writerow(
            [
                row["student_id"],
                row["name"],
                row["marks"],
                row["income"],
                row["category"],
                row["state"],
                row["scholarship_name"] or "No match",
                row["amount"] if row["amount"] is not None else "",
                row["deadline"] or "",
                row["checked_at"] or "",
            ]
        )

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=scholarship_history.csv"},
    )
