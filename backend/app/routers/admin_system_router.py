import json
import os
from typing import Optional
from fastapi import APIRouter, Body, Depends, Request
from app.ai.difficulty_predictor import get_model_status, load_difficulty_model
from app.ai.evaluate_model import get_saved_evaluation_report
from app.config import Settings
from app.database import check_db_health, get_db
from app.dependencies.auth import require_roles
from app.services.audit_service import log_audit
from app.utils.helpers import api_error, api_response, paginate_params, serialize_doc, to_object_id, utc_now

router = APIRouter(prefix="/api/v1/admin", tags=["System Administration"])


@router.get("/audit-logs", dependencies=[Depends(require_roles("admin"))])
def get_audit_logs(page: int = 1, limit: int = 30, action: Optional[str] = None):
    db = get_db()
    p, l, skip = paginate_params(page, limit, max_limit=100)
    query = {}
    if action:
        query["action"] = action
    total = db.audit_logs.count_documents(query)
    items = list(db.audit_logs.find(query).sort("createdAt", -1).skip(skip).limit(l))
    return api_response(
        serialize_doc(items),
        "Audit logs retrieved",
        meta={"page": p, "limit": l, "total": total, "totalPages": max(1, (total + l - 1) // l)},
    )


@router.get("/examination-events", dependencies=[Depends(require_roles("admin", "faculty"))])
def get_examination_events(
    page: int = 1,
    limit: int = 30,
    attemptId: Optional[str] = None,
    eventType: Optional[str] = None,
):
    db = get_db()
    p, l, skip = paginate_params(page, limit, max_limit=100)
    query = {}
    if attemptId:
        query["attemptId"] = to_object_id(attemptId)
    if eventType:
        query["eventType"] = eventType
    total = db.examination_events.count_documents(query)
    items = list(db.examination_events.find(query).sort("eventTime", -1).skip(skip).limit(l))
    return api_response(
        serialize_doc(items),
        "Examination activity events retrieved",
        meta={"page": p, "limit": l, "total": total},
    )


@router.patch("/examination-events/{event_id}/review")
def review_examination_event(
    event_id: str,
    data: dict = Body(default={}),
    user: dict = Depends(require_roles("admin", "faculty")),
):
    db = get_db()
    eid = to_object_id(event_id)
    if not eid or not db.examination_events.find_one({"_id": eid}):
        return api_error("Event not found.", 404)
    status = data.get("reviewStatus", "reviewed")
    db.examination_events.update_one(
        {"_id": eid},
        {"$set": {"reviewStatus": status, "reviewNotes": data.get("notes", ""), "reviewedBy": user["_id"], "reviewedAt": utc_now()}},
    )
    log_audit(user["_id"], "exam_event.review", "examination_event", eid, metadata={"status": status})
    return api_response({"id": str(eid), "reviewStatus": status}, "Event reviewed")


@router.get("/models", dependencies=[Depends(require_roles("admin"))])
def admin_get_models(request: Request):
    model_dir = getattr(request.app.state, "model_dir", Settings.MODEL_DIR)
    report = get_saved_evaluation_report(model_dir)
    return api_response({"status": get_model_status(), "report": report}, "AI models retrieved")


@router.post("/models/{model_version}/activate")
def admin_activate_model(model_version: str, request: Request, user: dict = Depends(require_roles("admin"))):
    model_dir = getattr(request.app.state, "model_dir", Settings.MODEL_DIR)
    registry_path = os.path.join(model_dir, "registry.json")
    if not os.path.exists(registry_path):
        return api_error("Model registry not found.", 404)

    with open(registry_path, "r", encoding="utf-8") as f:
        registry = json.load(f)

    target = next((m for m in registry.get("history", []) if m.get("version") == model_version), None)
    if not target:
        return api_error(f"Model version '{model_version}' not found in registry.", 404)

    target["isActive"] = True
    registry["activeModel"] = target
    with open(registry_path, "w", encoding="utf-8") as f:
        json.dump(registry, f, indent=2)

    status = load_difficulty_model(model_dir)
    request.app.state.difficulty_model_status = status
    log_audit(user["_id"], "model.activate", "ai_model", model_version)
    return api_response(status, f"Model version {model_version} activated")


@router.get("/settings", dependencies=[Depends(require_roles("admin"))])
def get_settings():
    db = get_db()
    items = serialize_doc(list(db.system_settings.find({})))
    return api_response(items, "System settings retrieved")


@router.patch("/settings")
def patch_settings(data: dict = Body(default={}), user: dict = Depends(require_roles("admin"))):
    db = get_db()
    for key, val in data.items():
        db.system_settings.update_one(
            {"key": key},
            {"$set": {"key": key, "value": val, "updatedBy": to_object_id(user["_id"]), "updatedAt": utc_now()}},
            upsert=True,
        )
    log_audit(user["_id"], "settings.update", "system_settings", None, metadata={"keys": list(data.keys())})
    return api_response(serialize_doc(list(db.system_settings.find({}))), "System settings updated")


@router.get("/health", dependencies=[Depends(require_roles("admin"))])
def admin_health():
    db_ok, db_msg = check_db_health()
    return api_response({
        "database": {"connected": db_ok, "message": db_msg},
        "aiModel": get_model_status(),
        "environment": Settings.APP_ENV,
    }, "Admin system health retrieved")
