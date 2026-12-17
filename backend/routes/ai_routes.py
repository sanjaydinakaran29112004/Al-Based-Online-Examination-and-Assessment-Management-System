from flask import Blueprint, request, current_app
from database import get_db
from middleware.auth import role_required, get_current_user
from ai.preprocess import extract_text_from_file
from ai.question_generator import generate_questions_from_material
from ai.difficulty_predictor import predict_difficulty, get_model_status
from ai.answer_evaluator import evaluate_descriptive_answer, validate_scoring_against_human
from ai.evaluate_model import get_saved_evaluation_report
from services.question_service import create_question
from services.audit_service import log_audit
from utils.helpers import api_response, api_error, to_object_id, utc_now

ai_bp = Blueprint("ai", __name__, url_prefix="/api/v1/ai")


@ai_bp.route("/questions/generate", methods=["POST"])
@role_required("admin", "faculty")
def generate_questions():
    user = get_current_user()
    max_bytes = current_app.config.get("MAX_CONTENT_LENGTH", 10 * 1024 * 1024)

    if request.content_type and "multipart/form-data" in request.content_type:
        form = request.form
        subject_id = form.get("subjectId")
        topic = form.get("topic", "General")
        q_type = form.get("questionType", "mixed")
        count = int(form.get("count", 5))
        difficulty = form.get("difficulty", "Medium")
        marks = float(form.get("marks", 1))
        text = form.get("text", "")
        source_ref = "direct_text"

        if "file" in request.files and request.files["file"].filename:
            f = request.files["file"]
            extracted, err = extract_text_from_file(f, max_bytes=max_bytes)
            if err:
                return api_error(err, 400)
            text = extracted
            source_ref = f.filename
    else:
        data = request.get_json(silent=True) or {}
        subject_id = data.get("subjectId")
        topic = data.get("topic", "General")
        q_type = data.get("questionType", "mixed")
        count = int(data.get("count", 5))
        difficulty = data.get("difficulty", "Medium")
        marks = float(data.get("marks", 1))
        text = data.get("text", "")
        source_ref = "direct_text"

    if not text or len(text.strip()) < 30:
        return api_error("Please provide at least 30 characters of learning material.", 400)

    candidates, err = generate_questions_from_material(
        text=text,
        subject_id=subject_id,
        topic=topic,
        question_type=q_type,
        count=count,
        difficulty=difficulty,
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


@ai_bp.route("/questions/approve", methods=["POST"])
@role_required("admin", "faculty")
def approve_generated_questions():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    questions = data.get("questions") or []
    if not isinstance(questions, list) or not questions:
        return api_error("A non-empty list of reviewed questions is required.", 400)

    saved = []
    errors = []
    for idx, q in enumerate(questions):
        payload = dict(q)
        payload["creationSource"] = "nlp_generated"
        payload["reviewStatus"] = q.get("reviewStatus", "Approved")
        doc, err = create_question(payload, user["_id"])
        if err:
            errors.append({"index": idx, "error": err[0]})
        else:
            saved.append(doc)

    return api_response({"saved": saved, "errors": errors}, f"Saved {len(saved)} reviewed questions to bank", 201)


@ai_bp.route("/difficulty/predict", methods=["POST"])
@role_required("admin", "faculty")
def predict_question_difficulty():
    data = request.get_json(silent=True) or {}
    if not data.get("questionText"):
        return api_error("questionText is required.", 400)
    result = predict_difficulty(data)
    return api_response(result, "Difficulty suggestion generated")


@ai_bp.route("/answers/evaluate", methods=["POST"])
@role_required("admin", "faculty")
def evaluate_answer_preview():
    data = request.get_json(silent=True) or {}
    result = evaluate_descriptive_answer(
        student_answer=data.get("studentAnswer", ""),
        reference_answer=data.get("referenceAnswer", ""),
        accepted_answers=data.get("acceptedAnswers"),
        required_concepts=data.get("requiredConcepts"),
        rubric=data.get("rubric"),
        max_marks=float(data.get("maxMarks", 5.0)),
    )
    return api_response(result, "AI-assisted descriptive evaluation completed")


@ai_bp.route("/answers/validate", methods=["POST"])
@role_required("admin", "faculty")
def validate_ai_scoring():
    data = request.get_json(silent=True) or {}
    examples = data.get("examples") or []
    tolerance = float(data.get("tolerance", 0.5))
    report = validate_scoring_against_human(examples, tolerance=tolerance)
    return api_response(report, "AI evaluation validation completed")


@ai_bp.route("/models", methods=["GET"])
@role_required("admin", "faculty")
def list_models():
    status = get_model_status()
    report = get_saved_evaluation_report(current_app.config["MODEL_DIR"])
    return api_response({"status": status, "registry": report.get("registry")}, "AI model status retrieved")


@ai_bp.route("/models/metrics", methods=["GET"])
@role_required("admin", "faculty")
def get_model_metrics():
    report = get_saved_evaluation_report(current_app.config["MODEL_DIR"])
    return api_response(report, "AI model metrics retrieved")
