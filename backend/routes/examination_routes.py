from flask import Blueprint, request
from database import get_db
from middleware.auth import role_required, get_current_user, is_faculty_owner
from services.examination_service import (
    create_examination,
    publish_examination,
    assign_examination,
    _build_question_snapshots,
    _parse_dt,
)
from services.audit_service import log_audit
from services.notification_service import notify_users
from utils.helpers import api_response, api_error, paginate_params, to_object_id, serialize_doc, utc_now

exam_bp = Blueprint("examinations", __name__, url_prefix="/api/v1/examinations")


@exam_bp.route("", methods=["GET"])
@role_required("admin", "faculty")
def list_examinations():
    db = get_db()
    user = get_current_user()
    page, limit, skip = paginate_params(request.args)
    query = {}
    if user["role"] == "faculty":
        query["createdBy"] = to_object_id(user["_id"])
    if request.args.get("status"):
        query["status"] = request.args.get("status")
    if request.args.get("subjectId"):
        query["subjectId"] = to_object_id(request.args.get("subjectId"))
    search = (request.args.get("search") or "").strip()
    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"code": {"$regex": search, "$options": "i"}},
        ]

    total = db.examinations.count_documents(query)
    items = list(db.examinations.find(query).sort("createdAt", -1).skip(skip).limit(limit))
    return api_response(
        serialize_doc(items),
        "Examinations retrieved",
        meta={"page": page, "limit": limit, "total": total, "totalPages": max(1, (total + limit - 1) // limit)},
    )


@exam_bp.route("", methods=["POST"])
@role_required("admin", "faculty")
def post_examination():
    user = get_current_user()
    doc, err = create_examination(request.get_json(silent=True) or {}, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Examination created", 201)


@exam_bp.route("/<exam_id>", methods=["GET"])
@role_required("admin", "faculty")
def get_examination(exam_id):
    db = get_db()
    user = get_current_user()
    eid = to_object_id(exam_id)
    doc = db.examinations.find_one({"_id": eid}) if eid else None
    if not doc:
        return api_error("Examination not found.", 404)
    if not is_faculty_owner(user, doc.get("createdBy")):
        return api_error("You do not have permission to access this examination.", 403)
    return api_response(serialize_doc(doc), "Examination retrieved")


@exam_bp.route("/<exam_id>", methods=["PATCH"])
@role_required("admin", "faculty")
def patch_examination(exam_id):
    db = get_db()
    user = get_current_user()
    eid = to_object_id(exam_id)
    exam = db.examinations.find_one({"_id": eid}) if eid else None
    if not exam:
        return api_error("Examination not found.", 404)
    if not is_faculty_owner(user, exam.get("createdBy")):
        return api_error("You do not have permission to modify this examination.", 403)

    if db.exam_attempts.find_one({"examinationId": eid}):
        return api_error("Cannot modify examination after student attempts have begun.", 409)

    data = request.get_json(silent=True) or {}
    updates = {"updatedAt": utc_now(), "version": exam.get("version", 1) + 1}
    for f in ("title", "description", "instructions", "examinationType", "duration", "passingMarks", "configuration"):
        if f in data:
            updates[f] = data[f]
    if "startTime" in data:
        updates["startTime"] = _parse_dt(data["startTime"])
    if "endTime" in data:
        updates["endTime"] = _parse_dt(data["endTime"])
    if "questionIds" in data:
        snapshots = _build_question_snapshots(db, exam["subjectId"], data)
        updates["questionSnapshots"] = snapshots
        updates["totalMarks"] = sum(s["marks"] for s in snapshots)

    db.examinations.update_one({"_id": eid}, {"$set": updates})
    log_audit(user["_id"], "examination.update", "examination", eid)
    return api_response(serialize_doc(db.examinations.find_one({"_id": eid})), "Examination updated")


@exam_bp.route("/<exam_id>/publish", methods=["POST"])
@role_required("admin", "faculty")
def post_publish_examination(exam_id):
    user = get_current_user()
    db = get_db()
    eid = to_object_id(exam_id)
    exam = db.examinations.find_one({"_id": eid}) if eid else None
    if not exam:
        return api_error("Examination not found.", 404)
    if not is_faculty_owner(user, exam.get("createdBy")):
        return api_error("You do not have permission to publish this examination.", 403)
    doc, err = publish_examination(exam_id, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Examination published")


@exam_bp.route("/<exam_id>/assign", methods=["POST"])
@role_required("admin", "faculty")
def post_assign_examination(exam_id):
    user = get_current_user()
    db = get_db()
    eid = to_object_id(exam_id)
    exam = db.examinations.find_one({"_id": eid}) if eid else None
    if not exam:
        return api_error("Examination not found.", 404)
    if not is_faculty_owner(user, exam.get("createdBy")):
        return api_error("You do not have permission to assign this examination.", 403)
    res, err = assign_examination(exam_id, request.get_json(silent=True) or {}, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(res, "Examination assigned to students")


@exam_bp.route("/<exam_id>/cancel", methods=["POST"])
@role_required("admin", "faculty")
def post_cancel_examination(exam_id):
    db = get_db()
    user = get_current_user()
    eid = to_object_id(exam_id)
    exam = db.examinations.find_one({"_id": eid}) if eid else None
    if not exam:
        return api_error("Examination not found.", 404)
    if not is_faculty_owner(user, exam.get("createdBy")):
        return api_error("You do not have permission to modify this examination.", 403)
    db.examinations.update_one({"_id": eid}, {"$set": {"status": "Cancelled", "updatedAt": utc_now()}})
    assignments = list(db.exam_assignments.find({"examinationId": eid}))
    student_ids = [a["studentId"] for a in assignments]
    notify_users(student_ids, "exam_cancelled", f"Examination Cancelled: {exam['title']}", f"{exam['title']} has been cancelled.")
    log_audit(user["_id"], "examination.cancel", "examination", eid)
    return api_response({"id": str(eid), "status": "Cancelled"}, "Examination cancelled")


@exam_bp.route("/<exam_id>/close", methods=["POST"])
@role_required("admin", "faculty")
def post_close_examination(exam_id):
    db = get_db()
    user = get_current_user()
    eid = to_object_id(exam_id)
    if not eid or not db.examinations.find_one({"_id": eid}):
        return api_error("Examination not found.", 404)
    db.examinations.update_one({"_id": eid}, {"$set": {"status": "Closed", "updatedAt": utc_now()}})
    log_audit(user["_id"], "examination.close", "examination", eid)
    return api_response({"id": str(eid), "status": "Closed"}, "Examination closed")
