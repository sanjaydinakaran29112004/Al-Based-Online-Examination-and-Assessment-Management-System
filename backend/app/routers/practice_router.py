import random
from fastapi import APIRouter, Depends
from app.ai.adaptive_assessment import next_adaptive_difficulty
from app.database import get_db
from app.dependencies.auth import require_roles
from app.schemas.common import PracticeAnswerRequest, PracticeStartRequest
from app.services.evaluation_service import OBJECTIVE_TYPES, evaluate_objective_question
from app.utils.helpers import api_error, api_response, serialize_doc, to_object_id, utc_now

router = APIRouter(prefix="/api/v1/practice", tags=["Adaptive Practice"])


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


@router.get("/history")
def practice_history(user: dict = Depends(require_roles("student"))):
    db = get_db()
    sessions = list(db.practice_sessions.find({"studentId": to_object_id(user["_id"])}).sort("createdAt", -1).limit(30))
    return api_response(serialize_doc(sessions), "Practice history retrieved")


@router.post("/start")
def start_practice(body: PracticeStartRequest = PracticeStartRequest(), user: dict = Depends(require_roles("student"))):
    db = get_db()
    subject_id = to_object_id(body.subjectId)
    topic = (body.topic or "").strip() or None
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


@router.get("/{session_id}")
def get_practice_session(session_id: str, user: dict = Depends(require_roles("student"))):
    db = get_db()
    sid = to_object_id(session_id)
    session = db.practice_sessions.find_one({"_id": sid, "studentId": to_object_id(user["_id"])}) if sid else None
    if not session:
        return api_error("Practice session not found.", 404)
    return api_response(serialize_doc(session), "Practice session retrieved")


@router.post("/{session_id}/answer")
def submit_practice_answer(session_id: str, body: PracticeAnswerRequest, user: dict = Depends(require_roles("student"))):
    db = get_db()
    sid = to_object_id(session_id)
    session = db.practice_sessions.find_one({"_id": sid, "studentId": to_object_id(user["_id"])}) if sid else None
    if not session or session.get("status") != "active":
        return api_error("Active practice session not found.", 404)

    qid = to_object_id(body.questionId)
    q = db.questions.find_one({"_id": qid}) if qid else None
    if not q:
        return api_error("Question not found.", 404)

    _, breakdown = evaluate_objective_question(q, body.answer, {"negativeMarking": False, "partialCreditMcq": False})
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


@router.post("/{session_id}/complete")
def complete_practice(session_id: str, user: dict = Depends(require_roles("student"))):
    db = get_db()
    sid = to_object_id(session_id)
    session = db.practice_sessions.find_one({"_id": sid, "studentId": to_object_id(user["_id"])}) if sid else None
    if not session:
        return api_error("Practice session not found.", 404)
    db.practice_sessions.update_one({"_id": sid}, {"$set": {"status": "completed", "completedAt": utc_now()}})
    return api_response(serialize_doc(db.practice_sessions.find_one({"_id": sid})), "Practice session completed")
