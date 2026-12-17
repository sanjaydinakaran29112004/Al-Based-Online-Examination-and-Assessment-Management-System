import random
from datetime import datetime, timezone
from app.database import get_db
from app.utils.helpers import utc_now, to_object_id, serialize_doc
from app.services.audit_service import log_audit
from app.services.notification_service import notify_users

VALID_EXAM_STATUSES = {
    "Draft", "Scheduled", "Published", "Ongoing", "Closed",
    "Under Evaluation", "Results Published", "Cancelled", "Archived",
}

ALLOWED_TRANSITIONS = {
    "Draft": {"Scheduled", "Published", "Cancelled", "Archived"},
    "Scheduled": {"Published", "Cancelled", "Draft"},
    "Published": {"Ongoing", "Closed", "Cancelled"},
    "Ongoing": {"Closed", "Under Evaluation"},
    "Closed": {"Under Evaluation", "Results Published"},
    "Under Evaluation": {"Results Published"},
    "Results Published": {"Archived"},
    "Cancelled": {"Archived"},
    "Archived": set(),
}


def _parse_dt(val):
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
    if isinstance(val, str) and val.strip():
        s = val.strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(s)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    return None


def _build_question_snapshots(db, subject_id, data):
    question_ids = [to_object_id(qid) for qid in (data.get("questionIds") or []) if to_object_id(qid)]
    questions = []

    if question_ids:
        q_map = {q["_id"]: q for q in db.questions.find({"_id": {"$in": question_ids}, "reviewStatus": "Approved"})}
        for qid in question_ids:
            if qid in q_map:
                questions.append(q_map[qid])
    elif data.get("autoSelectCount"):
        count = int(data["autoSelectCount"])
        query = {"subjectId": subject_id, "reviewStatus": "Approved"}
        if data.get("topic"):
            query["topic"] = data["topic"]
        if data.get("difficulty"):
            query["difficulty"] = data["difficulty"]
        pool = list(db.questions.find(query))
        if len(pool) > count:
            questions = random.sample(pool, count)
        else:
            questions = pool

    snapshots = []
    for q in questions:
        snapshots.append({
            "questionId": q["_id"],
            "topic": q.get("topic", "General"),
            "questionType": q["questionType"],
            "questionText": q["questionText"],
            "options": list(q.get("options") or []),
            "correctAnswer": q.get("correctAnswer"),
            "acceptedAnswers": list(q.get("acceptedAnswers") or []),
            "referenceAnswer": q.get("referenceAnswer", ""),
            "rubric": list(q.get("rubric") or []),
            "explanation": q.get("explanation", ""),
            "difficulty": q.get("difficulty", "Medium"),
            "marks": float(q.get("marks", 1)),
            "numericTolerance": float(q.get("numericTolerance", 0.0)),
            "section": q.get("section", "Section A"),
        })
    return snapshots


def create_examination(data, actor_id):
    db = get_db()
    title = (data.get("title") or "").strip()
    code = (data.get("code") or "").strip().upper()
    subject_id = to_object_id(data.get("subjectId"))

    if not title or not code or not subject_id:
        return None, ("Examination title, code, and subjectId are required.", 400)
    if db.examinations.find_one({"code": code}):
        return None, ("Examination code already exists.", 409)

    start_time = _parse_dt(data.get("startTime"))
    end_time = _parse_dt(data.get("endTime"))
    if start_time and end_time and end_time <= start_time:
        return None, ("End time must be after start time.", 400)

    duration = int(data.get("duration") or 60)
    if duration <= 0:
        return None, ("Duration must be positive.", 400)

    snapshots = _build_question_snapshots(db, subject_id, data)
    computed_total = sum(s["marks"] for s in snapshots) if snapshots else float(data.get("totalMarks") or 100)
    total_marks = float(data.get("totalMarks") or computed_total)
    passing_marks = float(data.get("passingMarks") or round(total_marks * 0.4, 2))
    if passing_marks > total_marks:
        return None, ("Passing marks cannot exceed total marks.", 400)

    now = utc_now()
    config = data.get("configuration") or {}
    subj_doc = db.subjects.find_one({"_id": subject_id}) or {}
    dept_id = to_object_id(data.get("departmentId")) or subj_doc.get("departmentId")
    sem_id = to_object_id(data.get("semesterId")) or subj_doc.get("semesterId")
    doc = {
        "title": title,
        "code": code,
        "description": (data.get("description") or "").strip(),
        "subjectId": subject_id,
        "departmentId": dept_id,
        "academicYearId": to_object_id(data.get("academicYearId")),
        "semesterId": sem_id,
        "semesterNumber": int(data["semesterNumber"]) if data.get("semesterNumber") else None,
        "year": (data.get("year") or "").strip() or None,
        "section": (data.get("section") or "A").strip(),
        "difficulty": (data.get("difficulty") or "Medium").strip(),
        "createdBy": to_object_id(actor_id),
        "examinationType": data.get("examinationType", "Internal Assessment"),
        "duration": duration,
        "totalMarks": total_marks,
        "passingMarks": passing_marks,
        "instructions": (data.get("instructions") or "Read all questions carefully. Answers auto-save periodically.").strip(),
        "startTime": start_time,
        "endTime": end_time,
        "questionSnapshots": snapshots,
        "configuration": {
            "shuffleQuestions": bool(config.get("shuffleQuestions", False)),
            "shuffleOptions": bool(config.get("shuffleOptions", False)),
            "negativeMarking": bool(config.get("negativeMarking", False)),
            "negativeMarkFraction": float(config.get("negativeMarkFraction", 0.25)),
            "partialCreditMcq": bool(config.get("partialCreditMcq", True)),
            "maximumAttempts": int(config.get("maximumAttempts", 1)),
            "autoSave": bool(config.get("autoSave", True)),
            "autoSubmit": bool(config.get("autoSubmit", True)),
            "allowQuestionNavigation": bool(config.get("allowQuestionNavigation", True)),
            "monitoringEnabled": bool(config.get("monitoringEnabled", True)),
            "allowAnswerReviewAfterPublish": bool(config.get("allowAnswerReviewAfterPublish", True)),
            "resultReleasePolicy": config.get("resultReleasePolicy", "manual_publish"),
            "aiEvaluationEnabled": bool(config.get("aiEvaluationEnabled", True)),
            "facultyReviewRequired": bool(config.get("facultyReviewRequired", True)),
        },
        "status": "Draft",
        "version": 1,
        "createdAt": now,
        "updatedAt": now,
    }
    res = db.examinations.insert_one(doc)
    doc["_id"] = res.inserted_id
    warnings = []
    if start_time and end_time:
        overlap = db.examinations.find_one({
            "_id": {"$ne": res.inserted_id},
            "subjectId": subject_id,
            "status": {"$in": ["Scheduled", "Published", "Ongoing"]},
            "startTime": {"$lt": end_time},
            "endTime": {"$gt": start_time},
        })
        if overlap:
            warnings.append(f"Schedule overlaps with '{overlap.get('title')}' ({overlap.get('code')}).")
    log_audit(actor_id, "examination.create", "examination", res.inserted_id)
    out = serialize_doc(doc)
    if warnings:
        out["warnings"] = warnings
    return out, None


