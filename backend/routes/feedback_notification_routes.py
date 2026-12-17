from flask import Blueprint, request
from database import get_db
from middleware.auth import auth_required, role_required, get_current_user
from services.notification_service import create_notification
from services.audit_service import log_audit
from utils.helpers import api_response, api_error, to_object_id, serialize_doc, utc_now

fb_notif_bp = Blueprint("feedback_notifications", __name__, url_prefix="/api/v1")


# --- Feedback & Revaluation ---
@fb_notif_bp.route("/feedback", methods=["POST"])
@role_required("student")
def submit_feedback():
    db = get_db()
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    category = (data.get("category") or "feedback").strip()
    message = (data.get("message") or "").strip()
    if not message:
        return api_error("Description/message is required.", 400)

    now = utc_now()
    doc = {
        "studentId": to_object_id(user["_id"]),
        "examinationId": to_object_id(data.get("examinationId")),
        "questionId": to_object_id(data.get("questionId")),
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


@fb_notif_bp.route("/feedback/my", methods=["GET"])
@role_required("student")
def my_feedback():
    db = get_db()
    user = get_current_user()
    items = list(db.feedback.find({"studentId": to_object_id(user["_id"])}).sort("createdAt", -1))
    return api_response(serialize_doc(items), "My feedback requests retrieved")


@fb_notif_bp.route("/faculty/feedback", methods=["GET"])
@role_required("admin", "faculty")
def faculty_feedback_list():
    db = get_db()
    query = {}
    if request.args.get("status"):
        query["status"] = request.args.get("status")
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


@fb_notif_bp.route("/feedback/<fb_id>/status", methods=["PATCH"])
@role_required("admin", "faculty")
def update_feedback_status(fb_id):
    db = get_db()
    user = get_current_user()
    fid = to_object_id(fb_id)
    fb = db.feedback.find_one({"_id": fid}) if fid else None
    if not fb:
        return api_error("Feedback record not found.", 404)

    data = request.get_json(silent=True) or {}
    status = data.get("status", "Under Review")
    if status not in ("Open", "Under Review", "Resolved", "Rejected"):
        return api_error("Invalid status.", 400)

    db.feedback.update_one(
        {"_id": fid},
        {
            "$set": {
                "status": status,
                "facultyResponse": (data.get("facultyResponse") or "").strip(),
                "updatedAt": utc_now(),
            }
        },
    )

    # Optional mark revision when revaluation is approved/resolved
    if status == "Resolved" and data.get("resultId") and data.get("revisedMarks") is not None:
        from services.evaluation_service import calculate_grade
        rid = to_object_id(data.get("resultId"))
        res_doc = db.results.find_one({"_id": rid}) if rid else None
        if res_doc:
            new_marks = float(data["revisedMarks"])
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
@fb_notif_bp.route("/notifications", methods=["GET"])
@auth_required
def get_notifications():
    db = get_db()
    user = get_current_user()
    items = list(db.notifications.find({"userId": to_object_id(user["_id"])}).sort("createdAt", -1).limit(50))
    return api_response(serialize_doc(items), "Notifications retrieved")


@fb_notif_bp.route("/notifications/unread-count", methods=["GET"])
@auth_required
def get_unread_count():
    db = get_db()
    user = get_current_user()
    count = db.notifications.count_documents({"userId": to_object_id(user["_id"]), "isRead": False})
    return api_response({"unreadCount": count}, "Unread count retrieved")


@fb_notif_bp.route("/notifications/<notif_id>/read", methods=["PATCH"])
@auth_required
def mark_notification_read(notif_id):
    db = get_db()
    user = get_current_user()
    nid = to_object_id(notif_id)
    db.notifications.update_one(
        {"_id": nid, "userId": to_object_id(user["_id"])},
        {"$set": {"isRead": True, "readAt": utc_now()}},
    )
    return api_response({"id": str(nid), "isRead": True}, "Notification marked as read")


@fb_notif_bp.route("/notifications/read-all", methods=["PATCH"])
@auth_required
def mark_all_read():
    db = get_db()
    user = get_current_user()
    db.notifications.update_many(
        {"userId": to_object_id(user["_id"]), "isRead": False},
        {"$set": {"isRead": True, "readAt": utc_now()}},
    )
    return api_response({"markedAllRead": True}, "All notifications marked as read")
