from fastapi import APIRouter, Depends
from app.database import get_db
from app.dependencies.auth import require_roles
from app.schemas.common import AnswerSaveRequest, AttemptEventRequest, SubmitAttemptRequest
from app.services.attempt_service import (
    _as_utc,
    get_attempt_state,
    get_student_assigned_examinations,
    save_student_answer,
    start_or_resume_attempt,
    submit_attempt,
)
from app.utils.helpers import api_error, api_response, to_object_id, utc_now

router = APIRouter(prefix="/api/v1", tags=["Examination Attempts"])


@router.get("/student/examinations")
def list_student_examinations(user: dict = Depends(require_roles("student"))):
    items = get_student_assigned_examinations(user["_id"])
    return api_response(items, "Assigned examinations retrieved")


@router.get("/student/examinations/{exam_id}/instructions")
def get_exam_instructions(exam_id: str, user: dict = Depends(require_roles("student"))):
    db = get_db()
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


@router.post("/examinations/{exam_id}/start")
def post_start_exam(exam_id: str, user: dict = Depends(require_roles("student"))):
    state, err = start_or_resume_attempt(exam_id, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(state, "Examination attempt started", 200)


@router.get("/attempts/{attempt_id}")
def get_attempt(attempt_id: str, user: dict = Depends(require_roles("student"))):
    state, err = get_attempt_state(attempt_id, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(state, "Attempt state retrieved")


@router.get("/attempts/{attempt_id}/time")
def get_attempt_time(attempt_id: str, user: dict = Depends(require_roles("student"))):
    db = get_db()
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


@router.put("/attempts/{attempt_id}/answers/{question_id}")
def put_save_answer(
    attempt_id: str,
    question_id: str,
    body: AnswerSaveRequest,
    user: dict = Depends(require_roles("student")),
):
    saved, err = save_student_answer(attempt_id, question_id, user["_id"], body.model_dump())
    if err:
        return api_error(err[0], err[1])
    return api_response(saved, "Answer saved")


@router.post("/attempts/{attempt_id}/events")
def post_attempt_event(
    attempt_id: str,
    body: AttemptEventRequest,
    user: dict = Depends(require_roles("student")),
):
    db = get_db()
    aid = to_object_id(attempt_id)
    attempt = db.exam_attempts.find_one({"_id": aid, "studentId": to_object_id(user["_id"])}) if aid else None
    if not attempt:
        return api_error("Attempt not found.", 404)
    allowed_events = {
        "visibility_change", "focus_lost", "focus_restored",
        "network_offline", "network_online", "session_resumed",
    }
    if body.eventType not in allowed_events:
        return api_error("Invalid eventType.", 400)
    db.examination_events.insert_one({
        "attemptId": aid,
        "eventType": body.eventType,
        "eventTime": utc_now(),
        "safeMetadata": body.metadata or {},
        "reviewStatus": "unreviewed",
    })
    return api_response({"recorded": True}, "Event recorded", 201)


@router.post("/attempts/{attempt_id}/submit")
def post_submit_attempt(
    attempt_id: str,
    body: SubmitAttemptRequest = SubmitAttemptRequest(),
    user: dict = Depends(require_roles("student")),
):
    res, err = submit_attempt(attempt_id, user["_id"], reason=body.reason or "manual_submission")
    if err:
        return api_error(err[0], err[1])
    return api_response(res, "Examination submitted successfully")