def publish_examination(exam_id, actor_id):
    db = get_db()
    eid = to_object_id(exam_id)
    exam = db.examinations.find_one({"_id": eid}) if eid else None
    if not exam:
        return None, ("Examination not found.", 404)

    if exam.get("status") not in ("Draft", "Scheduled"):
        return None, (f"Cannot publish examination from status '{exam.get('status')}'.", 400)

    snapshots = exam.get("questionSnapshots") or []
    if not snapshots:
        return None, ("Examination must have at least one approved question before publishing.", 400)

    total_marks = sum(float(q.get("marks", 0)) for q in snapshots)
    now = utc_now()
    db.examinations.update_one(
        {"_id": eid},
        {
            "$set": {
                "status": "Published",
                "totalMarks": total_marks,
                "updatedAt": now,
            }
        },
    )
    if exam.get("subjectId"):
        attempt_limit = int((exam.get("configuration") or {}).get("maximumAttempts", 1))
        for en in db.enrollments.find({"subjectId": exam["subjectId"], "status": "active"}):
            if en.get("studentId"):
                db.exam_assignments.update_one(
                    {"examinationId": eid, "studentId": en["studentId"]},
                    {
                        "$setOnInsert": {
                            "attemptLimit": attempt_limit,
                            "extraTimeMinutes": 0,
                            "eligibilityStatus": "eligible",
                            "assignedAt": now,
                        }
                    },
                    upsert=True,
                )
    log_audit(actor_id, "examination.publish", "examination", eid)
    return serialize_doc(db.examinations.find_one({"_id": eid})), None


def assign_examination(exam_id, data, actor_id):
    db = get_db()
    eid = to_object_id(exam_id)
    exam = db.examinations.find_one({"_id": eid}) if eid else None
    if not exam:
        return None, ("Examination not found.", 404)

    student_ids = [to_object_id(sid) for sid in (data.get("studentIds") or []) if to_object_id(sid)]
    batch_ids = [to_object_id(bid) for bid in (data.get("batchIds") or []) if to_object_id(bid)]

    if batch_ids:
        batch_students = db.students.find({"batchId": {"$in": batch_ids}, "status": "active"})
        for s in batch_students:
            if s["userId"] not in student_ids:
                student_ids.append(s["userId"])

    if not student_ids and data.get("subjectId"):
        enrollments = db.enrollments.find({"subjectId": to_object_id(data["subjectId"]), "status": "active"})
        for en in enrollments:
            if en["studentId"] not in student_ids:
                student_ids.append(en["studentId"])

    if not student_ids:
        return None, ("No eligible students selected or found in specified batches.", 400)

    attempt_limit = int(data.get("attemptLimit") or exam.get("configuration", {}).get("maximumAttempts", 1))
    extra_time = int(data.get("extraTimeMinutes") or 0)
    now = utc_now()
    assigned_count = 0

    for sid in student_ids:
        db.exam_assignments.update_one(
            {"examinationId": eid, "studentId": sid},
            {
                "$set": {
                    "attemptLimit": attempt_limit,
                    "extraTimeMinutes": extra_time,
                    "eligibilityStatus": "eligible",
                    "assignedAt": now,
                }
            },
            upsert=True,
        )
        assigned_count += 1

    notify_users(
        student_ids,
        "exam_assigned",
        f"New Examination Assigned: {exam['title']}",
        f"You have been assigned to {exam['title']} ({exam['code']}).",
    )
    log_audit(actor_id, "examination.assign", "examination", eid, metadata={"assignedCount": assigned_count})
    return {"assignedCount": assigned_count}, None
