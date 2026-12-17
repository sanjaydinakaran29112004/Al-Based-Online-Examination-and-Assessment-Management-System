from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.ai.difficulty_predictor import load_difficulty_model
from app.config import BrandingConfig, Settings, TestSettings
from app.database import init_db
from app.dependencies.auth import APIError
from app.routers import (
    academic_router,
    admin_system_router,
    admin_user_router,
    ai_router,
    analytics_router,
    attempt_router,
    auth_router,
    dashboard_router,
    evaluation_router,
    examination_router,
    feedback_notification_router,
    practice_router,
    public_router,
    question_router,
    report_router,
    result_router,
)


def create_app(settings=Settings, custom_db=None) -> FastAPI:
    if not getattr(settings, "TESTING", False):
        settings.validate()

    init_db(settings=settings, custom_db=custom_db)

    application = FastAPI(
        title=BrandingConfig.FULL_PRODUCT_NAME,
        description=BrandingConfig.ACADEMIC_TITLE,
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    application.state.model_dir = settings.MODEL_DIR
    application.state.max_content_length = settings.MAX_CONTENT_LENGTH
    application.state.enable_public_registration = settings.ENABLE_PUBLIC_REGISTRATION
    application.state.csrf_protect = settings.JWT_COOKIE_CSRF_PROTECT
    application.state.ratelimit_enabled = settings.RATELIMIT_ENABLED
    application.state.difficulty_model_status = load_difficulty_model(settings.MODEL_DIR)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            settings.FRONTEND_URL,
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(APIError)
    async def api_error_handler(request: Request, exc: APIError):
        payload = {"success": False, "message": exc.message}
        if exc.code:
            payload["code"] = exc.code
        if exc.errors:
            payload["errors"] = exc.errors
        return JSONResponse(status_code=exc.status_code, content=payload)

    @application.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=400,
            content={"success": False, "message": "Invalid request payload.", "errors": exc.errors()},
        )

    @application.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        msg = "Resource not found." if exc.status_code == 404 else str(exc.detail)
        return JSONResponse(status_code=exc.status_code, content={"success": False, "message": msg})

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={"success": False, "message": "An unexpected server error occurred."},
        )

    for r in (
        public_router.router,
        auth_router.router,
        academic_router.router,
        admin_user_router.router,
        question_router.router,
        ai_router.router,
        examination_router.router,
        attempt_router.router,
        evaluation_router.router,
        result_router.router,
        dashboard_router.router,
        analytics_router.router,
        practice_router.router,
        feedback_notification_router.router,
        report_router.router,
        admin_system_router.router,
    ):
        application.include_router(r)

    return application


app = create_app()
