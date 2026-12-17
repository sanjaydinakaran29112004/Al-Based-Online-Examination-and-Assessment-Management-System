import re
from app.database import get_db
from app.ai.answer_evaluator import evaluate_descriptive_answer
from app.utils.helpers import utc_now, to_object_id, serialize_doc
from app.services.audit_service import log_audit

OBJECTIVE_TYPES = {"single_mcq", "multiple_mcq", "true_false", "fill_blank", "numerical"}


def calculate_grade(percentage):
    if percentage >= 90:
        return "A+"
    if percentage >= 80:
        return "A"
    if percentage >= 70:
        return "B+"
    if percentage >= 60:
        return "B"
    if percentage >= 50:
        return "C"
    if percentage >= 40:
        return "D"
    return "F"


def _normalize_str(val):
    return re.sub(r"\s+", " ", str(val or "").strip()).lower()


def evaluate_objective_question(snapshot, student_answer, exam_config):
    q_type = snapshot["questionType"]
    max_marks = float(snapshot.get("marks", 1))
    neg_enabled = bool(exam_config.get("negativeMarking", False))
    neg_fraction = float(exam_config.get("negativeMarkFraction", 0.25))

    is_unanswered = (
        student_answer is None
        or (isinstance(student_answer, str) and not student_answer.strip())
        or (isinstance(student_answer, list) and len(student_answer) == 0)
    )
    if is_unanswered:
        return 0.0, {"reason": "Unanswered", "isCorrect": False, "unanswered": True}

    correct = snapshot.get("correctAnswer")
    awarded = 0.0
    is_correct = False
    reason = ""

    if q_type in ("single_mcq", "true_false"):
        if _normalize_str(student_answer) == _normalize_str(correct):
            awarded = max_marks
            is_correct = True
            reason = "Exact match with approved answer."
        else:
            awarded = -round(max_marks * neg_fraction, 2) if neg_enabled else 0.0
            reason = "Incorrect option selected."

    elif q_type == "multiple_mcq":
        correct_set = {_normalize_str(x) for x in (correct if isinstance(correct, list) else [correct]) if x is not None}
        ans_set = {_normalize_str(x) for x in (student_answer if isinstance(student_answer, list) else [student_answer]) if x is not None}
        if ans_set == correct_set and correct_set:
            awarded = max_marks
            is_correct = True
            reason = "All correct options selected."
        elif exam_config.get("partialCreditMcq", True) and correct_set and ans_set.issubset(correct_set):
            awarded = round(max_marks * (len(ans_set) / len(correct_set)), 2)
            reason = f"Partial credit ({len(ans_set)}/{len(correct_set)} correct options)."
        else:
            awarded = -round(max_marks * neg_fraction, 2) if neg_enabled else 0.0
            reason = "Incorrect or extra option(s) selected."

    elif q_type == "fill_blank":
        accepted = [_normalize_str(correct)] + [_normalize_str(a) for a in (snapshot.get("acceptedAnswers") or [])]
        accepted = [a for a in accepted if a]
        if _normalize_str(student_answer) in accepted:
            awarded = max_marks
            is_correct = True
            reason = "Matched approved answer."
        else:
            awarded = -round(max_marks * neg_fraction, 2) if neg_enabled else 0.0
            reason = "Did not match approved answer."

    elif q_type == "numerical":
        try:
            stu_num = float(re.sub(r"[^0-9.\-+eE]", "", str(student_answer)))
            cor_num = float(re.sub(r"[^0-9.\-+eE]", "", str(correct)))
            tol = float(snapshot.get("numericTolerance", 0.0))
            if abs(stu_num - cor_num) <= tol:
                awarded = max_marks
                is_correct = True
                reason = f"Within tolerance ({tol})."
            else:
                awarded = -round(max_marks * neg_fraction, 2) if neg_enabled else 0.0
                reason = "Numerical value outside tolerance."
        except (ValueError, TypeError):
            awarded = 0.0
            reason = "Invalid numerical format."

    return round(awarded, 2), {"reason": reason, "isCorrect": is_correct, "unanswered": False}


def run_attempt_evaluation(attempt_id):
    """
    Evaluates objective questions deterministically and runs AI-assisted
    provisional evaluation on descriptive/short-answer questions.
    Creates evaluation records and a provisional/finalized result.
    """
    db = get_db()
    aid = to_object_id(attempt_id)
    attempt = db.exam_attempts.find_one({"_id": aid})
    if not attempt:
        return None

    exam = db.examinations.find_one({"_id": attempt["examinationId"]})
    if not exam:
        return None

    snapshots = exam.get("questionSnapshots") or []
    answers = {str(a["questionId"]): a.get("answer") for a in db.student_answers.find({"attemptId": aid})}
    exam_config = exam.get("configuration") or {}
    now = utc_now()
    has_descriptive = False

    for snap in snapshots:
        qid = snap["questionId"]
        q_type = snap["questionType"]
        max_marks = float(snap.get("marks", 1))
        stu_ans = answers.get(str(qid))

        if q_type in OBJECTIVE_TYPES:
            awarded, breakdown = evaluate_objective_question(snap, stu_ans, exam_config)
            eval_doc = {
                "attemptId": aid,
                "questionId": qid,
                "maximumMarks": max_marks,
                "objectiveMarks": awarded,
                "aiSuggestedMarks": None,
                "facultyApprovedMarks": awarded,
                "scoringBreakdown": breakdown,
                "evaluationComments": breakdown.get("reason", ""),
                "evaluatedBy": "system_objective",
                "evaluationStatus": "approved",
                "evaluatedAt": now,
            }
        else:
            has_descriptive = True
            ai_res = evaluate_descriptive_answer(
                student_answer=stu_ans or "",
                reference_answer=snap.get("referenceAnswer", ""),
                accepted_answers=snap.get("acceptedAnswers"),
                required_concepts=snap.get("rubric"),
                rubric=snap.get("rubric"),
                max_marks=max_marks,
            )
            eval_doc = {
                "attemptId": aid,
                "questionId": qid,
                "maximumMarks": max_marks,
                "objectiveMarks": None,
                "aiSuggestedMarks": ai_res["suggestedMarks"],
                "facultyApprovedMarks": None,
                "scoringBreakdown": ai_res,
                "evaluationComments": ai_res.get("explanation", ""),
                "evaluatedBy": "ai_provisional",
                "evaluationStatus": "pending_review",
                "evaluatedAt": now,
            }

        db.evaluations.update_one(
            {"attemptId": aid, "questionId": qid},
            {"$set": eval_doc},
            upsert=True,
        )

    result = recompute_attempt_result(aid, exam, initial_status="Pending Evaluation" if has_descriptive else "Finalized")
    return result


