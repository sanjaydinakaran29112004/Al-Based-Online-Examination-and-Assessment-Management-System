import random
from datetime import timedelta, timezone
from app.database import get_db
from app.services.evaluation_service import run_attempt_evaluation
from app.services.notification_service import create_notification
from app.services.audit_service import log_audit
from app.utils.helpers import utc_now, to_object_id, serialize_doc


def _as_utc(dt):
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _sanitize_snapshot_for_student(snap, option_order=None):
    options = list(snap.get("options") or [])
    if option_order and len(option_order) == len(options):
        options = [options[i] for i in option_order]
    return {
        "questionId": str(snap["questionId"]),
        "topic": snap.get("topic", "General"),
        "questionType": snap["questionType"],
        "questionText": snap["questionText"],
        "options": options,
        "marks": float(snap.get("marks", 1)),
        "section": snap.get("section", "Section A"),
    }


def _finalize_expired_attempt(db, attempt):
    if attempt.get("status") != "in_progress":
        return attempt
    now = utc_now()
    db.exam_attempts.update_one(
        {"_id": attempt["_id"], "status": "in_progress"},
        {
            "$set": {
                "status": "submitted",
                "submittedAt": now,
                "submissionReason": "deadline_expired",
            }
        },
    )
    run_attempt_evaluation(attempt["_id"])
    return db.exam_attempts.find_one({"_id": attempt["_id"]})


def get_student_assigned_examinations(student_user_id):
    db = get_db()
    sid = to_object_id(student_user_id)
    assignments = list(db.exam_assignments.find({"studentId": sid}))
    exam_ids = [a["examinationId"] for a in assignments]
    exams = {e["_id"]: e for e in db.examinations.find({"_id": {"$in": exam_ids}, "status": {"$in": ["Published", "Ongoing", "Closed", "Under Evaluation", "Results Published"]}})}

    items = []
    for a in assignments:
        exam = exams.get(a["examinationId"])
        if not exam:
            continue
        attempts = list(db.exam_attempts.find({"examinationId": exam["_id"], "studentId": sid}).sort("attemptNumber", -1))
        active_attempt = next((att for att in attempts if att.get("status") == "in_progress"), None)
        submitted_count = sum(1 for att in attempts if att.get("status") == "submitted")
        items.append({
            "examination": {
                "id": str(exam["_id"]),
                "title": exam["title"],
                "code": exam["code"],
                "description": exam.get("description", ""),
                "subjectId": str(exam["subjectId"]),
                "examinationType": exam.get("examinationType"),
                "duration": exam["duration"],
                "totalMarks": exam["totalMarks"],
                "passingMarks": exam["passingMarks"],
                "startTime": _as_utc(exam.get("startTime")).isoformat() if exam.get("startTime") else None,
                "endTime": _as_utc(exam.get("endTime")).isoformat() if exam.get("endTime") else None,
                "status": exam["status"],
                "questionCount": len(exam.get("questionSnapshots") or []),
            },
            "attemptLimit": a.get("attemptLimit", 1),
            "attemptsUsed": submitted_count,
            "activeAttemptId": str(active_attempt["_id"]) if active_attempt else None,
            "extraTimeMinutes": a.get("extraTimeMinutes", 0),
        })
    return items


