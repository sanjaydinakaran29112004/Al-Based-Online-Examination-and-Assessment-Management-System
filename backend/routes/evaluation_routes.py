from flask import Blueprint, request
from database import get_db
from middleware.auth import role_required, get_current_user, is_faculty_owner
from services.evaluation_service import recompute_attempt_result
from services.audit_service import log_audit
from utils.helpers import api_response, api_error, paginate_params, to_object_id, serialize_doc, utc_now

evaluation_bp = Blueprint("evaluations", __name__, url_prefix="/api/v1")


@evaluation_bp.route("/faculty/evaluations", methods=["GET"])
@role_required("admin", "faculty")
def list_faculty_evaluations():
    db = get_db()
    user = get_current_user()
    page, limit, skip = paginate_params(request.args)
    query = {"status": "submitted"}
    if user["role"] == "faculty":
        fac_exam_ids = [e["_id"] for e in db.examinations.find({"createdBy": to_object_id(user["_id"])}, {"_id": 1})]
        query["examinationId"] = {"$in": fac_exam_ids}
    if request.args.get("examinationId"):
        req_eid = to_object_id(request.args.get("examinationId"))
        if user["role"] == "faculty" and req_eid not in query.get("examinationId", {}).get("$in", []):
            return api_error("You do not have permission to view evaluations for this examination.", 403)
        query["examinationId"] = req_eid

    total = db.exam_attempts.count_documents(query)
    attempts = list(db.exam_attempts.find(query).sort("submittedAt", -1).skip(skip).limit(limit))

    exam_ids = list({a["examinationId"] for a in attempts})
    stu_ids = list({a["studentId"] for a in attempts})
    exams = {e["_id"]: e for e in db.examinations.find({"_id": {"$in": exam_ids}})}
    students = {u["_id"]: u for u in db.users.find({"_id": {"$in": stu_ids}}, {"passwordHash": 0})}
    results = {r["attemptId"]: r for r in db.results.find({"attemptId": {"$in": [a["_id"] for a in attempts]}})}

    items = []
    for a in attempts:
        ex = exams.get(a["examinationId"], {})
        stu = students.get(a["studentId"], {})
        res = results.get(a["_id"], {})
        pending_count = db.evaluations.count_documents({"attemptId": a["_id"], "evaluationStatus": "pending_review"})
        items.append({
            "attemptId": str(a["_id"]),
            "examinationId": str(a["examinationId"]),
            "examinationTitle": ex.get("title", ""),
            "examinationCode": ex.get("code", ""),
            "studentId": str(a["studentId"]),
            "studentName": stu.get("fullName", ""),
            "studentEmail": stu.get("email", ""),
            "submittedAt": a.get("submittedAt").isoformat() if a.get("submittedAt") else None,
            "pendingReviewCount": pending_count,
            "obtainedMarks": res.get("obtainedMarks", 0),
            "totalMarks": res.get("totalMarks", ex.get("totalMarks", 0)),
            "resultStatus": res.get("status", "Pending Evaluation"),
        })

    return api_response(
        items,
        "Evaluations list retrieved",
        meta={"page": page, "limit": limit, "total": total, "totalPages": max(1, (total + limit - 1) // limit)},
    )


@evaluation_bp.route("/evaluations/attempts/<attempt_id>", methods=["GET"])
@role_required("admin", "faculty")
def get_attempt_for_evaluation(attempt_id):
    db = get_db()
    aid = to_object_id(attempt_id)
    attempt = db.exam_attempts.find_one({"_id": aid}) if aid else None
    if not attempt:
        return api_error("Attempt not found.", 404)

    exam = db.examinations.find_one({"_id": attempt["examinationId"]})
    if not is_faculty_owner(get_current_user(), exam.get("createdBy") if exam else None):
        return api_error("You do not have permission to evaluate this attempt.", 403)
    student = db.users.find_one({"_id": attempt["studentId"]}, {"passwordHash": 0})
    answers = {str(a["questionId"]): a for a in db.student_answers.find({"attemptId": aid})}
    evals = {str(e["questionId"]): e for e in db.evaluations.find({"attemptId": aid})}
    result = db.results.find_one({"attemptId": aid})

    questions_detail = []
    for snap in (exam.get("questionSnapshots") or []):
        qid_str = str(snap["questionId"])
        ans = answers.get(qid_str)
        ev = evals.get(qid_str)
        questions_detail.append({
            "questionId": qid_str,
            "topic": snap.get("topic"),
            "questionType": snap.get("questionType"),
            "questionText": snap.get("questionText"),
            "options": snap.get("options", []),
            "correctAnswer": snap.get("correctAnswer"),
            "referenceAnswer": snap.get("referenceAnswer", ""),
            "rubric": snap.get("rubric", []),
            "maximumMarks": snap.get("marks", 1),
            "studentAnswer": ans.get("answer") if ans else None,
            "evaluation": serialize_doc(ev) if ev else None,
        })

    return api_response({
        "attempt": serialize_doc(attempt),
        "examination": {"id": str(exam["_id"]), "title": exam["title"], "code": exam["code"], "totalMarks": exam["totalMarks"]},
        "student": serialize_doc(student),
        "questions": questions_detail,
        "result": serialize_doc(result),
    }, "Attempt evaluation workspace loaded")


@evaluation_bp.route("/evaluations/<eval_id>", methods=["PATCH"])
@role_required("admin", "faculty")
def update_evaluation(eval_id):
    db = get_db()
    user = get_current_user()
    eid = to_object_id(eval_id)
    ev = db.evaluations.find_one({"_id": eid}) if eid else None
    if not ev:
        return api_error("Evaluation record not found.", 404)
    att = db.exam_attempts.find_one({"_id": ev["attemptId"]})
    ex = db.examinations.find_one({"_id": att["examinationId"]}) if att else None
    if not is_faculty_owner(user, ex.get("createdBy") if ex else None):
        return api_error("You do not have permission to modify this evaluation.", 403)

    data = request.get_json(silent=True) or {}
    max_marks = float(ev.get("maximumMarks", 1))
    updates = {"evaluatedBy": str(user["_id"]), "evaluatedAt": utc_now()}

    if "facultyApprovedMarks" in data and data["facultyApprovedMarks"] is not None:
        marks = float(data["facultyApprovedMarks"])
        if marks < 0 or marks > max_marks:
            return api_error(f"Awarded marks must be between 0 and {max_marks}.", 400)
        updates["facultyApprovedMarks"] = round(marks, 2)
        updates["evaluationStatus"] = "approved"

    if "evaluationComments" in data:
        updates["evaluationComments"] = str(data["evaluationComments"])
    if "markChangeReason" in data:
        updates["markChangeReason"] = str(data["markChangeReason"])

    db.evaluations.update_one({"_id": eid}, {"$set": updates})
    recompute_attempt_result(ev["attemptId"])
    log_audit(user["_id"], "evaluation.update", "evaluation", eid, metadata={"marks": updates.get("facultyApprovedMarks")})
    return api_response(serialize_doc(db.evaluations.find_one({"_id": eid})), "Evaluation updated")


@evaluation_bp.route("/evaluations/<eval_id>/approve", methods=["POST"])
@role_required("admin", "faculty")
def approve_evaluation(eval_id):
    db = get_db()
    user = get_current_user()
    eid = to_object_id(eval_id)
    ev = db.evaluations.find_one({"_id": eid}) if eid else None
    if not ev:
        return api_error("Evaluation record not found.", 404)
    att = db.exam_attempts.find_one({"_id": ev["attemptId"]})
    ex = db.examinations.find_one({"_id": att["examinationId"]}) if att else None
    if not is_faculty_owner(user, ex.get("createdBy") if ex else None):
        return api_error("You do not have permission to modify this evaluation.", 403)

    marks = ev.get("facultyApprovedMarks")
    if marks is None:
        marks = ev.get("aiSuggestedMarks") if ev.get("aiSuggestedMarks") is not None else ev.get("objectiveMarks", 0.0)

    db.evaluations.update_one(
        {"_id": eid},
        {
            "$set": {
                "facultyApprovedMarks": float(marks),
                "evaluationStatus": "approved",
                "evaluatedBy": str(user["_id"]),
                "evaluatedAt": utc_now(),
            }
        },
    )
    recompute_attempt_result(ev["attemptId"])
    log_audit(user["_id"], "evaluation.approve", "evaluation", eid)
    return api_response(serialize_doc(db.evaluations.find_one({"_id": eid})), "Evaluation approved")


@evaluation_bp.route("/evaluations/attempts/<attempt_id>/finalize", methods=["POST"])
@role_required("admin", "faculty")
def finalize_attempt_evaluation(attempt_id):
    db = get_db()
    user = get_current_user()
    aid = to_object_id(attempt_id)
    att = db.exam_attempts.find_one({"_id": aid}) if aid else None
    if not att:
        return api_error("Attempt not found.", 404)
    ex = db.examinations.find_one({"_id": att["examinationId"]})
    if not is_faculty_owner(user, ex.get("createdBy") if ex else None):
        return api_error("You do not have permission to finalize this evaluation.", 403)

    # Approve any remaining provisional AI evaluations using their suggested marks if faculty finalizes
    for ev in db.evaluations.find({"attemptId": aid, "evaluationStatus": "pending_review"}):
        fallback = ev.get("aiSuggestedMarks") if ev.get("aiSuggestedMarks") is not None else 0.0
        db.evaluations.update_one(
            {"_id": ev["_id"]},
            {"$set": {"facultyApprovedMarks": float(fallback), "evaluationStatus": "approved", "evaluatedBy": str(user["_id"]), "evaluatedAt": utc_now()}},
        )

    result = recompute_attempt_result(aid, initial_status="Finalized")
    log_audit(user["_id"], "evaluation.finalize", "exam_attempt", aid)
    return api_response(result, "Attempt evaluation finalized")
