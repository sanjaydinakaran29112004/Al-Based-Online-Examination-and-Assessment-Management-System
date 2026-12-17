import random
from flask import Blueprint, request
from database import get_db
from middleware.auth import role_required, get_current_user
from ai.adaptive_assessment import next_adaptive_difficulty
from services.evaluation_service import evaluate_objective_question, OBJECTIVE_TYPES
from utils.helpers import api_response, api_error, to_object_id, serialize_doc, utc_now

practice_bp = Blueprint("practice", __name__, url_prefix="/api/v1/practice")


def _pick_practice_question(db, subject_id, topic, difficulty, exclude_ids):
    query = {
        "reviewStatus": "Approved",
        "questionType": {"$in": list(OBJECTIVE_TYPES)},
        "_id": {"$nin": exclude_ids},
    }
    if subject_id:
        query["subjectId"] = subject_id
    if topic:
        query["topic"] = topic

    # Try exact difficulty first, then relax
    pool = list(db.questions.find({**query, "difficulty": difficulty}))
    if not pool:
        pool = list(db.questions.find(query))
    if not pool:
        return None
    q = random.choice(pool)
    return {
        "questionId": str(q["_id"]),
        "topic": q.get("topic", "General"),
        "questionType": q["questionType"],
        "questionText": q["questionText"],
        "options": q.get("options", []),
        "difficulty": q.get("difficulty", "Medium"),
        "marks": float(q.get("marks", 1)),
    }


@practice_bp.route("/start", methods=["POST"])
@role_required("student")
def start_practice():
    db = get_db()
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    subject_id = to_object_id(data.get("subjectId"))
    topic = (data.get("topic") or "").strip() or None
    initial_diff = "Medium"

    first_q = _pick_practice_question(db, subject_id, topic, initial_diff, [])
    if not first_q:
        return api_error("No approved objective questions available for practice in this selection.", 404)

    now = utc_now()
    session_doc = {
        "studentId": to_object_id(user["_id"]),
        "subjectId": subject_id,
        "topic": topic,
        "currentDifficulty": initial_diff,
        "questions": [to_object_id(first_q["questionId"])],
        "responses": [],
        "score": {"correct": 0, "total": 0},
        "status": "active",
        "createdAt": now,
    }
    res = db.practice_sessions.insert_one(session_doc)
    return api_response({
        "sessionId": str(res.inserted_id),
        "currentDifficulty": initial_diff,
        "question": first_q,
    }, "Adaptive practice session started", 201)


@practice_bp.route("/<session_id>", methods=["GET"])
@role_required("student")
def get_practice_session(session_id):
    db = get_db()
    user = get_current_user()
    sid = to_object_id(session_id)
    session = db.practice_sessions.find_one({"_id": sid, "studentId": to_object_id(user["_id"])}) if sid else None
    if not session:
        return api_error("Practice session not found.", 404)
    return api_response(serialize_doc(session), "Practice session retrieved")


@practice_bp.route("/<session_id>/answer", methods=["POST"])
@role_required("student")
def submit_practice_answer(session_id):
    db = get_db()
    user = get_current_user()
    sid = to_object_id(session_id)
    session = db.practice_sessions.find_one({"_id": sid, "studentId": to_object_id(user["_id"])}) if sid else None
    if not session or session.get("status") != "active":
        return api_error("Active practice session not found.", 404)

    data = request.get_json(silent=True) or {}
    qid = to_object_id(data.get("questionId"))
    q = db.questions.find_one({"_id": qid}) if qid else None
    if not q:
        return api_error("Question not found.", 404)

    awarded, breakdown = evaluate_objective_question(q, data.get("answer"), {"negativeMarking": False, "partialCreditMcq": False})
    is_correct = bool(breakdown.get("isCorrect"))

    responses = list(session.get("responses") or [])
    responses.append({
        "questionId": qid,
        "difficulty": q.get("difficulty", "Medium"),
        "isCorrect": is_correct,
        "answeredAt": utc_now(),
    })

    outcomes = [r["isCorrect"] for r in responses]
    new_diff = next_adaptive_difficulty(session.get("currentDifficulty", "Medium"), outcomes)

    correct_cnt = sum(1 for r in responses if r["isCorrect"])
    total_cnt = len(responses)

    asked_ids = list(session.get("questions") or [])
    next_q = _pick_practice_question(db, session.get("subjectId"), session.get("topic"), new_diff, asked_ids)
    if next_q:
        asked_ids.append(to_object_id(next_q["questionId"]))

    db.practice_sessions.update_one(
        {"_id": sid},
        {
            "$set": {
                "currentDifficulty": new_diff,
                "questions": asked_ids,
                "responses": responses,
                "score": {"correct": correct_cnt, "total": total_cnt},
            }
        },
    )

    return api_response({
        "isCorrect": is_correct,
        "correctAnswer": q.get("correctAnswer"),
        "explanation": q.get("explanation", ""),
        "previousDifficulty": session.get("currentDifficulty"),
        "nextDifficulty": new_diff,
        "score": {"correct": correct_cnt, "total": total_cnt},
        "nextQuestion": next_q,
    }, "Practice answer evaluated")


@practice_bp.route("/<session_id>/complete", methods=["POST"])
@role_required("student")
def complete_practice(session_id):
    db = get_db()
    user = get_current_user()
    sid = to_object_id(session_id)
    session = db.practice_sessions.find_one({"_id": sid, "studentId": to_object_id(user["_id"])}) if sid else None
    if not session:
        return api_error("Practice session not found.", 404)
    db.practice_sessions.update_one({"_id": sid}, {"$set": {"status": "completed", "completedAt": utc_now()}})
    return api_response(serialize_doc(db.practice_sessions.find_one({"_id": sid})), "Practice session completed")


@practice_bp.route("/history", methods=["GET"])
@role_required("student")
def practice_history():
    db = get_db()
    user = get_current_user()
    sessions = list(db.practice_sessions.find({"studentId": to_object_id(user["_id"])}).sort("createdAt", -1).limit(30))
    return api_response(serialize_doc(sessions), "Practice history retrieved")
