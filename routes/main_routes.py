"""Main student and public web routes."""

from datetime import datetime

from flask import (
    Blueprint,
    Response,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from config import BOOKMARK_STATUSES, VALID_CATEGORIES
from modules.database import (
    clear_history,
    get_check_report,
    get_db_scholarship_by_id,
    get_db_scholarships,
    get_history,
    get_user_bookmark_ids,
    get_user_bookmarks,
    remove_bookmark,
    save_results,
    save_student,
    upsert_bookmark,
)
from modules.eligibility import check_eligibility, get_ineligible_details
from modules.scholarship import (
    days_until_deadline,
    search_scholarships,
    sort_by_amount,
    sort_by_deadline,
)
from modules.security import get_current_user, login_required, validate_csrf_token
from modules.student import validate_student_data

main_bp = Blueprint("main", __name__)


def _attach_deadline_info(scholarships):
    """Return copies of scholarship dicts enriched with days_left."""
    enriched = []
    for scholarship in scholarships:
        item = dict(scholarship)
        if "days_left" not in item:
            item["days_left"] = days_until_deadline(item["deadline"])
        enriched.append(item)
    return enriched


@main_bp.route("/", methods=["GET"])
def index():
    """Render the landing page with eligibility form, search, and upcoming deadlines."""
    scholarships = _attach_deadline_info(get_db_scholarships(active_only=True))
    open_schemes = [s for s in scholarships if s["days_left"] >= 0]
    upcoming = sort_by_deadline(open_schemes, earliest_first=True)[:3]
    max_award = max((s["amount"] for s in scholarships), default=0)

    return render_template(
        "index.html",
        categories=VALID_CATEGORIES,
        total_schemes=len(scholarships),
        active_schemes=len(open_schemes),
        max_award=max_award,
        upcoming=upcoming,
    )


@main_bp.route("/check", methods=["POST"])
def check():
    """Validate student input, run eligibility check, persist record, and render results."""
    validate_csrf_token()
    student, errors = validate_student_data(
        name=request.form.get("name"),
        marks_raw=request.form.get("marks"),
        income_raw=request.form.get("income"),
        category_raw=request.form.get("category"),
        state=request.form.get("state"),
    )

    if errors:
        for error in errors:
            flash(error, "danger")
        return redirect(url_for("main.index"))

    checked_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    student["checked_at"] = checked_at

    user = get_current_user()
    user_id = user["id"] if user else None

    all_scholarships = get_db_scholarships(active_only=True)
    eligible = check_eligibility(student, all_scholarships)
    unmatched = get_ineligible_details(student, all_scholarships)

    student_id = save_student(student, user_id=user_id)
    save_results(student_id, eligible, checked_at)

    bookmark_map = get_user_bookmark_ids(user["id"]) if user else {}
    total_eligible_amount = sum(s["amount"] for s in eligible)

    return render_template(
        "results.html",
        student=student,
        student_id=student_id,
        scholarships=eligible,
        unmatched=unmatched,
        total_amount=total_eligible_amount,
        keyword=None,
        sort_by="high",
        bookmark_map=bookmark_map,
    )


@main_bp.route("/search", methods=["GET"])
def search():
    """Search active scholarships by keyword or browse all schemes with sorting."""
    keyword = request.args.get("keyword", "").strip()
    sort_by = request.args.get("sort", "high")

    all_scholarships = get_db_scholarships(active_only=True)
    matches = _attach_deadline_info(search_scholarships(all_scholarships, keyword))

    if sort_by == "low":
        matches = sort_by_amount(matches, order="low")
    elif sort_by == "deadline":
        matches = sort_by_deadline(matches, earliest_first=True)
    else:
        sort_by = "high"
        matches = sort_by_amount(matches, order="high")

    user = get_current_user()
    bookmark_map = get_user_bookmark_ids(user["id"]) if user else {}

    return render_template(
        "results.html",
        student=None,
        student_id=None,
        scholarships=matches,
        unmatched=[],
        total_amount=0,
        keyword=keyword,
        sort_by=sort_by,
        bookmark_map=bookmark_map,
    )


@main_bp.route("/dashboard", methods=["GET"])
@login_required
def dashboard():
    """Render the logged-in student's personalized dashboard and deadline alerts."""
    user = get_current_user()
    if user["role"] == "admin":
        return redirect(url_for("admin.dashboard"))

    history_rows = get_history(user_id=user["id"])
    bookmarks = get_user_bookmarks(user["id"])
    for item in bookmarks:
        item["days_left"] = days_until_deadline(item["deadline"])

    active_schemes = _attach_deadline_info(get_db_scholarships(active_only=True))
    upcoming_deadlines = sort_by_deadline(
        [s for s in active_schemes if s["days_left"] >= 0],
        earliest_first=True,
    )[:4]

    unique_checks = {row["student_id"] for row in history_rows}
    matched_count = sum(1 for row in history_rows if row["scholarship_name"])

    return render_template(
        "dashboard.html",
        total_checks=len(unique_checks),
        matched_count=matched_count,
        bookmarks=bookmarks,
        bookmark_statuses=BOOKMARK_STATUSES,
        recent_history=history_rows[:8],
        upcoming_deadlines=upcoming_deadlines,
    )


@main_bp.route("/bookmarks/<int:scholarship_id>", methods=["POST"])
@login_required
def update_bookmark(scholarship_id):
    """Save, update status, or remove a student's bookmarked scholarship."""
    validate_csrf_token()
    user = get_current_user()
    scholarship = get_db_scholarship_by_id(scholarship_id)
    if scholarship is None:
        abort(404, description="Scholarship scheme not found.")

    action = request.form.get("action", "save")
    status = request.form.get("status", "Saved")
    if status not in BOOKMARK_STATUSES:
        status = "Saved"

    if action == "remove":
        remove_bookmark(user["id"], scholarship_id)
        flash(f"Removed '{scholarship['name']}' from your saved list.", "info")
    else:
        upsert_bookmark(user["id"], scholarship_id, status=status)
        flash(f"Updated '{scholarship['name']}' ({status}).", "success")

    next_url = request.form.get("next", "")
    if next_url.startswith("/"):
        return redirect(next_url)
    return redirect(url_for("main.dashboard"))


@main_bp.route("/history", methods=["GET"])
def history():
    """Display saved eligibility check history (scoped for logged-in students or guests)."""
    user = get_current_user()
    if user is None:
        records = get_history(guest_only=True)
    elif user["role"] == "admin":
        records = get_history()
    else:
        records = get_history(user_id=user["id"])

    return render_template("history.html", records=records)


@main_bp.route("/history/clear", methods=["POST"])
def clear_history_route():
    """Clear eligibility history for the current user, guest, or all for admin."""
    validate_csrf_token()
    user = get_current_user()
    if user is None:
        clear_history(guest_only=True)
    elif user["role"] == "admin":
        clear_history()
    else:
        clear_history(user_id=user["id"])

    flash("Eligibility history has been cleared.", "info")
    return redirect(url_for("main.history"))


@main_bp.route("/report/<int:student_id>", methods=["GET"])
def report(student_id):
    """Render a clean printable eligibility report for a completed check."""
    data = get_check_report(student_id)
    if data is None:
        abort(404, description="Eligibility report not found.")

    user = get_current_user()
    owner_id = data["student"].get("user_id")
    if owner_id is not None and (user is None or (user["id"] != owner_id and user["role"] != "admin")):
        abort(403, description="You do not have permission to view this report.")

    total_amount = sum(item["amount"] for item in data["matched"])
    return render_template(
        "report.html",
        student=data["student"],
        matched=data["matched"],
        total_amount=total_amount,
    )


@main_bp.route("/report/<int:student_id>/download", methods=["GET"])
def download_report(student_id):
    """Download a plain-text eligibility report summary."""
    data = get_check_report(student_id)
    if data is None:
        abort(404, description="Eligibility report not found.")

    user = get_current_user()
    owner_id = data["student"].get("user_id")
    if owner_id is not None and (user is None or (user["id"] != owner_id and user["role"] != "admin")):
        abort(403, description="You do not have permission to download this report.")

    student = data["student"]
    matched = data["matched"]
    total_amount = sum(item["amount"] for item in matched)

    lines = [
        "SCHOLARSHIP ELIGIBILITY REPORT",
        "=" * 50,
        f"Report ID     : #{student['id']}",
        f"Generated At  : {student['created_at']}",
        f"Student Name  : {student['name']}",
        f"Academic Marks: {student['marks']}%",
        f"Annual Income : Rs. {student['income']:,.0f}",
        f"Category      : {student['category']}",
        f"State         : {student['state']}",
        "",
        f"Eligible Scholarships ({len(matched)}):",
        "-" * 50,
    ]
    if matched:
        for idx, item in enumerate(matched, start=1):
            lines.append(
                f"{idx}. {item['scholarship_name']} | "
                f"Rs. {item['amount']:,.0f} | Deadline: {item['deadline']}"
            )
        lines.append("")
        lines.append(f"Combined Listed Amount: Rs. {total_amount:,.0f}")
    else:
        lines.append("No matching schemes were found for this check.")

    lines.extend(
        [
            "",
            "Note: Sample schemes are for demonstration only. Verify official portals before applying.",
        ]
    )

    filename = f"eligibility_report_{student_id}.txt"
    return Response(
        "\n".join(lines),
        mimetype="text/plain",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
