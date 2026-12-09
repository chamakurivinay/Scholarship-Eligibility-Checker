# Scholarship Eligibility Checker

A modular, full-stack Python & Flask application that helps students discover matching scholarships based on academic marks, annual family income, category, and state—featuring role-based accounts, a student bookmark tracker, an administrator CRUD dashboard, printable/downloadable eligibility reports, and a JSON REST API.

## Architecture & Project Structure

```text
Scholarship Eligibility Checker/
├── app.py                        # Flask app factory (create_app), logging & error handlers
├── main.py                       # Standalone modular CLI application
├── config.py                     # App configuration, database paths & defaults
├── requirements.txt              # Python dependencies
├── README.md
├── routes/
│   ├── __init__.py
│   ├── main_routes.py            # Public & student routes (/, /check, /search, /dashboard, /report)
│   ├── auth_routes.py            # Authentication (/auth/login, /auth/register, /auth/logout)
│   ├── admin_routes.py           # Admin panel, scholarship CRUD & CSV export (/admin/...)
│   └── api_routes.py             # JSON REST endpoints (/api/health, /api/scholarships, /api/check)
├── modules/
│   ├── __init__.py
│   ├── database.py               # JSON (CLI) + SQLite (Web) persistence & seeding
│   ├── eligibility.py            # Eligibility engine & human-readable mismatch explanations
│   ├── scholarship.py            # Scheme loading, search, sorting, deadline & form validation
│   ├── scholarships.py           # CLI display helpers
│   ├── search.py                 # CLI search & sort wrappers
│   ├── security.py               # Password hashing, session auth, CSRF & role decorators
│   ├── student.py                # Shared input validation & CLI registration prompts
│   └── records.py                # CLI JSON history persistence
├── data/
│   ├── scholarships.json         # Seed/CLI scholarship dataset
│   ├── students.json             # CLI saved student profiles
│   └── results.json              # CLI saved eligibility logs
├── templates/
│   ├── base.html                 # Shared responsive layout (Bootstrap 5 + Bootstrap Icons)
│   ├── index.html                # Landing page, upcoming deadlines & check form
│   ├── results.html              # Matched schemes, sorting, bookmarks & gap breakdown
│   ├── dashboard.html            # Student dashboard & bookmark status tracker
│   ├── history.html              # Scoped check history
│   ├── report.html               # Printable PDF-ready eligibility report
│   ├── login.html                # Sign-in page (with demo credentials)
│   ├── register.html             # Student account registration
│   ├── admin_dashboard.html      # Admin KPIs, scheme management & CSV export
│   ├── admin_scholarship_form.html # Create / edit scholarship scheme form
│   └── error.html                # Styled 403 / 404 / 500 error page
├── static/
│   ├── css/style.css             # Custom theme + @media print rules
│   └── js/script.js              # Client-side validation & instant card sorting
├── tests/
│   └── test_project.py           # Unit, CLI, security, API & integration test suite
└── instance/
    ├── scholarship.db            # Auto-created & seeded SQLite database
    └── app.log                   # Rotating application log
```

## Key Features

- **Dual Interface**: Run as a zero-dependency terminal app (`python main.py`) or a multi-user Flask web app (`python app.py`).
- **Role-Based Authentication**: PBKDF2/scrypt password hashing (`werkzeug.security`), per-session CSRF tokens on all POST forms, and `@login_required` / `@admin_required` route guards.
- **Student Dashboard & Application Tracker**: Personal check history, deadline countdown reminders, and scholarship bookmarks with status tracking (`Saved`, `Applied`, `Awarded`).
- **Administrator Dashboard**: Live KPIs, full Scholarship CRUD (create, edit, pause/activate, delete), check monitoring, and one-click CSV export (`/admin/export/history.csv`).
- **Reports & REST API**: Printable/PDF-ready reports (`/report/<id>`), `.txt` report downloads, and JSON endpoints (`/api/scholarships`, `/api/check`, `/api/health`).

## Quick Start

### 1. Install Dependencies
```bash
python -m pip install -r requirements.txt
```

### 2. Run the Web Application
```bash
python app.py
```
Open `http://127.0.0.1:5000` in your browser.

**Demo Accounts (seeded automatically on first run):**
- **Student:** `vinay@scholarship.local` / `Student@123`
- **Admin:** `admin@scholarship.local` / `Admin@123`

### 3. Run the Terminal CLI
```bash
python main.py
```

### 4. Run Automated Tests
```bash
python -m unittest discover -s tests -v
```

> **Note:** Sample schemes in `data/scholarships.json` are fictional examples for educational demonstration. Verify official portals before applying.
