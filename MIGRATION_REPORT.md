# Flask-to-FastAPI Migration Report – ExamAI

**Migration Date:** 2026-12-17  
**Target Stack:** Python FastAPI 0.168.1 + Uvicorn 0.58.0 + Pydantic 2.14.4

---

## 1. Architecture & File Changes

### Created (`backend/app/` & `backend/README.md`)
- `backend/app/main.py` — FastAPI app factory, CORS middleware, centralized exception handlers (`APIError`, `RequestValidationError`, `StarletteHTTPException`, `Exception`), router registration, `/docs`, `/redoc`, `/openapi.json`.
- `backend/app/config/settings.py` — `Settings`, `TestSettings`, `BrandingConfig`.
- `backend/app/database.py` — PyMongo initialization & health check.
- `backend/app/dependencies/auth.py` — PyJWT access/refresh token creation & verification, HttpOnly cookie + CSRF + Bearer header extraction, `revoked_tokens` check, `get_current_user`, `require_roles`, `is_faculty_owner`, `rate_limit`.
- `backend/app/schemas/common.py` — Pydantic request models.
- `backend/app/routers/` — All 16 FastAPI `APIRouter` modules: `public_router.py`, `auth_router.py`, `academic_router.py`, `admin_user_router.py`, `question_router.py`, `ai_router.py`, `examination_router.py`, `attempt_router.py`, `evaluation_router.py`, `result_router.py`, `dashboard_router.py`, `analytics_router.py`, `practice_router.py`, `feedback_notification_router.py`, `report_router.py`, `admin_system_router.py`.
- `backend/app/services/`, `backend/app/ai/`, `backend/app/utils/`, `backend/app/validators/` — Migrated with `app.*` imports and zero Flask dependencies.
- `backend/README.md` — FastAPI + Uvicorn setup and run guide.

### Modified
- `backend/requirements.txt` — Replaced Flask packages with `fastapi`, `uvicorn[standard]`, `pydantic`, `python-multipart`, `PyJWT`, `httpx`.
- `backend/.env.example` — Updated `APP_ENV=development` and `PORT=8000`.
- `frontend/.env.example` & `frontend/src/services/api.js` — Updated default API base URL to `http://localhost:8000/api/v1`.
- `frontend/src/pages/public/LandingPage.jsx` — Updated Technology Overview to reference FastAPI + Uvicorn.
- `backend/scripts/*.py` & `backend/tests/*.py` — Updated to use `app.*` and `fastapi.testclient.TestClient`.
- `backend/app/ai/preprocess.py` — Added `OSError`/`PermissionError` fallback for NLTK corpus access in sandboxed environments and `(filename, raw_bytes)` input for FastAPI `UploadFile`.

### Removed (Legacy Flask Files & Packages)
- Removed `backend/app.py`, `backend/config.py`, `backend/database.py`, `backend/extensions.py`, `backend/routes/`, `backend/middleware/`, `backend/services/`, `backend/validators/`, `backend/utils/`, `backend/ai/`.
- Uninstalled `Flask`, `Flask-CORS`, `Flask-JWT-Extended`, `Flask-Limiter`, and `flasgger` from `backend/venv`.

---

## 2. Endpoint Migration Mapping
All 16 route groups and endpoints under `/api/v1` were migrated 1:1 with identical paths, HTTP methods, status codes, and `{success, message, data, meta}` JSON envelopes:
- `/api/v1/health`, `/api/v1/public/platform-info` (`public_router.py`)
- `/api/v1/auth/{register,login,refresh,logout,me,profile,change-password}` (`auth_router.py`)
- `/api/v1/{departments,academic-years,semesters,courses,subjects,batches,enrollments}` (`academic_router.py`)
- `/api/v1/admin/{users,students,faculty}` (`admin_user_router.py`)
- `/api/v1/questions/*` (`question_router.py`)
- `/api/v1/ai/*` (`ai_router.py`)
- `/api/v1/examinations/*` (`examination_router.py`)
- `/api/v1/student/examinations/*`, `/api/v1/attempts/*` (`attempt_router.py`)
- `/api/v1/faculty/evaluations`, `/api/v1/evaluations/*` (`evaluation_router.py`)
- `/api/v1/student/results`, `/api/v1/results/*` (`result_router.py`)
- `/api/v1/dashboard/{admin,faculty,student}` (`dashboard_router.py`)
- `/api/v1/analytics/*`, `/api/v1/recommendations` (`analytics_router.py`)
- `/api/v1/practice/*` (`practice_router.py`)
- `/api/v1/feedback/*`, `/api/v1/notifications/*` (`feedback_notification_router.py`)
- `/api/v1/reports/*` (`report_router.py`)
- `/api/v1/admin/{audit-logs,examination-events,models,settings,health}` (`admin_system_router.py`)
