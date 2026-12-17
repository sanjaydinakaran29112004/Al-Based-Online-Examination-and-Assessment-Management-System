from typing import Optional
from fastapi import APIRouter, Body, Depends, File, Form, Response, UploadFile
from app.database import get_db
from app.dependencies.auth import require_roles
from app.services.question_service import (
    approve_question,
    create_question,
    export_questions_csv,
    import_questions_from_file,
    list_questions,
    update_question,
)
from app.utils.helpers import api_error, api_response, paginate_params, serialize_doc, to_object_id, utc_now

router = APIRouter(prefix="/api/v1/questions", tags=["Question Bank"])


@router.get("", dependencies=[Depends(require_roles("admin", "faculty"))])
def get_questions(
    page: int = 1,
    limit: int = 20,
    subjectId: Optional[str] = None,
    topic: Optional[str] = None,
    difficulty: Optional[str] = None,
    questionType: Optional[str] = None,
    reviewStatus: Optional[str] = None,
    search: Optional[str] = None,
):
    p, l, _ = paginate_params(page, limit)
    filters = {}
    if subjectId:
        filters["subjectId"] = to_object_id(subjectId)
    if topic:
        filters["topic"] = topic.strip()
    if difficulty:
        filters["difficulty"] = difficulty.strip()
    if questionType:
        filters["questionType"] = questionType.strip()
    if reviewStatus:
        filters["reviewStatus"] = reviewStatus.strip()
    else:
        filters["reviewStatus"] = {"$ne": "Archived"}

    items, meta = list_questions(filters, search, p, l)
    return api_response(items, "Questions retrieved", meta=meta)


@router.post("")
def post_question(data: dict = Body(default={}), user: dict = Depends(require_roles("admin", "faculty"))):
    doc, err = create_question(data, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Question created", 201)


@router.get("/export", dependencies=[Depends(require_roles("admin", "faculty"))])
def get_export_questions(subjectId: Optional[str] = None):
    query = {"reviewStatus": {"$ne": "Archived"}}
    if subjectId:
        query["subjectId"] = to_object_id(subjectId)
    csv_data = export_questions_csv(query)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=examai_questions.csv"},
    )


@router.post("/import")
async def post_import_questions(
    file: UploadFile = File(...),
    subjectId: Optional[str] = Form(default=None),
    user: dict = Depends(require_roles("admin", "faculty")),
):
    raw = await file.read()
    res, err = import_questions_from_file(file.filename, raw, subjectId, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(res, "Questions imported")


@router.get("/{question_id}", dependencies=[Depends(require_roles("admin", "faculty"))])
def get_question(question_id: str):
    db = get_db()
    qid = to_object_id(question_id)
    doc = db.questions.find_one({"_id": qid}) if qid else None
    if not doc:
        return api_error("Question not found.", 404)
    return api_response(serialize_doc(doc), "Question retrieved")


@router.patch("/{question_id}")
def patch_question(question_id: str, data: dict = Body(default={}), user: dict = Depends(require_roles("admin", "faculty"))):
    doc, err = update_question(question_id, data, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Question updated")


@router.delete("/{question_id}", dependencies=[Depends(require_roles("admin", "faculty"))])
def archive_question(question_id: str):
    db = get_db()
    qid = to_object_id(question_id)
    if not qid or not db.questions.find_one({"_id": qid}):
        return api_error("Question not found.", 404)
    db.questions.update_one({"_id": qid}, {"$set": {"reviewStatus": "Archived", "updatedAt": utc_now()}})
    return api_response({"id": str(qid), "reviewStatus": "Archived"}, "Question archived")


@router.post("/{question_id}/approve")
def post_approve_question(question_id: str, user: dict = Depends(require_roles("admin", "faculty"))):
    doc, err = approve_question(question_id, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Question approved")