def start_or_resume_attempt(exam_id, student_user_id):
    db = get_db()
    eid = to_object_id(exam_id)
    sid = to_object_id(student_user_id)
    exam = db.examinations.find_one({"_id": eid}) if eid else None
    if not exam:
        return None, ("Examination not found.", 404)

    if exam.get("status") not in ("Published", "Ongoing"):
        return None, (f"Examination is not open for attempts (status: {exam.get('status')}).", 400)

    assignment = db.exam_assignments.find_one({"examinationId": eid, "studentId": sid})
    if not assignment or assignment.get("eligibilityStatus") != "eligible":
        return None, ("You are not eligible or not assigned to this examination.", 403)

    now = utc_now()
    start_time = _as_utc(exam.get("startTime"))
    end_time = _as_utc(exam.get("endTime"))
    if start_time and now < start_time:
        return None, ("Examination has not started yet.", 400)
    if end_time and now > end_time:
        return None, ("Examination window has closed.", 400)

    # Resume existing in-progress attempt if present
    active = db.exam_attempts.find_one({"examinationId": eid, "studentId": sid, "status": "in_progress"})
    if active:
        if now > _as_utc(active["deadline"]):
            _finalize_expired_attempt(db, active)
            return None, ("Your previous attempt deadline has expired and was auto-submitted.", 400)
        return get_attempt_state(active["_id"], sid)

    attempt_limit = int(assignment.get("attemptLimit") or exam.get("configuration", {}).get("maximumAttempts", 1))
    existing_count = db.exam_attempts.count_documents({"examinationId": eid, "studentId": sid})
    if existing_count >= attempt_limit:
        return None, ("Maximum attempt limit reached for this examination.", 403)

    snapshots = exam.get("questionSnapshots") or []
    if not snapshots:
        return None, ("Examination has no questions.", 400)

    q_ids = [str(s["questionId"]) for s in snapshots]
    config = exam.get("configuration") or {}
    if config.get("shuffleQuestions"):
        random.shuffle(q_ids)

    option_order = {}
    for s in snapshots:
        opts = s.get("options") or []
        indices = list(range(len(opts)))
        if config.get("shuffleOptions") and len(indices) > 1:
            random.shuffle(indices)
        option_order[str(s["questionId"])] = indices

    extra_min = int(assignment.get("extraTimeMinutes") or 0)
    duration_min = int(exam["duration"]) + extra_min
    deadline = now + timedelta(minutes=duration_min)
    if end_time and end_time < deadline:
        deadline = end_time

    attempt_doc = {
        "examinationId": eid,
        "studentId": sid,
        "attemptNumber": existing_count + 1,
        "questionOrder": q_ids,
        "optionOrder": option_order,
        "startedAt": now,
        "deadline": deadline,
        "submittedAt": None,
        "status": "in_progress",
        "submissionReason": None,
        "lastSavedAt": now,
    }
    res = db.exam_attempts.insert_one(attempt_doc)
    db.examination_events.insert_one({
        "attemptId": res.inserted_id,
        "eventType": "exam_started",
        "eventTime": now,
        "safeMetadata": {"attemptNumber": attempt_doc["attemptNumber"]},
        "reviewStatus": "normal",
    })
    log_audit(sid, "attempt.start", "exam_attempt", res.inserted_id, metadata={"examinationId": str(eid)})
    return get_attempt_state(res.inserted_id, sid)


def get_attempt_state(attempt_id, student_user_id):
    db = get_db()
    aid = to_object_id(attempt_id)
    sid = to_object_id(student_user_id)
    attempt = db.exam_attempts.find_one({"_id": aid, "studentId": sid}) if aid else None
    if not attempt:
        return None, ("Examination attempt not found.", 404)

    now = utc_now()
    deadline = _as_utc(attempt["deadline"])
    if attempt["status"] == "in_progress" and now > deadline:
        attempt = _finalize_expired_attempt(db, attempt)

    exam = db.examinations.find_one({"_id": attempt["examinationId"]})
    snap_map = {str(s["questionId"]): s for s in (exam.get("questionSnapshots") or [])}
    opt_orders = attempt.get("optionOrder") or {}

    ordered_questions = []
    for qid_str in (attempt.get("questionOrder") or []):
        snap = snap_map.get(qid_str)
        if snap:
            ordered_questions.append(_sanitize_snapshot_for_student(snap, opt_orders.get(qid_str)))

    saved_answers = {}
    for ans in db.student_answers.find({"attemptId": aid}):
        saved_answers[str(ans["questionId"])] = {
            "answer": ans.get("answer"),
            "markedForReview": bool(ans.get("markedForReview", False)),
            "revision": ans.get("revision", 1),
            "savedAt": _as_utc(ans.get("savedAt")).isoformat() if ans.get("savedAt") else None,
        }

    remaining_seconds = max(0, int((deadline - now).total_seconds())) if attempt["status"] == "in_progress" else 0

    return {
        "attempt": serialize_doc(attempt),
        "examination": {
            "id": str(exam["_id"]),
            "title": exam["title"],
            "code": exam["code"],
            "duration": exam["duration"],
            "totalMarks": exam["totalMarks"],
            "instructions": exam.get("instructions", ""),
        },
        "questions": ordered_questions,
        "answers": saved_answers,
        "serverTime": now.isoformat(),
        "deadline": deadline.isoformat(),
        "remainingSeconds": remaining_seconds,
    }, None


