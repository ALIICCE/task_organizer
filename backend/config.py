import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # ── Flask ──────────────────────────────────────────────
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-prod")
    DEBUG = os.environ.get("DEBUG", "true").lower() == "true"

    # ── Moodle ─────────────────────────────────────────────
    MOODLE_URL = os.environ.get("MOODLE_URL", "http://localhost:8080")
    MOODLE_ADMIN_TOKEN = os.environ.get("MOODLE_ADMIN_TOKEN", "")
    MOODLE_SERVICE_NAME = "task_organizer"

    # ── Modelo IA ──────────────────────────────────────────
    MODEL_PATH = os.path.join(os.path.dirname(__file__), "ai", "model.pkl")

    # ── Sesión ─────────────────────────────────────────────
    SESSION_TYPE = "filesystem"