"""Scholarship loading, searching, sorting, validation, and deadline utilities."""

from datetime import date, datetime

from config import VALID_CATEGORIES
from modules.database import get_scholarships as _load_scholarships_from_json


def get_scholarships():
    """Load and return all available scholarships from the JSON database."""
    return _load_scholarships_from_json()


def parse_deadline(deadline_str):
    """Parse a YYYY-MM-DD deadline string into a date object."""
    return datetime.strptime(deadline_str, "%Y-%m-%d").date()


def days_until_deadline(deadline_str, reference_date=None):
    """Return the number of days remaining until the deadline (negative if expired)."""
    today = reference_date or date.today()
    deadline = parse_deadline(deadline_str)
    return (deadline - today).days


def sort_by_amount(scholarships, order="high"):
    """Return a copy of scholarships sorted by amount ('high' or 'low')."""
    reverse_order = order != "low"
    return sorted(
        scholarships,
        key=lambda s: s["amount"],
        reverse=reverse_order,
    )


def sort_by_deadline(scholarships, earliest_first=True):
    """Return a copy of scholarships sorted by application deadline."""
    return sorted(
        scholarships,
        key=lambda s: parse_deadline(s["deadline"]),
        reverse=not earliest_first,
    )


def search_scholarships(scholarships, keyword):
    """Filter scholarships whose name, provider, or description contains the keyword."""
    cleaned = keyword.strip().casefold()
    if not cleaned:
        return list(scholarships)

    return [
        s
        for s in scholarships
        if cleaned in s["name"].casefold()
        or cleaned in s.get("provider", "").casefold()
        or cleaned in s.get("description", "").casefold()
    ]


def validate_scholarship_data(
    name,
    provider,
    description,
    min_marks_raw,
    max_income_raw,
    amount_raw,
    deadline_raw,
    categories_list,
    states_raw,
    is_active=True,
):
    """Validate admin scholarship form fields; return (payload_dict, errors_list)."""
    errors = []

    clean_name = " ".join(str(name or "").split())
    if not clean_name:
        errors.append("Scholarship name is required.")

    clean_provider = " ".join(str(provider or "").split())
    clean_description = str(description or "").strip()

    min_marks = None
    try:
        min_marks = float(min_marks_raw)
        if not (0 <= min_marks <= 100):
            errors.append("Minimum marks must be between 0% and 100%.")
    except (TypeError, ValueError):
        errors.append("Minimum marks must be a valid number.")

    max_income = None
    try:
        max_income = float(max_income_raw)
        if max_income < 0:
            errors.append("Maximum income cannot be negative.")
    except (TypeError, ValueError):
        errors.append("Maximum income must be a valid number.")

    amount = None
    try:
        amount = float(amount_raw)
        if amount <= 0:
            errors.append("Scholarship amount must be greater than zero.")
    except (TypeError, ValueError):
        errors.append("Scholarship amount must be a valid number.")

    clean_deadline = str(deadline_raw or "").strip()
    try:
        parse_deadline(clean_deadline)
    except ValueError:
        errors.append("Application deadline must be a valid date (YYYY-MM-DD).")

    valid_set = {c.casefold(): c for c in VALID_CATEGORIES}
    cleaned_categories = [
        valid_set[c.strip().casefold()]
        for c in (categories_list or [])
        if c.strip().casefold() in valid_set
    ]
    if not cleaned_categories:
        errors.append("Select at least one eligible category.")

    cleaned_states = [
        " ".join(part.split())
        for part in str(states_raw or "").split(",")
        if part.strip()
    ]
    if not cleaned_states:
        errors.append("Enter at least one eligible state (or 'All').")

    if errors:
        return None, errors

    return {
        "name": clean_name,
        "provider": clean_provider,
        "description": clean_description,
        "min_marks": round(min_marks, 2),
        "max_income": round(max_income, 2),
        "amount": round(amount, 2),
        "deadline": clean_deadline,
        "categories": cleaned_categories,
        "states": cleaned_states,
        "is_active": bool(is_active),
    }, []