def save_student_answer(attempt_id, question_id, student_user_id, data):
    db = get_db()
    aid = to_object_id(attempt_id)
    qid = to_object_id(question_id)
    sid = to_object_id(student_user_id)
    attempt = db.exam_attempts.find_one({"_id": aid, "studentId": sid}) if aid else None
    if not attempt:
        return None, ("Attempt not found.", 404)
    if attempt.get("status") != "in_progress":
        return None, ("Attempt is already locked/submitted.", 409)

    now = utc_now()
    if now > _as_utc(attempt["deadline"]):
        _finalize_expired_attempt(db, attempt)
        return None, ("Examination deadline has expired. Answer rejected.", 409)

    revision = int(data.get("revision") or 1)
    existing = db.student_answers.find_one({"attemptId": aid, "questionId": qid})
    if existing and existing.get("revision", 0) > revision:
        return serialize_doc(existing), None

    new_rev = max(revision, (existing.get("revision", 0) + 1) if existing else 1)
    db.student_answers.update_one(
        {"attemptId": aid, "questionId": qid},
        {
            "$set": {
                "answer": data.get("answer"),
                "markedForReview": bool(data.get("markedForReview", False)),
                "revision": new_rev,
                "savedAt": now,
            }
        },
        upsert=True,
    )
    db.exam_attempts.update_one({"_id": aid}, {"$set": {"lastSavedAt": now}})
    saved = db.student_answers.find_one({"attemptId": aid, "questionId": qid})
    return serialize_doc(saved), None


def submit_attempt(attempt_id, student_user_id, reason="manual_submission"):
    db = get_db()
    aid = to_object_id(attempt_id)
    sid = to_object_id(student_user_id)
    attempt = db.exam_attempts.find_one({"_id": aid, "studentId": sid}) if aid else None
    if not attempt:
        return None, ("Attempt not found.", 404)

    # Idempotent submission: if already submitted, return existing receipt
    if attempt.get("status") == "submitted":
        result = db.results.find_one({"attemptId": aid})
        return {
            "attempt": serialize_doc(attempt),
            "alreadySubmitted": True,
            "resultStatus": result.get("status") if result else "Pending Evaluation",
            "obtainedMarks": result.get("obtainedMarks", 0) if result else 0,
            "totalMarks": result.get("totalMarks", 0) if result else 0,
            "percentage": result.get("percentage", 0) if result else 0,
            "grade": result.get("grade") if result else None,
        }, None

    now = utc_now()
    db.exam_attempts.update_one(
        {"_id": aid, "status": "in_progress"},
        {
            "$set": {
                "status": "submitted",
                "submittedAt": now,
                "submissionReason": reason,
            }
        },
    )
    db.examination_events.insert_one({
        "attemptId": aid,
        "eventType": "exam_submitted",
        "eventTime": now,
        "safeMetadata": {"reason": reason},
        "reviewStatus": "normal",
    })

    result = run_attempt_evaluation(aid)
    exam = db.examinations.find_one({"_id": attempt["examinationId"]})
    create_notification(
        sid,
        "submission_success",
        f"Submission Confirmed: {exam['title'] if exam else 'Examination'}",
        "Your examination answers have been submitted and recorded.",
    )
    log_audit(sid, "attempt.submit", "exam_attempt", aid, metadata={"reason": reason})

    updated_attempt = db.exam_attempts.find_one({"_id": aid})
    return {
        "attempt": serialize_doc(updated_attempt),
        "alreadySubmitted": False,
        "resultStatus": result.get("status") if result else "Pending Evaluation",
        "obtainedMarks": result.get("obtainedMarks", 0) if result else 0,
        "totalMarks": result.get("totalMarks", 0) if result else 0,
        "percentage": result.get("percentage", 0) if result else 0,
        "grade": result.get("grade") if result else None,
    }, None
