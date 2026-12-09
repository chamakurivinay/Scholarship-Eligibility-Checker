"""CLI persistence for student profiles and eligibility check history (JSON)."""

from datetime import datetime

from modules.database import get_results, get_students, save_data


def save_student(student):
    """Append a student record to data/students.json."""
    students = get_students()
    entry = dict(student)
    entry["saved_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    students.append(entry)
    save_data("students.json", students)


def save_result(student, scholarships):
    """Append an eligibility check record to data/results.json."""
    results = get_results()
    record = {
        "student_name": student["name"],
        "marks": student["marks"],
        "income": student["income"],
        "category": student["category"],
        "state": student["state"],
        "check_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "eligible_count": len(scholarships),
        "total_amount": sum(s["amount"] for s in scholarships),
        "eligible_scholarships": [
            {
                "name": s["name"],
                "amount": s["amount"],
                "deadline": s["deadline"],
            }
            for s in scholarships
        ],
    }
    results.append(record)
    save_data("results.json", results)


def view_history():
    """Display previous CLI eligibility checks from data/results.json."""
    results = get_results()
    print("\n========== PREVIOUS ELIGIBILITY CHECKS ==========")
    if not results:
        print("No previous eligibility checks found yet.")
        return

    for index, record in enumerate(reversed(results), start=1):
        print(
            f"\nCheck #{index} | {record.get('check_date', '-')}"
        )
        print(
            f"  Student : {record.get('student_name', '-')} "
            f"({record.get('category', '-')}, {record.get('state', '-')})"
        )
        print(
            f"  Profile : {record.get('marks', '-')}% marks | "
            f"Income Rs. {record.get('income', 0):,.0f}"
        )
        matched = record.get("eligible_scholarships", [])
        if matched:
            names = ", ".join(
                f"{item['name']} (Rs. {item['amount']:,})" for item in matched
            )
            print(f"  Matched : {names}")
            print(f"  Total   : Rs. {record.get('total_amount', 0):,}")
        else:
            print("  Matched : None")
