"""Comprehensive test suite for core modules, CLI, auth, admin CRUD, and API."""

import io
import os
import re
import shutil
import tempfile
import unittest
from datetime import date
from unittest.mock import patch

import config
import main as cli_app
from app import create_app
from config import TestingConfig
from modules import database
from modules.eligibility import check_eligibility, get_ineligible_details
from modules.scholarship import (
    get_scholarships,
    search_scholarships,
    sort_by_amount,
    sort_by_deadline,
)
from modules.student import validate_student_data


def _extract_csrf(html_bytes):
    """Extract the hidden CSRF token value from rendered HTML."""
    match = re.search(rb'name="csrf_token"\s+value="([^"]+)"', html_bytes)
    return match.group(1).decode("utf-8") if match else ""


class TestEligibilityAndModules(unittest.TestCase):
    def setUp(self):
        self.scholarships = get_scholarships()
        self.ref_date = date(2026, 12, 7)

    def test_vinay_matches_three_scholarships(self):
        student, errors = validate_student_data("Vinay", "85", "150000", "general", "Telangana")
        self.assertEqual(errors, [])
        self.assertEqual(student["category"], "General")

        eligible = check_eligibility(student, self.scholarships, reference_date=self.ref_date)
        names = [s["name"] for s in eligible]
        self.assertEqual(
            names,
            [
                "Academic Excellence Scholarship",
                "Merit Scholarship",
                "Low Income Student Scholarship",
            ],
        )
        self.assertEqual(sum(s["amount"] for s in eligible), 60000)

        unmatched = get_ineligible_details(student, self.scholarships, reference_date=self.ref_date)
        self.assertEqual(len(unmatched), 1)
        self.assertEqual(unmatched[0]["scholarship"]["name"], "Financial Support Scholarship")

    def test_low_marks_no_match(self):
        student, errors = validate_student_data("Asha", 40, 100000, "SC", "Telangana")
        self.assertEqual(errors, [])
        eligible = check_eligibility(student, self.scholarships, reference_date=self.ref_date)
        self.assertEqual(eligible, [])

    def test_high_income_no_match(self):
        student, errors = validate_student_data("Rohan", 90, 600000, "General", "Telangana")
        self.assertEqual(errors, [])
        eligible = check_eligibility(student, self.scholarships, reference_date=self.ref_date)
        self.assertEqual(eligible, [])

    def test_expired_deadline_excluded(self):
        student, _ = validate_student_data("Vinay", 85, 150000, "General", "Telangana")
        future_date = date(2028, 1, 1)
        eligible = check_eligibility(student, self.scholarships, reference_date=future_date)
        self.assertEqual(eligible, [])

    def test_validation_rejects_invalid_inputs(self):
        student, errors = validate_student_data("", 105, -50, "InvalidCat", "")
        self.assertIsNone(student)
        self.assertEqual(len(errors), 5)

    def test_search_and_sort(self):
        matches = search_scholarships(self.scholarships, "Merit")
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["name"], "Merit Scholarship")

        low_first = sort_by_amount(self.scholarships, order="low")
        self.assertEqual(low_first[0]["amount"], 10000)

        earliest = sort_by_deadline(self.scholarships, earliest_first=True)
        self.assertEqual(earliest[0]["deadline"], "2027-03-31")


