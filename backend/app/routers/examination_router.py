from typing import Optional
from fastapi import APIRouter, Body, Depends
from app.database import get_db
from app.dependencies.auth import is_faculty_owner, require_roles
from app.services.audit_service import log_audit
from app.services.examination_service import (
    _build_question_snapshots,
    _parse_dt,
    assign_examination,
    create_examination,
    publish_examination,
)
from app.services.notification_service import notify_users
from app.utils.helpers import api_error, api_response, paginate_params, serialize_doc, to_object_id, utc_now

router = APIRouter(prefix="/api/v1/examinations", tags=["Examinations"])


@router.get("")
def list_examinations(
    page: int = 1,
    limit: int = 20,
    status: Optional[str] = None,
    subjectId: Optional[str] = None,
    search: Optional[str] = None,
    user: dict = Depends(require_roles("admin", "faculty")),
):
    db = get_db()
    p, l, skip = paginate_params(page, limit)
    query = {}
    if str(user.get("role") or "").lower() == "faculty":
        fac_uid = to_object_id(user["_id"])
        assigned_subj_ids = [s["_id"] for s in db.subjects.find({"facultyIds": fac_uid}, {"_id": 1})]
        exam_or = [{"createdBy": fac_uid}]
        if assigned_subj_ids:
            exam_or.append({"subjectId": {"$in": assigned_subj_ids}})
        query["$or"] = exam_or
    if status:
        query["status"] = status
    if subjectId:
        query["subjectId"] = to_object_id(subjectId)
    s = (search or "").strip()
    if s:
        search_or = [
            {"title": {"$regex": s, "$options": "i"}},
            {"code": {"$regex": s, "$options": "i"}},
        ]
        if "$or" in query:
            query = {"$and": [{"$or": query.pop("$or")}, {"$or": search_or}], **query}
        else:
            query["$or"] = search_or

    total = db.examinations.count_documents(query)
    items = list(db.examinations.find(query).sort("createdAt", -1).skip(skip).limit(l))
    return api_response(
        serialize_doc(items),
        "Examinations retrieved",
        meta={"page": p, "limit": l, "total": total, "totalPages": max(1, (total + l - 1) // l)},
    )


@router.post("")
def post_examination(data: dict = Body(default={}), user: dict = Depends(require_roles("admin", "faculty"))):
    doc, err = create_examination(data, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Examination created", 201)


@router.get("/{exam_id}")
def get_examination(exam_id: str, user: dict = Depends(require_roles("admin", "faculty"))):
    db = get_db()
    eid = to_object_id(exam_id)
    doc = db.examinations.find_one({"_id": eid}) if eid else None
    if not doc:
        return api_error("Examination not found.", 404)
    if not is_faculty_owner(user, doc.get("createdBy")):
        return api_error("You do not have permission to access this examination.", 403)
    return api_response(serialize_doc(doc), "Examination retrieved")


@router.patch("/{exam_id}")
def patch_examination(exam_id: str, data: dict = Body(default={}), user: dict = Depends(require_roles("admin", "faculty"))):
    db = get_db()
    eid = to_object_id(exam_id)
    exam = db.examinations.find_one({"_id": eid}) if eid else None
    if not exam:
        return api_error("Examination not found.", 404)
    if not is_faculty_owner(user, exam.get("createdBy")):
        return api_error("You do not have permission to modify this examination.", 403)
    if db.exam_attempts.find_one({"examinationId": eid}):
        return api_error("Cannot modify examination after student attempts have begun.", 409)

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


@router.post("/{exam_id}/publish")
def post_publish_examination(exam_id: str, user: dict = Depends(require_roles("admin", "faculty"))):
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


@router.post("/{exam_id}/assign")
def post_assign_examination(exam_id: str, data: dict = Body(default={}), user: dict = Depends(require_roles("admin", "faculty"))):
    db = get_db()
    eid = to_object_id(exam_id)
    exam = db.examinations.find_one({"_id": eid}) if eid else None
    if not exam:
        return api_error("Examination not found.", 404)
    if not is_faculty_owner(user, exam.get("createdBy")):
        return api_error("You do not have permission to assign this examination.", 403)
    res, err = assign_examination(exam_id, data, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(res, "Examination assigned to students")


@router.post("/{exam_id}/cancel")
def post_cancel_examination(exam_id: str, user: dict = Depends(require_roles("admin", "faculty"))):
    db = get_db()
    eid = to_object_id(exam_id)
    exam = db.examinations.find_one({"_id": eid}) if eid else None
    if not exam:
        return api_error("Examination not found.", 404)
    if not is_faculty_owner(user, exam.get("createdBy")):
        return api_error("You do not have permission to cancel this examination.", 403)
    db.examinations.update_one({"_id": eid}, {"$set": {"status": "Cancelled", "updatedAt": utc_now()}})
    assignments = list(db.exam_assignments.find({"examinationId": eid}))
    student_ids = [a["studentId"] for a in assignments]
    notify_users(student_ids, "exam_cancelled", f"Examination Cancelled: {exam['title']}", f"{exam['title']} has been cancelled.")
    log_audit(user["_id"], "examination.cancel", "examination", eid)
    return api_response({"id": str(eid), "status": "Cancelled"}, "Examination cancelled")


@router.post("/{exam_id}/close")
def post_close_examination(exam_id: str, user: dict = Depends(require_roles("admin", "faculty"))):
    db = get_db()
    eid = to_object_id(exam_id)
    exam = db.examinations.find_one({"_id": eid}) if eid else None
    if not exam:
        return api_error("Examination not found.", 404)
    if not is_faculty_owner(user, exam.get("createdBy")):
        return api_error("You do not have permission to close this examination.", 403)
    db.examinations.update_one({"_id": eid}, {"$set": {"status": "Closed", "updatedAt": utc_now()}})
    log_audit(user["_id"], "examination.close", "examination", eid)
    return api_response({"id": str(eid), "status": "Closed"}, "Examination closed")
