from datetime import datetime, timezone
from fastapi import APIRouter, Request
from app.config import BrandingConfig, Settings
from app.database import check_db_health
from app.utils.helpers import api_response

router = APIRouter(prefix="/api/v1", tags=["Public"])

_START_TIME = datetime.now(timezone.utc)


@router.get("/health")
def health(request: Request):
    db_ok, db_msg = check_db_health()
    model_status = getattr(
        request.app.state,
        "difficulty_model_status",
        {"available": False, "mode": "rule_based_fallback"},
    )
    uptime_seconds = int((datetime.now(timezone.utc) - _START_TIME).total_seconds())
    return api_response(
        {
            "status": "healthy" if db_ok else "degraded",
            "database": {"connected": db_ok, "message": db_msg},
            "aiModel": model_status,
            "uptimeSeconds": uptime_seconds,
        },
        "System health check",
    )


@router.get("/public/platform-info")
def platform_info(request: Request):
    pub_reg = getattr(request.app.state, "enable_public_registration", Settings.ENABLE_PUBLIC_REGISTRATION)
    return api_response(
        {
            "appName": BrandingConfig.APP_NAME,
            "fullProductName": BrandingConfig.FULL_PRODUCT_NAME,
            "academicTitle": BrandingConfig.ACADEMIC_TITLE,
            "tagline": BrandingConfig.TAGLINE,
            "publicRegistrationEnabled": pub_reg,
            "supportedLanguages": ["English"],
            "aiCapabilities": [
                "NLP-based template question generation (NLTK, spaCy, TF-IDF)",
                "Supervised ML question difficulty prediction (Random Forest with rule-based fallback)",
                "Explainable NLP-assisted descriptive answer evaluation (TF-IDF cosine similarity & concept coverage)",
                "Rule-based adaptive practice assessments & personalized recommendations",
            ],
        },
        "Platform information",
    )