class TestProfessionalWebApp(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_db = os.path.join(self.temp_dir.name, "test_scholarship.db")
        self.db_patch = patch.object(database, "DATABASE_PATH", self.temp_db)
        self.cfg_patch = patch.object(config, "DATABASE_PATH", self.temp_db)
        self.db_patch.start()
        self.cfg_patch.start()

        self.app = create_app(TestingConfig)
        self.client = self.app.test_client()

    def tearDown(self):
        self.db_patch.stop()
        self.cfg_patch.stop()
        self.temp_dir.cleanup()

    def _get_csrf_for(self, path="/"):
        resp = self.client.get(path)
        return _extract_csrf(resp.data)

    def test_csrf_required_on_post(self):
        resp = self.client.post(
            "/check",
            data={
                "name": "Vinay",
                "marks": "85",
                "income": "150000",
                "category": "General",
                "state": "Telangana",
            },
        )
        self.assertEqual(resp.status_code, 403)

    def test_guest_check_report_and_history_flow(self):
        csrf = self._get_csrf_for("/")
        check_resp = self.client.post(
            "/check",
            data={
                "csrf_token": csrf,
                "name": "Vinay",
                "marks": "85",
                "income": "150000",
                "category": "General",
                "state": "Telangana",
            },
        )
        self.assertEqual(check_resp.status_code, 200)
        self.assertIn(b"Academic Excellence Scholarship", check_resp.data)
        self.assertIn(b"Why Other Schemes Didn't Match", check_resp.data)

        report_resp = self.client.get("/report/1")
        self.assertEqual(report_resp.status_code, 200)
        self.assertIn(b"Scholarship Eligibility Report", report_resp.data)

        download_resp = self.client.get("/report/1/download")
        self.assertEqual(download_resp.status_code, 200)
        self.assertIn(b"SCHOLARSHIP ELIGIBILITY REPORT", download_resp.data)

        history_resp = self.client.get("/history")
        self.assertEqual(history_resp.status_code, 200)
        self.assertIn(b"Vinay", history_resp.data)

        clear_csrf = self._get_csrf_for("/history")
        clear_resp = self.client.post(
            "/history/clear",
            data={"csrf_token": clear_csrf},
            follow_redirects=True,
        )
        self.assertEqual(clear_resp.status_code, 200)
        self.assertIn(b"No history recorded yet", clear_resp.data)

    def test_student_registration_bookmark_and_privacy(self):
        reg_csrf = self._get_csrf_for("/auth/register")
        reg_resp = self.client.post(
            "/auth/register",
            data={
                "csrf_token": reg_csrf,
                "full_name": "Ananya Rao",
                "email": "ananya@example.com",
                "password": "password123",
                "confirm_password": "password123",
            },
            follow_redirects=True,
        )
        self.assertEqual(reg_resp.status_code, 200)
        self.assertIn(b"Welcome, Ananya Rao", reg_resp.data)

        # Student cannot access admin panel
        admin_resp = self.client.get("/admin/")
        self.assertEqual(admin_resp.status_code, 403)

        # Bookmark a scholarship and update its status
        dash_csrf = self._get_csrf_for("/search")
        bm_resp = self.client.post(
            "/bookmarks/1",
            data={
                "csrf_token": dash_csrf,
                "status": "Applied",
                "next": "/dashboard",
            },
            follow_redirects=True,
        )
        self.assertEqual(bm_resp.status_code, 200)
        self.assertIn(b"Merit Scholarship", bm_resp.data)

        # Student runs a personal eligibility check -> guest should NOT see it
        check_csrf = self._get_csrf_for("/")
        self.client.post(
            "/check",
            data={
                "csrf_token": check_csrf,
                "name": "Ananya Rao",
                "marks": "88",
                "income": "120000",
                "category": "General",
                "state": "Telangana",
            },
        )
        logout_csrf = self._get_csrf_for("/dashboard")
        self.client.post("/auth/logout", data={"csrf_token": logout_csrf})

        guest_history = self.client.get("/history")
        self.assertNotIn(b"Ananya Rao", guest_history.data)

        private_report = self.client.get("/report/1")
        self.assertEqual(private_report.status_code, 403)

    def test_admin_login_crud_and_csv_export(self):
        login_csrf = self._get_csrf_for("/auth/login")
        login_resp = self.client.post(
            "/auth/login",
            data={
                "csrf_token": login_csrf,
                "email": config.DEFAULT_ADMIN_EMAIL,
                "password": config.DEFAULT_ADMIN_PASSWORD,
            },
            follow_redirects=True,
        )
        self.assertEqual(login_resp.status_code, 200)
        self.assertIn(b"Administrator Dashboard", login_resp.data)

        create_csrf = self._get_csrf_for("/admin/scholarships/new")
        create_resp = self.client.post(
            "/admin/scholarships/new",
            data={
                "csrf_token": create_csrf,
                "name": "STEM Innovation Grant",
                "provider": "Tech Foundation",
                "description": "For engineering undergraduates.",
                "min_marks": "80",
                "max_income": "400000",
                "amount": "50000",
                "deadline": "2027-08-15",
                "states": "All",
                "categories": ["General", "OBC"],
                "is_active": "on",
            },
            follow_redirects=True,
        )
        self.assertEqual(create_resp.status_code, 200)
        self.assertIn(b"STEM Innovation Grant", create_resp.data)

        # Toggle scheme inactive, then verify API /api/scholarships excludes paused scheme
        toggle_csrf = self._get_csrf_for("/admin/")
        self.client.post("/admin/scholarships/5/toggle", data={"csrf_token": toggle_csrf})
        api_list = self.client.get("/api/scholarships").get_json()
        names = [s["name"] for s in api_list["scholarships"]]
        self.assertNotIn("STEM Innovation Grant", names)

        # Export CSV
        csv_resp = self.client.get("/admin/export/history.csv")
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn(b"Check ID,Student Name", csv_resp.data)

    def test_json_api_endpoints(self):
        health = self.client.get("/api/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.get_json()["status"], "ok")

        bad_check = self.client.post("/api/check", json={"name": "", "marks": 120})
        self.assertEqual(bad_check.status_code, 400)

        ok_check = self.client.post(
            "/api/check",
            json={
                "name": "Vinay",
                "marks": 85,
                "income": 150000,
                "category": "General",
                "state": "Telangana",
            },
        )
        self.assertEqual(ok_check.status_code, 200)
        payload = ok_check.get_json()
        self.assertEqual(payload["eligible_count"], 3)
        self.assertEqual(payload["total_amount"], 60000)


class TestCliApplication(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        shutil.copy(config.SCHOLARSHIP_FILE, os.path.join(self.temp_dir.name, "scholarships.json"))
        with open(os.path.join(self.temp_dir.name, "students.json"), "w", encoding="utf-8") as f:
            f.write("[]")
        with open(os.path.join(self.temp_dir.name, "results.json"), "w", encoding="utf-8") as f:
            f.write("[]")
        self.data_patch = patch.object(database, "DATA_DIR", self.temp_dir.name)
        self.data_patch.start()

    def tearDown(self):
        self.data_patch.stop()
        self.temp_dir.cleanup()

    def test_cli_check_search_history_exit(self):
        simulated_inputs = "\n".join(
            [
                "1",
                "Vinay",
                "85",
                "150000",
                "General",
                "Telangana",
                "1",
                "y",
                "2",
                "Merit",
                "1",
                "3",
                "4",
            ]
        )
        stdout = io.StringIO()
        with patch("sys.stdin", io.StringIO(simulated_inputs + "\n")), patch("sys.stdout", stdout):
            cli_app.main()

        output = stdout.getvalue()
        self.assertIn("Great news, Vinay! You qualify for 3 scholarship(s).", output)
        self.assertIn("Academic Excellence Scholarship", output)
        self.assertIn("Combined listed scholarship amounts: Rs. 60,000", output)
        self.assertIn("OTHER SCHEMES (NOT ELIGIBLE)", output)
        self.assertIn("PREVIOUS ELIGIBILITY CHECKS", output)
        self.assertIn("Thank you for using Scholarship Eligibility Checker.", output)


if __name__ == "__main__":
    unittest.main()
