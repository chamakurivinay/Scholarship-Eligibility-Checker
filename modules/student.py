"""Student input validation (shared) and interactive CLI registration."""

from config import VALID_CATEGORIES


def normalize_category(raw_category):
    """Match a category string case-insensitively to canonical VALID_CATEGORIES."""
    cleaned = raw_category.strip().casefold()
    for category in VALID_CATEGORIES:
        if cleaned == category.casefold():
            return category
    return None


def validate_student_data(name, marks_raw, income_raw, category_raw, state):
    """Validate and normalize student fields; return (student_dict, error_list)."""
    errors = []

    clean_name = " ".join(str(name or "").split())
    if not clean_name:
        errors.append("Please enter the student's name.")

    marks = None
    try:
        marks = float(marks_raw)
        if not (0 <= marks <= 100):
            errors.append("Academic marks must be between 0% and 100%.")
    except (TypeError, ValueError):
        errors.append("Please enter a valid number for academic marks.")

    income = None
    try:
        income = float(income_raw)
        if income < 0:
            errors.append("Annual family income cannot be negative.")
    except (TypeError, ValueError):
        errors.append("Please enter a valid number for annual family income.")

    category = normalize_category(str(category_raw or ""))
    if category is None:
        errors.append(
            f"Please choose a valid category ({', '.join(VALID_CATEGORIES)})."
        )

    clean_state = " ".join(str(state or "").split())
    if not clean_state:
        errors.append("Please enter your state.")

    if errors:
        return None, errors

    return {
        "name": clean_name,
        "marks": round(marks, 2),
        "income": round(income, 2),
        "category": category,
        "state": clean_state,
    }, []


def get_student_details():
    """Prompt the user in the terminal and return a validated student dictionary."""
    print("\n========== STUDENT DETAILS ==========")

    while True:
        name = " ".join(input("Enter student name: ").split())
        if name:
            break
        print("Name cannot be empty. Please try again.")

    while True:
        try:
            marks = float(input("Enter academic percentage (0-100): ").strip())
            if 0 <= marks <= 100:
                break
            print("Marks must be between 0 and 100.")
        except ValueError:
            print("Please enter a valid numeric percentage (e.g., 85 or 78.5).")

    while True:
        try:
            income = float(input("Enter annual family income (Rs.): ").strip())
            if income >= 0:
                break
            print("Income cannot be negative.")
        except ValueError:
            print("Please enter a valid numeric income (e.g., 150000).")

    print("Available Categories:", ", ".join(VALID_CATEGORIES))
    while True:
        raw_category = input("Enter category: ")
        category = normalize_category(raw_category)
        if category is not None:
            break
        print(f"Please choose one of: {', '.join(VALID_CATEGORIES)}.")

    while True:
        state = " ".join(input("Enter your state: ").split())
        if state:
            break
        print("State cannot be empty. Please try again.")

    return {
        "name": name,
        "marks": round(marks, 2),
        "income": round(income, 2),
        "category": category,
        "state": state,
    }
