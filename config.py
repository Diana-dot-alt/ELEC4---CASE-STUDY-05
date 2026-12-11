import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "development-only-change-in-production")
    DATABASE = Path(os.environ.get("DATABASE_PATH", str(BASE_DIR / "payroll.db")))
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"
    PERMANENT_SESSION_LIFETIME = 28800
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024
    # Xendit: keep the secret key in an environment variable, never in the code.
    XENDIT_SECRET_KEY = os.environ.get("XENDIT_SECRET_KEY", "")
    # Demo mode simulates payments: Xendit is never contacted and no money moves.
    XENDIT_DEMO = os.environ.get("XENDIT_DEMO", "0") == "1"
    XENDIT_ALLOW_LIVE = os.environ.get("XENDIT_ALLOW_LIVE", "0") == "1"
