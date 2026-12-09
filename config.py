"""Central configuration for the Scholarship Eligibility Checker."""

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")

SCHOLARSHIP_FILE = os.path.join(DATA_DIR, "scholarships.json")
STUDENT_FILE = os.path.join(DATA_DIR, "students.json")
RESULT_FILE = os.path.join(DATA_DIR, "results.json")
DATABASE_PATH = os.path.join(INSTANCE_DIR, "scholarship.db")
LOG_FILE = os.path.join(INSTANCE_DIR, "app.log")

SECRET_KEY = os.environ.get("SCHOLARSHIP_SECRET_KEY", "scholarship-checker-dev-key-change-me")

VALID_CATEGORIES = ("General", "OBC", "SC", "ST")
BOOKMARK_STATUSES = ("Saved", "Applied", "Awarded")

DEFAULT_ADMIN_EMAIL = os.environ.get("SCHOLARSHIP_ADMIN_EMAIL", "admin@scholarship.local")
DEFAULT_ADMIN_PASSWORD = os.environ.get("SCHOLARSHIP_ADMIN_PASSWORD", "Admin@123")
DEFAULT_STUDENT_EMAIL = os.environ.get("SCHOLARSHIP_DEMO_EMAIL", "vinay@scholarship.local")
DEFAULT_STUDENT_PASSWORD = os.environ.get("SCHOLARSHIP_DEMO_PASSWORD", "Student@123")


class Config:
    """Default Flask configuration."""

    SECRET_KEY = SECRET_KEY
    DATABASE_PATH = DATABASE_PATH
    SCHOLARSHIP_FILE = SCHOLARSHIP_FILE
    CSRF_ENABLED = True
    DEBUG = False
    TESTING = False


class TestingConfig(Config):
    """Configuration used during automated testing."""

    TESTING = True
    CSRF_ENABLED = True
