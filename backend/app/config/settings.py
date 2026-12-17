import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class BrandingConfig:
    APP_NAME = "ExamAI"
    FULL_PRODUCT_NAME = "ExamAI – Intelligent Examination and Assessment Platform"
    ACADEMIC_TITLE = "AI-Based Online Examination and Assessment Management System"
    TAGLINE = "Smarter Assessments. Better Learning Outcomes."


class Settings:
    APP_ENV = os.getenv("APP_ENV", os.getenv("FLASK_ENV", "development"))
    DEBUG = APP_ENV == "development"
    PORT = int(os.getenv("PORT", 8000))

    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
    MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "examai_db")

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-examai-secret-key-change-in-prod-32bytes")
    JWT_ALGORITHM = "HS256"
    JWT_ACCESS_COOKIE_NAME = "access_token_cookie"
    JWT_REFRESH_COOKIE_NAME = "refresh_token_cookie"
    JWT_CSRF_COOKIE_NAME = "csrf_access_token"
    JWT_COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
    JWT_COOKIE_SAMESITE = "lax"
    JWT_COOKIE_CSRF_PROTECT = os.getenv("JWT_COOKIE_CSRF_PROTECT", "true").lower() == "true"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=2)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)

    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
    MODEL_DIR = os.path.join(_BACKEND_DIR, os.getenv("MODEL_DIR", "models"))
    MODEL_CACHE_DIR = os.path.join(_BACKEND_DIR, os.getenv("MODEL_CACHE_DIR", "model_cache"))
    QUESTION_MODEL = os.getenv("QUESTION_MODEL", "google/flan-t5-small")
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    DATASET_DIR = os.path.join(_BACKEND_DIR, "datasets")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    ENABLE_PUBLIC_REGISTRATION = os.getenv("ENABLE_PUBLIC_REGISTRATION", "true").lower() == "true"
    MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", 10))
    MAX_CONTENT_LENGTH = MAX_UPLOAD_SIZE_MB * 1024 * 1024

    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@examai.edu")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "Admin@123456")

    TESTING = False
    RATELIMIT_ENABLED = True

    @classmethod
    def validate(cls):
        if cls.APP_ENV == "production" and (
            not cls.JWT_SECRET_KEY or "change-this" in cls.JWT_SECRET_KEY or "dev-" in cls.JWT_SECRET_KEY
        ):
            raise ValueError("JWT_SECRET_KEY must be set to a strong secret in production.")
        if not cls.MONGO_URI:
            raise ValueError("MONGO_URI is required.")
        if not cls.MONGO_DB_NAME:
            raise ValueError("MONGO_DB_NAME is required.")


class TestSettings(Settings):
    TESTING = True
    DEBUG = False
    JWT_COOKIE_CSRF_PROTECT = False
    RATELIMIT_ENABLED = False
