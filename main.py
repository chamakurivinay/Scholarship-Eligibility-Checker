"""Main CLI entry point for the Scholarship Eligibility Checker."""

from modules.database import get_scholarships
from modules.eligibility import check_eligibility, get_ineligible_details
from modules.records import save_result, save_student, view_history
from modules.scholarships import display_ineligible_feedback, display_scholarships
from modules.search import search_scholarship, sort_by_amount, sort_by_deadline
from modules.student import get_student_details


def handle_eligibility_check(scholarships):
    """Run an interactive student eligibility check and save the outcome."""
    student = get_student_details()
    eligible = check_eligibility(student, scholarships)

    if eligible:
        print(f"\nGreat news, {student['name']}! You qualify for {len(eligible)} scholarship(s).")
        print("Sort results by: 1. Highest Amount (default)  2. Lowest Amount  3. Earliest Deadline")
        sort_choice = input("Choose sort option (1-3, press Enter for 1): ").strip()
        if sort_choice == "2":
            eligible = sort_by_amount(eligible, order="low")
        elif sort_choice == "3":
            eligible = sort_by_deadline(eligible, earliest_first=True)
        display_scholarships(eligible, title="ELIGIBLE SCHOLARSHIPS", show_total_amount=True)
    else:
        print(f"\nSorry, {student['name']}, no scholarships matched all your criteria right now.")

    unmatched = get_ineligible_details(student, scholarships)
    if unmatched:
        show_reasons = input("\nWould you like to see why other scholarships didn't match? (y/n): ").strip().lower()
        if show_reasons in ("y", "yes"):
            display_ineligible_feedback(unmatched)

    save_student(student)
    save_result(student, eligible)
    print("\nYour student details and eligibility check have been saved successfully!")


def handle_search(scholarships):
    """Search or browse all available scholarships."""
    print("\n========== SEARCH & BROWSE SCHOLARSHIPS ==========")
    keyword = input("Enter scholarship keyword (or press Enter to view all): ").strip()
    matches = search_scholarship(scholarships, keyword)

    if matches:
        print("Sort by: 1. Highest Amount  2. Lowest Amount  3. Earliest Deadline")
        sort_choice = input("Choose sort option (1-3, press Enter for 1): ").strip()
        if sort_choice == "2":
            matches = sort_by_amount(matches, order="low")
        elif sort_choice == "3":
            matches = sort_by_deadline(matches, earliest_first=True)
        else:
            matches = sort_by_amount(matches, order="high")

    title = f"SEARCH RESULTS FOR '{keyword}'" if keyword else "ALL AVAILABLE SCHOLARSHIPS"
    display_scholarships(matches, title=title, show_total_amount=False)


def main():
    """Run the interactive terminal menu."""
    scholarships = get_scholarships()
    if not scholarships:
        print("Scholarship database is empty or missing (data/scholarships.json).")
        return

    while True:
        print("\n==================================================")
        print("         SCHOLARSHIP ELIGIBILITY CHECKER          ")
        print("==================================================")
        print("1. Register Student and Check Eligibility")
        print("2. Search & Browse Scholarships")
        print("3. View Previous Eligibility History")
        print("4. Exit")

        choice = input("Enter your choice (1-4): ").strip()

        if choice == "1":
            handle_eligibility_check(scholarships)
        elif choice == "2":
            handle_search(scholarships)
        elif choice == "3":
            view_history()
        elif choice == "4":
            print("\nThank you for using Scholarship Eligibility Checker. Best of luck with your studies!")
            break
        else:
            print("Invalid choice. Please enter a number from 1 to 4.")


if __name__ == "__main__":
    main()
