from datetime import datetime, timezone
from flask import Blueprint, current_app
from config import BrandingConfig
from database import check_db_health
from utils.helpers import api_response

public_bp = Blueprint("public", __name__, url_prefix="/api/v1")

_START_TIME = datetime.now(timezone.utc)


@public_bp.route("/health", methods=["GET"])
def health():
    db_ok, db_msg = check_db_health()
    model_status = current_app.config.get("DIFFICULTY_MODEL_STATUS", {"available": False, "mode": "rule_based_fallback"})
    uptime_seconds = int((datetime.now(timezone.utc) - _START_TIME).total_seconds())
    return api_response(
        {
            "status": "healthy" if db_ok else "degraded",
            "database": {"connected": db_ok, "message": db_msg},
            "aiModel": model_status,
            "uptimeSeconds": uptime_seconds,
        },
        "System health check",
        200,
    )


@public_bp.route("/public/platform-info", methods=["GET"])
def platform_info():
    return api_response(
        {
            "appName": BrandingConfig.APP_NAME,
            "fullProductName": BrandingConfig.FULL_PRODUCT_NAME,
            "academicTitle": BrandingConfig.ACADEMIC_TITLE,
            "tagline": BrandingConfig.TAGLINE,
            "publicRegistrationEnabled": current_app.config.get("ENABLE_PUBLIC_REGISTRATION", True),
            "supportedLanguages": ["English"],
            "aiCapabilities": [
                "NLP-based template question generation (NLTK, spaCy, TF-IDF)",
                "Supervised ML question difficulty prediction (Random Forest with rule-based fallback)",
                "Explainable NLP-assisted descriptive answer evaluation (TF-IDF cosine similarity & concept coverage)",
                "Rule-based adaptive practice assessments & personalized recommendations",
            ],
        },
        "Platform information",
        200,
    )
