import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class BrandingConfig:
    APP_NAME = "ExamAI"
    FULL_PRODUCT_NAME = "ExamAI – Intelligent Examination and Assessment Platform"
    ACADEMIC_TITLE = "AI-Based Online Examination and Assessment Management System"
    TAGLINE = "Smarter Assessments. Better Learning Outcomes."


class Config:
    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    DEBUG = FLASK_ENV == "development"
    PORT = int(os.getenv("PORT", 5000))

    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
    MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "examai_db")

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-examai-secret-key-change-in-prod-32bytes")
    JWT_TOKEN_LOCATION = ["headers", "cookies"]
    JWT_ACCESS_COOKIE_NAME = "access_token_cookie"
    JWT_REFRESH_COOKIE_NAME = "refresh_token_cookie"
    JWT_COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
    JWT_COOKIE_SAMESITE = "Lax"
    JWT_COOKIE_CSRF_PROTECT = os.getenv("JWT_COOKIE_CSRF_PROTECT", "true").lower() == "true"
    JWT_CSRF_IN_COOKIES = True
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=2)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)

    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
    MODEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.getenv("MODEL_DIR", "models"))
    DATASET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datasets")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    ENABLE_PUBLIC_REGISTRATION = os.getenv("ENABLE_PUBLIC_REGISTRATION", "true").lower() == "true"
    MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", 10))
    MAX_CONTENT_LENGTH = MAX_UPLOAD_SIZE_MB * 1024 * 1024

    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@examai.edu")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "Admin@123456")

    TESTING = False

    @classmethod
    def validate(cls):
        if cls.FLASK_ENV == "production" and (
            not cls.JWT_SECRET_KEY or "change-this" in cls.JWT_SECRET_KEY or "dev-" in cls.JWT_SECRET_KEY
        ):
            raise ValueError("JWT_SECRET_KEY must be set to a strong secret in production.")
        if not cls.MONGO_URI:
            raise ValueError("MONGO_URI is required.")
        if not cls.MONGO_DB_NAME:
            raise ValueError("MONGO_DB_NAME is required.")


class TestConfig(Config):
    TESTING = True
    DEBUG = False
    JWT_COOKIE_CSRF_PROTECT = False
    RATELIMIT_ENABLED = False
