from typing import Optional
from fastapi import APIRouter, Depends, Request
from fastapi.concurrency import run_in_threadpool
from app.ai.answer_evaluator import evaluate_descriptive_answer, validate_scoring_against_human
from app.ai.difficulty_predictor import get_model_status, predict_difficulty
from app.ai.evaluate_model import get_saved_evaluation_report
from app.ai.preprocess import extract_text_from_file
from app.ai.question_generator import generate_questions_from_material
from app.config import Settings
from app.database import get_db
from app.dependencies.auth import require_roles
from app.schemas.common import (
    AIApproveQuestionsRequest,
    DifficultyPredictRequest,
    EvaluateAnswerRequest,
    ValidateScoringRequest,
)
from app.services.audit_service import log_audit
from app.services.question_service import create_question
from app.utils.helpers import api_error, api_response, to_object_id, utc_now

router = APIRouter(prefix="/api/v1/ai", tags=["AI & NLP"])


@router.post("/questions/generate")
async def generate_questions(request: Request, user: dict = Depends(require_roles("admin", "faculty"))):
    max_bytes = getattr(request.app.state, "max_content_length", Settings.MAX_CONTENT_LENGTH)
    content_type = request.headers.get("content-type", "")

    if "multipart/form-data" in content_type:
        form = await request.form()
        subject_id = form.get("subjectId")
        topic = form.get("topic", "General")
        q_type = form.get("questionType", "mixed")
        count = int(form.get("count", 5))
        difficulty = form.get("difficulty", "Medium")
        marks = float(form.get("marks", 1))
        text = form.get("text", "")
        source_ref = "direct_text"

        upload = form.get("file")
        if upload is not None and getattr(upload, "filename", ""):
            raw = await upload.read()
            extracted, err = extract_text_from_file(upload.filename, raw, max_bytes=max_bytes)
            if err:
                return api_error(err, 400)
            text = extracted
            source_ref = upload.filename
    else:
        data = await request.json() if await request.body() else {}
        subject_id = data.get("subjectId")
        topic = data.get("topic", "General")
        q_type = data.get("questionType", "mixed")
        count = int(data.get("count", 5))
        difficulty = data.get("difficulty", "Medium")
        marks = float(data.get("marks", 1))
        text = data.get("text", "")
        source_ref = "direct_text"

    if not text or len(str(text).strip()) < 30:
        return api_error("Please provide at least 30 characters of learning material.", 400)

    candidates, err = await run_in_threadpool(
        generate_questions_from_material,
        text=str(text),
        subject_id=subject_id,
        topic=str(topic),
        question_type=str(q_type),
        count=count,
        difficulty=str(difficulty),
        marks=marks,
    )
    if err:
        return api_error(err, 400)

    db = get_db()
    job_doc = {
        "facultyId": to_object_id(user["_id"]),
        "subjectId": to_object_id(subject_id),
        "sourceReference": source_ref,
        "generationConfig": {
            "topic": topic,
            "questionType": q_type,
            "count": count,
            "difficulty": difficulty,
            "marks": marks,
        },
        "generatedQuestions": candidates,
        "status": "pending_review",
        "createdAt": utc_now(),
    }
    res = db.question_generation_jobs.insert_one(job_doc)
    log_audit(user["_id"], "ai.questions_generate", "question_generation_job", res.inserted_id, metadata={"count": len(candidates)})

    return api_response(
        {"jobId": str(res.inserted_id), "questions": candidates, "method": "NLP-based template generation"},
        f"Generated {len(candidates)} candidate questions for faculty review",
        200,
    )


@router.get("/questions/jobs")
def list_pending_generation_jobs(
    subjectId: Optional[str] = None,
    user: dict = Depends(require_roles("admin", "faculty")),
):
    db = get_db()
    query = {"status": "pending_review"}
    if str(user.get("role") or "").lower() == "faculty":
        query["facultyId"] = to_object_id(user["_id"])
    if subjectId and to_object_id(subjectId):
        query["subjectId"] = to_object_id(subjectId)
    jobs = list(db.question_generation_jobs.find(query).sort("createdAt", -1).limit(5))
    return api_response(serialize_doc(jobs), "Pending AI question generation jobs retrieved")


@router.post("/questions/approve")
def approve_generated_questions(body: AIApproveQuestionsRequest, user: dict = Depends(require_roles("admin", "faculty"))):
    questions = body.questions
    if not questions:
        return api_error("A non-empty list of reviewed questions is required.", 400)

    db = get_db()
    saved = []
    errors = []
    subject_ids = set()
    for idx, q in enumerate(questions):
        payload = dict(q)
        payload["creationSource"] = "nlp_generated"
        payload["reviewStatus"] = q.get("reviewStatus", "Approved")
        if payload.get("subjectId") and to_object_id(payload["subjectId"]):
            subject_ids.add(to_object_id(payload["subjectId"]))
        doc, err = create_question(payload, user["_id"])
        if err:
            errors.append({"index": idx, "error": err[0]})
        else:
            saved.append(doc)

    if saved and subject_ids:
        job_filter = {"status": "pending_review", "subjectId": {"$in": list(subject_ids)}}
        if str(user.get("role") or "").lower() == "faculty":
            job_filter["facultyId"] = to_object_id(user["_id"])
        db.question_generation_jobs.update_many(job_filter, {"$set": {"status": "approved"}})

    return api_response({"saved": saved, "errors": errors}, f"Saved {len(saved)} reviewed questions to bank", 201)


@router.post("/difficulty/predict", dependencies=[Depends(require_roles("admin", "faculty"))])
async def predict_question_difficulty(body: DifficultyPredictRequest):
    if not body.questionText:
        return api_error("questionText is required.", 400)
    result = await run_in_threadpool(predict_difficulty, body.model_dump())
    return api_response(result, "Difficulty suggestion generated")


@router.post("/answers/evaluate", dependencies=[Depends(require_roles("admin", "faculty"))])
async def evaluate_answer_preview(body: EvaluateAnswerRequest):
    result = await run_in_threadpool(
        evaluate_descriptive_answer,
        student_answer=body.studentAnswer or "",
        reference_answer=body.referenceAnswer or "",
        accepted_answers=body.acceptedAnswers,
        required_concepts=body.requiredConcepts,
        rubric=body.rubric,
        max_marks=float(body.maxMarks or 5.0),
    )
    return api_response(result, "AI-assisted descriptive evaluation completed")


@router.post("/answers/validate", dependencies=[Depends(require_roles("admin", "faculty"))])
async def validate_ai_scoring(body: ValidateScoringRequest):
    report = await run_in_threadpool(validate_scoring_against_human, body.examples, float(body.tolerance or 0.5))
    return api_response(report, "AI evaluation validation completed")


@router.get("/models", dependencies=[Depends(require_roles("admin", "faculty"))])
def list_models(request: Request):
    model_dir = getattr(request.app.state, "model_dir", Settings.MODEL_DIR)
    status = get_model_status()
    report = get_saved_evaluation_report(model_dir)
    return api_response({"status": status, "registry": report.get("registry")}, "AI model status retrieved")


@router.get("/models/metrics", dependencies=[Depends(require_roles("admin", "faculty"))])
def get_model_metrics(request: Request):
    model_dir = getattr(request.app.state, "model_dir", Settings.MODEL_DIR)
    report = get_saved_evaluation_report(model_dir)
    return api_response(report, "AI model metrics retrieved")
