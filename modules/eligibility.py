"""Core eligibility evaluation rules and human-friendly gap explanations."""

from datetime import date

from modules.scholarship import days_until_deadline, sort_by_amount


def evaluate_scholarship(student, scholarship, reference_date=None):
    """Evaluate a student against one scholarship and return eligibility plus reasons."""
    today = reference_date or date.today()
    days_left = days_until_deadline(scholarship["deadline"], reference_date=today)
    reasons = []

    if not scholarship.get("is_active", True):
        reasons.append("This scholarship scheme is currently paused by the administrator.")

    if student["marks"] < scholarship["min_marks"]:
        reasons.append(
            f"Requires at least {scholarship['min_marks']}% marks "
            f"(your marks: {student['marks']:g}%)."
        )

    if student["income"] > scholarship["max_income"]:
        reasons.append(
            f"Family income must be ₹{scholarship['max_income']:,.0f} or less "
            f"(entered: ₹{student['income']:,.0f})."
        )

    allowed_categories = [c.casefold() for c in scholarship["categories"]]
    if student["category"].casefold() not in allowed_categories:
        reasons.append(
            f"Open to {', '.join(scholarship['categories'])} categories "
            f"(selected: {student['category']})."
        )

    allowed_states = [s.casefold() for s in scholarship["states"]]
    if "all" not in allowed_states and student["state"].strip().casefold() not in allowed_states:
        reasons.append(
            f"Available only in {', '.join(scholarship['states'])} "
            f"(your state: {student['state']})."
        )

    if days_left < 0:
        reasons.append(
            f"Application deadline ({scholarship['deadline']}) has already passed."
        )

    return {
        "eligible": len(reasons) == 0,
        "reasons": reasons,
        "days_left": days_left,
    }


def check_eligibility(student, scholarships, reference_date=None):
    """Return eligible scholarships sorted from highest to lowest award amount."""
    eligible = []
    for scholarship in scholarships:
        assessment = evaluate_scholarship(student, scholarship, reference_date=reference_date)
        if assessment["eligible"]:
            enriched = dict(scholarship)
            enriched["days_left"] = assessment["days_left"]
            eligible.append(enriched)

    return sort_by_amount(eligible, order="high")


def get_ineligible_details(student, scholarships, reference_date=None):
    """Return unmatched scholarships paired with clear reasons why they did not match."""
    unmatched = []
    for scholarship in scholarships:
        assessment = evaluate_scholarship(student, scholarship, reference_date=reference_date)
        if not assessment["eligible"]:
            unmatched.append(
                {
                    "scholarship": scholarship,
                    "reasons": assessment["reasons"],
                    "days_left": assessment["days_left"],
                }
            )
    return unmatched
