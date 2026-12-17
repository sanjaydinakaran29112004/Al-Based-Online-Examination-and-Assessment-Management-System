from typing import Optional
from fastapi import APIRouter, Depends
from app.database import get_db
from app.dependencies.auth import get_current_user, require_roles
from app.schemas.common import FeedbackCreateRequest, FeedbackStatusRequest
from app.services.audit_service import log_audit
from app.services.evaluation_service import calculate_grade
from app.services.notification_service import create_notification
from app.utils.helpers import api_error, api_response, serialize_doc, to_object_id, utc_now

router = APIRouter(prefix="/api/v1", tags=["Feedback & Notifications"])


@router.post("/feedback")
def submit_feedback(body: FeedbackCreateRequest, user: dict = Depends(require_roles("student"))):
    db = get_db()
    category = (body.category or "feedback").strip()
    message = (body.message or "").strip()
    if not message:
        return api_error("Description/message is required.", 400)

    now = utc_now()
    doc = {
        "studentId": to_object_id(user["_id"]),
        "examinationId": to_object_id(body.examinationId),
        "questionId": to_object_id(body.questionId),
        "category": category,
        "message": message,
        "status": "Open",
        "facultyResponse": "",
        "createdAt": now,
        "updatedAt": now,
    }
    res = db.feedback.insert_one(doc)
    doc["_id"] = res.inserted_id
    log_audit(user["_id"], "feedback.create", "feedback", res.inserted_id, metadata={"category": category})
    return api_response(serialize_doc(doc), "Request submitted successfully", 201)


@router.get("/feedback/my")
def my_feedback(user: dict = Depends(require_roles("student"))):
    db = get_db()
    items = list(db.feedback.find({"studentId": to_object_id(user["_id"])}).sort("createdAt", -1))
    return api_response(serialize_doc(items), "My feedback requests retrieved")


@router.get("/faculty/feedback", dependencies=[Depends(require_roles("admin", "faculty"))])
def faculty_feedback_list(status: Optional[str] = None):
    db = get_db()
    query = {}
    if status:
        query["status"] = status
    items = list(db.feedback.find(query).sort("createdAt", -1).limit(100))
    stu_ids = list({i["studentId"] for i in items if i.get("studentId")})
    users_map = {u["_id"]: u for u in db.users.find({"_id": {"$in": stu_ids}}, {"passwordHash": 0})}
    out = []
    for item in items:
        s = serialize_doc(item)
        u = users_map.get(item.get("studentId"), {})
        s["studentName"] = u.get("fullName", "")
        s["studentEmail"] = u.get("email", "")
        out.append(s)
    return api_response(out, "Feedback and revaluation requests retrieved")


@router.patch("/feedback/{fb_id}/status")
def update_feedback_status(fb_id: str, body: FeedbackStatusRequest, user: dict = Depends(require_roles("admin", "faculty"))):
    db = get_db()
    fid = to_object_id(fb_id)
    fb = db.feedback.find_one({"_id": fid}) if fid else None
    if not fb:
        return api_error("Feedback record not found.", 404)

    status = body.status or "Under Review"
    if status not in ("Open", "Under Review", "Resolved", "Rejected"):
        return api_error("Invalid status.", 400)

    db.feedback.update_one(
        {"_id": fid},
        {
            "$set": {
                "status": status,
                "facultyResponse": (body.facultyResponse or "").strip(),
                "updatedAt": utc_now(),
            }
        },
    )

    if status == "Resolved" and body.resultId and body.revisedMarks is not None:
        rid = to_object_id(body.resultId)
        res_doc = db.results.find_one({"_id": rid}) if rid else None
        if res_doc:
            new_marks = float(body.revisedMarks)
            total_m = float(res_doc.get("totalMarks", 1))
            if 0 <= new_marks <= total_m:
                pct = round((new_marks / total_m) * 100.0, 2) if total_m > 0 else 0.0
                exam = db.examinations.find_one({"_id": res_doc["examinationId"]})
                passing = float(exam.get("passingMarks", 0)) if exam else 0.0
                db.results.update_one(
                    {"_id": rid},
                    {
                        "$set": {
                            "obtainedMarks": round(new_marks, 2),
                            "percentage": pct,
                            "grade": calculate_grade(pct),
                            "passStatus": "Pass" if new_marks >= passing else "Fail",
                            "status": "Revised",
                            "revisionReason": f"Revaluation request {fid}",
                            "version": res_doc.get("version", 1) + 1,
                            "updatedAt": utc_now(),
                        }
                    },
                )
                log_audit(user["_id"], "result.revise_from_revaluation", "result", rid, metadata={"newMarks": new_marks})

    create_notification(
        fb["studentId"],
        "revaluation_update",
        f"Request Status Updated: {status}",
        f"Your {fb.get('category', 'feedback')} request status is now '{status}'.",
    )
    log_audit(user["_id"], "feedback.status_update", "feedback", fid, metadata={"status": status})
    return api_response(serialize_doc(db.feedback.find_one({"_id": fid})), "Feedback status updated")


# --- Notifications ---
@router.get("/notifications")
def get_notifications(user: dict = Depends(get_current_user)):
    db = get_db()
    items = list(db.notifications.find({"userId": to_object_id(user["_id"])}).sort("createdAt", -1).limit(50))
    return api_response(serialize_doc(items), "Notifications retrieved")


@router.get("/notifications/unread-count")
def get_unread_count(user: dict = Depends(get_current_user)):
    db = get_db()
    count = db.notifications.count_documents({"userId": to_object_id(user["_id"]), "isRead": False})
    return api_response({"unreadCount": count}, "Unread count retrieved")


@router.patch("/notifications/read-all")
def mark_all_read(user: dict = Depends(get_current_user)):
    db = get_db()
    db.notifications.update_many(
        {"userId": to_object_id(user["_id"]), "isRead": False},
        {"$set": {"isRead": True, "readAt": utc_now()}},
    )
    return api_response({"markedAllRead": True}, "All notifications marked as read")


@router.patch("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    nid = to_object_id(notif_id)
    db.notifications.update_one(
        {"_id": nid, "userId": to_object_id(user["_id"])},
        {"$set": {"isRead": True, "readAt": utc_now()}},
    )
    return api_response({"id": str(nid), "isRead": True}, "Notification marked as read")