def recompute_attempt_result(attempt_id, exam=None, initial_status=None):
    db = get_db()
    aid = to_object_id(attempt_id)
    attempt = db.exam_attempts.find_one({"_id": aid})
    if not attempt:
        return None
    if exam is None:
        exam = db.examinations.find_one({"_id": attempt["examinationId"]})

    snapshots = {str(s["questionId"]): s for s in (exam.get("questionSnapshots") or [])}
    evals = list(db.evaluations.find({"attemptId": aid}))
    answers = {str(a["questionId"]): a.get("answer") for a in db.student_answers.find({"attemptId": aid})}

    total_marks = float(exam.get("totalMarks") or sum(float(s.get("marks", 0)) for s in snapshots.values()))
    obtained = 0.0
    objective_marks = 0.0
    descriptive_marks = 0.0
    correct_count = 0
    incorrect_count = 0
    unanswered_count = 0
    pending_review_count = 0

    topic_map = {}
    section_map = {}

    for qid_str, snap in snapshots.items():
        ev = next((e for e in evals if str(e["questionId"]) == qid_str), None)
        max_m = float(snap.get("marks", 1))
        topic = snap.get("topic", "General")
        section = snap.get("section", "Section A")

        topic_map.setdefault(topic, {"topic": topic, "totalMarks": 0.0, "obtainedMarks": 0.0})
        topic_map[topic]["totalMarks"] += max_m
        section_map.setdefault(section, {"section": section, "totalMarks": 0.0, "obtainedMarks": 0.0})
        section_map[section]["totalMarks"] += max_m

        ans = answers.get(qid_str)
        if ans is None or (isinstance(ans, str) and not ans.strip()) or (isinstance(ans, list) and len(ans) == 0):
            unanswered_count += 1

        if ev:
            if ev.get("evaluationStatus") == "pending_review":
                pending_review_count += 1
            marks = ev.get("facultyApprovedMarks")
            if marks is None:
                marks = ev.get("aiSuggestedMarks") if ev.get("aiSuggestedMarks") is not None else 0.0
            marks = float(marks)
            obtained += marks
            if snap["questionType"] in OBJECTIVE_TYPES:
                objective_marks += marks
                if ev.get("scoringBreakdown", {}).get("isCorrect"):
                    correct_count += 1
                elif not ev.get("scoringBreakdown", {}).get("unanswered"):
                    incorrect_count += 1
            else:
                descriptive_marks += marks
                if marks >= max_m * 0.5:
                    correct_count += 1
                elif ans:
                    incorrect_count += 1

            topic_map[topic]["obtainedMarks"] += marks
            section_map[section]["obtainedMarks"] += marks

    obtained = round(max(0.0, obtained), 2)
    percentage = round((obtained / total_marks) * 100.0, 2) if total_marks > 0 else 0.0
    passing_marks = float(exam.get("passingMarks") or 0.0)
    pass_status = "Pass" if obtained >= passing_marks else "Fail"

    existing_result = db.results.find_one({"attemptId": aid})
    status = initial_status or (
        "Pending Evaluation" if pending_review_count > 0 else (existing_result.get("status") if existing_result else "Finalized")
    )

    result_doc = {
        "examinationId": exam["_id"],
        "attemptId": aid,
        "studentId": attempt["studentId"],
        "subjectId": exam.get("subjectId"),
        "totalMarks": total_marks,
        "obtainedMarks": obtained,
        "objectiveMarks": round(objective_marks, 2),
        "descriptiveMarks": round(descriptive_marks, 2),
        "percentage": percentage,
        "grade": calculate_grade(percentage),
        "passStatus": pass_status,
        "correctAnswers": correct_count,
        "incorrectAnswers": incorrect_count,
        "unansweredQuestions": unanswered_count,
        "topicBreakdown": list(topic_map.values()),
        "sectionBreakdown": list(section_map.values()),
        "status": status,
        "publishedAt": existing_result.get("publishedAt") if existing_result else None,
        "version": (existing_result.get("version", 0) + 1) if existing_result else 1,
        "updatedAt": utc_now(),
    }
    db.results.update_one({"attemptId": aid}, {"$set": result_doc}, upsert=True)
    return serialize_doc(db.results.find_one({"attemptId": aid}))
