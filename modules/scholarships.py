"""Terminal formatting and display helpers for scholarship results."""

from modules.scholarship import days_until_deadline


def display_scholarships(scholarships, title="SCHOLARSHIP RESULTS", show_total_amount=True):
    """Print scholarship details cleanly in the terminal."""
    print(f"\n========== {title} ==========")
    if not scholarships:
        print("No matching scholarships found for the given criteria.")
        return

    for index, scholarship in enumerate(scholarships, start=1):
        days_left = scholarship.get("days_left")
        if days_left is None:
            days_left = days_until_deadline(scholarship["deadline"])

        if days_left > 0:
            deadline_note = f"{scholarship['deadline']} ({days_left} days left)"
        elif days_left == 0:
            deadline_note = f"{scholarship['deadline']} (Closes today!)"
        else:
            deadline_note = f"{scholarship['deadline']} (Expired)"

        print(f"\nScholarship {index}: {scholarship['name']}")
        if scholarship.get("description"):
            print(f"  About         : {scholarship['description']}")
        print(f"  Amount        : Rs. {scholarship['amount']:,}")
        print(f"  Minimum Marks : {scholarship['min_marks']}%")
        print(f"  Max Income    : Rs. {scholarship['max_income']:,}")
        print(f"  Categories    : {', '.join(scholarship['categories'])}")
        print(f"  States        : {', '.join(scholarship['states'])}")
        print(f"  Deadline      : {deadline_note}")

    print(f"\nTotal scholarships shown: {len(scholarships)}")
    if show_total_amount:
        total_amount = sum(s["amount"] for s in scholarships)
        print(f"Combined listed scholarship amounts: Rs. {total_amount:,}")


def display_ineligible_feedback(unmatched):
    """Print helpful feedback explaining why other schemes did not match."""
    if not unmatched:
        return

    print("\n---------- OTHER SCHEMES (NOT ELIGIBLE) ----------")
    for item in unmatched:
        scholarship = item["scholarship"]
        print(f"- {scholarship['name']} (Rs. {scholarship['amount']:,}):")
        for reason in item["reasons"]:
            print(f"    * {reason}")
