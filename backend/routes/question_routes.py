from flask import Blueprint, request, Response
from database import get_db
from middleware.auth import role_required, get_current_user
from services.question_service import (
    create_question,
    list_questions,
    update_question,
    approve_question,
    export_questions_csv,
    import_questions_from_file,
)
from utils.helpers import api_response, api_error, paginate_params, to_object_id, serialize_doc, utc_now

question_bp = Blueprint("questions", __name__, url_prefix="/api/v1/questions")


@question_bp.route("", methods=["GET"])
@role_required("admin", "faculty")
def get_questions():
    page, limit, _ = paginate_params(request.args)
    filters = {}
    if request.args.get("subjectId"):
        filters["subjectId"] = to_object_id(request.args.get("subjectId"))
    if request.args.get("topic"):
        filters["topic"] = request.args.get("topic").strip()
    if request.args.get("difficulty"):
        filters["difficulty"] = request.args.get("difficulty").strip()
    if request.args.get("questionType"):
        filters["questionType"] = request.args.get("questionType").strip()
    if request.args.get("reviewStatus"):
        filters["reviewStatus"] = request.args.get("reviewStatus").strip()
    else:
        filters["reviewStatus"] = {"$ne": "Archived"}

    items, meta = list_questions(filters, request.args.get("search"), page, limit)
    return api_response(items, "Questions retrieved", meta=meta)


@question_bp.route("", methods=["POST"])
@role_required("admin", "faculty")
def post_question():
    user = get_current_user()
    doc, err = create_question(request.get_json(silent=True) or {}, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Question created", 201)


@question_bp.route("/<question_id>", methods=["GET"])
@role_required("admin", "faculty")
def get_question(question_id):
    db = get_db()
    qid = to_object_id(question_id)
    doc = db.questions.find_one({"_id": qid}) if qid else None
    if not doc:
        return api_error("Question not found.", 404)
    return api_response(serialize_doc(doc), "Question retrieved")


@question_bp.route("/<question_id>", methods=["PATCH"])
@role_required("admin", "faculty")
def patch_question(question_id):
    user = get_current_user()
    doc, err = update_question(question_id, request.get_json(silent=True) or {}, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Question updated")


@question_bp.route("/<question_id>", methods=["DELETE"])
@role_required("admin", "faculty")
def archive_question(question_id):
    db = get_db()
    qid = to_object_id(question_id)
    if not qid or not db.questions.find_one({"_id": qid}):
        return api_error("Question not found.", 404)
    db.questions.update_one({"_id": qid}, {"$set": {"reviewStatus": "Archived", "updatedAt": utc_now()}})
    return api_response({"id": str(qid), "reviewStatus": "Archived"}, "Question archived")


@question_bp.route("/<question_id>/approve", methods=["POST"])
@role_required("admin", "faculty")
def post_approve_question(question_id):
    user = get_current_user()
    doc, err = approve_question(question_id, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Question approved")


@question_bp.route("/import", methods=["POST"])
@role_required("admin", "faculty")
def post_import_questions():
    user = get_current_user()
    if "file" not in request.files:
        return api_error("File is required.", 400)
    subject_id = request.form.get("subjectId")
    res, err = import_questions_from_file(request.files["file"], subject_id, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(res, "Questions imported")


@question_bp.route("/export", methods=["GET"])
@role_required("admin", "faculty")
def get_export_questions():
    query = {"reviewStatus": {"$ne": "Archived"}}
    if request.args.get("subjectId"):
        query["subjectId"] = to_object_id(request.args.get("subjectId"))
    csv_data = export_questions_csv(query)
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=examai_questions.csv"},
    )
