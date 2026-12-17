import json
import os
from flask import Blueprint, request, current_app
from database import get_db, check_db_health
from middleware.auth import role_required, get_current_user
from ai.difficulty_predictor import load_difficulty_model, get_model_status
from ai.evaluate_model import get_saved_evaluation_report
from services.audit_service import log_audit
from utils.helpers import api_response, api_error, paginate_params, to_object_id, serialize_doc, utc_now

admin_sys_bp = Blueprint("admin_system", __name__, url_prefix="/api/v1/admin")


@admin_sys_bp.route("/audit-logs", methods=["GET"])
@role_required("admin")
def get_audit_logs():
    db = get_db()
    page, limit, skip = paginate_params(request.args, default_limit=30)
    query = {}
    if request.args.get("action"):
        query["action"] = request.args.get("action")
    total = db.audit_logs.count_documents(query)
    items = list(db.audit_logs.find(query).sort("createdAt", -1).skip(skip).limit(limit))
    return api_response(
        serialize_doc(items),
        "Audit logs retrieved",
        meta={"page": page, "limit": limit, "total": total, "totalPages": max(1, (total + limit - 1) // limit)},
    )


@admin_sys_bp.route("/examination-events", methods=["GET"])
@role_required("admin", "faculty")
def get_examination_events():
    db = get_db()
    page, limit, skip = paginate_params(request.args, default_limit=30)
    query = {}
    if request.args.get("attemptId"):
        query["attemptId"] = to_object_id(request.args.get("attemptId"))
    if request.args.get("eventType"):
        query["eventType"] = request.args.get("eventType")
    total = db.examination_events.count_documents(query)
    items = list(db.examination_events.find(query).sort("eventTime", -1).skip(skip).limit(limit))
    return api_response(
        serialize_doc(items),
        "Examination activity events retrieved",
        meta={"page": page, "limit": limit, "total": total},
    )


@admin_sys_bp.route("/examination-events/<event_id>/review", methods=["PATCH"])
@role_required("admin", "faculty")
def review_examination_event(event_id):
    db = get_db()
    user = get_current_user()
    eid = to_object_id(event_id)
    if not eid or not db.examination_events.find_one({"_id": eid}):
        return api_error("Event not found.", 404)
    data = request.get_json(silent=True) or {}
    status = data.get("reviewStatus", "reviewed")
    db.examination_events.update_one(
        {"_id": eid},
        {"$set": {"reviewStatus": status, "reviewNotes": data.get("notes", ""), "reviewedBy": user["_id"], "reviewedAt": utc_now()}},
    )
    log_audit(user["_id"], "exam_event.review", "examination_event", eid, metadata={"status": status})
    return api_response({"id": str(eid), "reviewStatus": status}, "Event reviewed")


@admin_sys_bp.route("/models", methods=["GET"])
@role_required("admin")
def admin_get_models():
    report = get_saved_evaluation_report(current_app.config["MODEL_DIR"])
    return api_response({"status": get_model_status(), "report": report}, "AI models retrieved")


@admin_sys_bp.route("/models/<model_version>/activate", methods=["POST"])
@role_required("admin")
def admin_activate_model(model_version):
    user = get_current_user()
    model_dir = current_app.config["MODEL_DIR"]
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
    current_app.config["DIFFICULTY_MODEL_STATUS"] = status
    log_audit(user["_id"], "model.activate", "ai_model", model_version)
    return api_response(status, f"Model version {model_version} activated")


@admin_sys_bp.route("/settings", methods=["GET"])
@role_required("admin")
def get_settings():
    db = get_db()
    items = serialize_doc(list(db.system_settings.find({})))
    return api_response(items, "System settings retrieved")


@admin_sys_bp.route("/settings", methods=["PATCH"])
@role_required("admin")
def patch_settings():
    db = get_db()
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    for key, val in data.items():
        db.system_settings.update_one(
            {"key": key},
            {"$set": {"key": key, "value": val, "updatedBy": to_object_id(user["_id"]), "updatedAt": utc_now()}},
            upsert=True,
        )
    log_audit(user["_id"], "settings.update", "system_settings", None, metadata={"keys": list(data.keys())})
    return api_response(serialize_doc(list(db.system_settings.find({}))), "System settings updated")


@admin_sys_bp.route("/health", methods=["GET"])
@role_required("admin")
def admin_health():
    db_ok, db_msg = check_db_health()
    return api_response({
        "database": {"connected": db_ok, "message": db_msg},
        "aiModel": get_model_status(),
        "environment": current_app.config.get("FLASK_ENV"),
    }, "Admin system health retrieved")
