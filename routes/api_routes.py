"""JSON REST API endpoints for programmatic eligibility checks and scheme lookup."""

from flask import Blueprint, jsonify, request

from modules.database import get_db_scholarships
from modules.eligibility import check_eligibility, get_ineligible_details
from modules.scholarship import search_scholarships, sort_by_amount, sort_by_deadline
from modules.student import validate_student_data

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/health", methods=["GET"])
def health():
    """Return service health metadata."""
    return jsonify({"status": "ok", "service": "scholarship-eligibility-checker"})


@api_bp.route("/scholarships", methods=["GET"])
def list_scholarships():
    """Return active scholarships with optional keyword filter and sort order."""
    keyword = request.args.get("keyword", "").strip()
    sort_by = request.args.get("sort", "high")

    items = search_scholarships(get_db_scholarships(active_only=True), keyword)
    if sort_by == "low":
        items = sort_by_amount(items, order="low")
    elif sort_by == "deadline":
        items = sort_by_deadline(items, earliest_first=True)
    else:
        items = sort_by_amount(items, order="high")

    return jsonify({"count": len(items), "scholarships": items})


@api_bp.route("/check", methods=["POST"])
def api_check_eligibility():
    """Evaluate student eligibility from a JSON payload."""
    payload = request.get_json(silent=True) or {}
    student, errors = validate_student_data(
        name=payload.get("name"),
        marks_raw=payload.get("marks"),
        income_raw=payload.get("income"),
        category_raw=payload.get("category"),
        state=payload.get("state"),
    )
    if errors:
        return jsonify({"errors": errors}), 400

    schemes = get_db_scholarships(active_only=True)
    eligible = check_eligibility(student, schemes)
    unmatched = get_ineligible_details(student, schemes)

    return jsonify(
        {
            "student": student,
            "eligible_count": len(eligible),
            "total_amount": sum(s["amount"] for s in eligible),
            "eligible": eligible,
            "unmatched": [
                {
                    "id": item["scholarship"]["id"],
                    "name": item["scholarship"]["name"],
                    "reasons": item["reasons"],
                }
                for item in unmatched
            ],
        }
    )
