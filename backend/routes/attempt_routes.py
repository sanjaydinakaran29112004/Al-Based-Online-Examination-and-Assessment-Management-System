from flask import Blueprint, request
from database import get_db
from middleware.auth import role_required, get_current_user
from services.attempt_service import (
    get_student_assigned_examinations,
    start_or_resume_attempt,
    get_attempt_state,
    save_student_answer,
    submit_attempt,
    _as_utc,
)
from utils.helpers import api_response, api_error, to_object_id, utc_now

attempt_bp = Blueprint("attempts", __name__, url_prefix="/api/v1")


@attempt_bp.route("/student/examinations", methods=["GET"])
@role_required("student")
def list_student_examinations():
    user = get_current_user()
    items = get_student_assigned_examinations(user["_id"])
    return api_response(items, "Assigned examinations retrieved")


@attempt_bp.route("/student/examinations/<exam_id>/instructions", methods=["GET"])
@role_required("student")
def get_exam_instructions(exam_id):
    db = get_db()
    user = get_current_user()
    eid = to_object_id(exam_id)
    sid = to_object_id(user["_id"])
    exam = db.examinations.find_one({"_id": eid}) if eid else None
    if not exam:
        return api_error("Examination not found.", 404)
    assignment = db.exam_assignments.find_one({"examinationId": eid, "studentId": sid})
    if not assignment:
        return api_error("You are not assigned to this examination.", 403)
    attempts_used = db.exam_attempts.count_documents({"examinationId": eid, "studentId": sid, "status": "submitted"})
    return api_response({
        "id": str(exam["_id"]),
        "title": exam["title"],
        "code": exam["code"],
        "description": exam.get("description", ""),
        "duration": exam["duration"],
        "extraTimeMinutes": assignment.get("extraTimeMinutes", 0),
        "totalMarks": exam["totalMarks"],
        "passingMarks": exam["passingMarks"],
        "totalQuestions": len(exam.get("questionSnapshots") or []),
        "instructions": exam.get("instructions", ""),
        "attemptLimit": assignment.get("attemptLimit", 1),
        "attemptsUsed": attempts_used,
        "startTime": _as_utc(exam.get("startTime")).isoformat() if exam.get("startTime") else None,
        "endTime": _as_utc(exam.get("endTime")).isoformat() if exam.get("endTime") else None,
        "status": exam["status"],
    }, "Examination instructions retrieved")


@attempt_bp.route("/examinations/<exam_id>/start", methods=["POST"])
@role_required("student")
def post_start_exam(exam_id):
    user = get_current_user()
    state, err = start_or_resume_attempt(exam_id, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(state, "Examination attempt started", 200)


@attempt_bp.route("/attempts/<attempt_id>", methods=["GET"])
@role_required("student")
def get_attempt(attempt_id):
    user = get_current_user()
    state, err = get_attempt_state(attempt_id, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(state, "Attempt state retrieved")


@attempt_bp.route("/attempts/<attempt_id>/time", methods=["GET"])
@role_required("student")
def get_attempt_time(attempt_id):
    db = get_db()
    user = get_current_user()
    aid = to_object_id(attempt_id)
    attempt = db.exam_attempts.find_one({"_id": aid, "studentId": to_object_id(user["_id"])}) if aid else None
    if not attempt:
        return api_error("Attempt not found.", 404)
    now = utc_now()
    deadline = _as_utc(attempt["deadline"])
    remaining = max(0, int((deadline - now).total_seconds())) if attempt["status"] == "in_progress" else 0
    return api_response({
        "serverTime": now.isoformat(),
        "deadline": deadline.isoformat(),
        "remainingSeconds": remaining,
        "status": attempt["status"],
    }, "Server time retrieved")


@attempt_bp.route("/attempts/<attempt_id>/answers/<question_id>", methods=["PUT"])
@role_required("student")
def put_save_answer(attempt_id, question_id):
    user = get_current_user()
    saved, err = save_student_answer(attempt_id, question_id, user["_id"], request.get_json(silent=True) or {})
    if err:
        return api_error(err[0], err[1])
    return api_response(saved, "Answer saved")


@attempt_bp.route("/attempts/<attempt_id>/events", methods=["POST"])
@role_required("student")
def post_attempt_event(attempt_id):
    db = get_db()
    user = get_current_user()
    aid = to_object_id(attempt_id)
    attempt = db.exam_attempts.find_one({"_id": aid, "studentId": to_object_id(user["_id"])}) if aid else None
    if not attempt:
        return api_error("Attempt not found.", 404)
    data = request.get_json(silent=True) or {}
    allowed_events = {
        "visibility_change", "focus_lost", "focus_restored",
        "network_offline", "network_online", "session_resumed",
    }
    ev_type = data.get("eventType")
    if ev_type not in allowed_events:
        return api_error("Invalid eventType.", 400)
    db.examination_events.insert_one({
        "attemptId": aid,
        "eventType": ev_type,
        "eventTime": utc_now(),
        "safeMetadata": data.get("metadata") or {},
        "reviewStatus": "unreviewed",
    })
    return api_response({"recorded": True}, "Event recorded", 201)


@attempt_bp.route("/attempts/<attempt_id>/submit", methods=["POST"])
@role_required("student")
def post_submit_attempt(attempt_id):
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    res, err = submit_attempt(attempt_id, user["_id"], reason=data.get("reason", "manual_submission"))
    if err:
        return api_error(err[0], err[1])
    return api_response(res, "Examination submitted successfully")
