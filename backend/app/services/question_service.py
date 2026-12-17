import csv
import io
import openpyxl
from app.database import get_db
from app.utils.helpers import utc_now, to_object_id, serialize_doc, sanitize_spreadsheet_cell
from app.services.audit_service import log_audit

VALID_QUESTION_TYPES = {
    "single_mcq",
    "multiple_mcq",
    "true_false",
    "fill_blank",
    "short_answer",
    "descriptive",
    "numerical",
}
VALID_DIFFICULTIES = {"Easy", "Medium", "Hard"}
VALID_STATUSES = {"Draft", "Pending Review", "Approved", "Archived"}


def create_question(data, actor_id):
    db = get_db()
    subject_id = to_object_id(data.get("subjectId"))
    q_type = data.get("questionType")
    q_text = (data.get("questionText") or "").strip()

    if not subject_id or q_type not in VALID_QUESTION_TYPES or not q_text:
        return None, ("subjectId, valid questionType, and questionText are required.", 400)

    difficulty = data.get("difficulty", "Medium")
    if difficulty not in VALID_DIFFICULTIES:
        difficulty = "Medium"

    review_status = data.get("reviewStatus", "Draft")
    if review_status not in VALID_STATUSES:
        review_status = "Draft"

    now = utc_now()
    doc = {
        "subjectId": subject_id,
        "topic": (data.get("topic") or "General").strip(),
        "questionType": q_type,
        "questionText": q_text,
        "options": data.get("options") or [],
        "correctAnswer": data.get("correctAnswer"),
        "acceptedAnswers": data.get("acceptedAnswers") or [],
        "referenceAnswer": (data.get("referenceAnswer") or "").strip(),
        "rubric": data.get("rubric") or [],
        "explanation": (data.get("explanation") or "").strip(),
        "difficulty": difficulty,
        "marks": float(data.get("marks", 1)),
        "estimatedTime": int(data.get("estimatedTime", 60)),
        "numericTolerance": float(data.get("numericTolerance", 0.0)) if q_type == "numerical" else 0.0,
        "creationSource": data.get("creationSource", "manual"),
        "reviewStatus": review_status,
        "version": 1,
        "createdBy": to_object_id(actor_id),
        "createdAt": now,
        "updatedAt": now,
    }
    res = db.questions.insert_one(doc)
    doc["_id"] = res.inserted_id
    log_audit(actor_id, "question.create", "question", res.inserted_id)
    return serialize_doc(doc), None


def list_questions(filters=None, search=None, page=1, limit=20):
    db = get_db()
    query = dict(filters or {})
    if search:
        query["$or"] = [
            {"questionText": {"$regex": search.strip(), "$options": "i"}},
            {"topic": {"$regex": search.strip(), "$options": "i"}},
        ]
    total = db.questions.count_documents(query)
    skip = (page - 1) * limit
    items = list(db.questions.find(query).sort("createdAt", -1).skip(skip).limit(limit))
    return serialize_doc(items), {
        "page": page,
        "limit": limit,
        "total": total,
        "totalPages": max(1, (total + limit - 1) // limit),
    }


def update_question(question_id, data, actor_id):
    db = get_db()
    qid = to_object_id(question_id)
    existing = db.questions.find_one({"_id": qid}) if qid else None
    if not existing:
        return None, ("Question not found.", 404)

    allowed = [
        "subjectId", "topic", "questionType", "questionText", "options",
        "correctAnswer", "acceptedAnswers", "referenceAnswer", "rubric",
        "explanation", "difficulty", "marks", "estimatedTime", "numericTolerance", "reviewStatus",
    ]
    updates = {"updatedAt": utc_now(), "version": existing.get("version", 1) + 1}
    for field in allowed:
        if field in data:
            if field == "subjectId":
                updates[field] = to_object_id(data[field])
            elif field == "marks":
                updates[field] = float(data[field])
            elif field == "estimatedTime":
                updates[field] = int(data[field])
            else:
                updates[field] = data[field]

    db.questions.update_one({"_id": qid}, {"$set": updates})
    log_audit(actor_id, "question.update", "question", qid)
    return serialize_doc(db.questions.find_one({"_id": qid})), None


def approve_question(question_id, actor_id):
    db = get_db()
    qid = to_object_id(question_id)
    if not qid or not db.questions.find_one({"_id": qid}):
        return None, ("Question not found.", 404)
    db.questions.update_one(
        {"_id": qid},
        {"$set": {"reviewStatus": "Approved", "updatedAt": utc_now()}},
    )
    log_audit(actor_id, "question.approve", "question", qid)
    return serialize_doc(db.questions.find_one({"_id": qid})), None


def export_questions_csv(query):
    db = get_db()
    questions = list(db.questions.find(query).sort("createdAt", -1).limit(2000))
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "id", "subjectId", "topic", "questionType", "questionText",
        "options", "correctAnswer", "difficulty", "marks", "reviewStatus",
    ])
    for q in questions:
        writer.writerow([
            str(q["_id"]),
            str(q.get("subjectId", "")),
            sanitize_spreadsheet_cell(q.get("topic", "")),
            sanitize_spreadsheet_cell(q.get("questionType", "")),
            sanitize_spreadsheet_cell(q.get("questionText", "")),
            sanitize_spreadsheet_cell("|".join(q.get("options") or [])),
            sanitize_spreadsheet_cell(q.get("correctAnswer", "")),
            sanitize_spreadsheet_cell(q.get("difficulty", "")),
            q.get("marks", 1),
            sanitize_spreadsheet_cell(q.get("reviewStatus", "")),
        ])
    return output.getvalue()


def import_questions_from_file(filename, raw_bytes, default_subject_id, actor_id):
    filename = (filename or "").lower()
    rows = []
    if filename.endswith(".csv"):
        content = raw_bytes.decode("utf-8-sig")
        rows = list(csv.DictReader(io.StringIO(content)))
    elif filename.endswith(".xlsx"):
        wb = openpyxl.load_workbook(io.BytesIO(raw_bytes), read_only=True)
        ws = wb.active
        data_rows = list(ws.iter_rows(values_only=True))
        if data_rows:
            headers = [str(h).strip() if h is not None else "" for h in data_rows[0]]
            for r in data_rows[1:]:
                rows.append({headers[i]: (r[i] if i < len(r) else None) for i in range(len(headers))})
    elif filename.endswith(".json"):
        import json
        parsed = json.loads(raw_bytes.decode("utf-8-sig"))
        rows = parsed if isinstance(parsed, list) else parsed.get("questions", [])
    else:
        return None, ("Unsupported file format. Upload .csv, .xlsx, or .json.", 400)

    created = 0
    errors = []
    for idx, row in enumerate(rows, start=2):
        opts_raw = str(row.get("options") or "").strip()
        options = [o.strip() for o in opts_raw.split("|") if o.strip()] if opts_raw else []
        payload = {
            "subjectId": row.get("subjectId") or default_subject_id,
            "topic": row.get("topic") or "General",
            "questionType": str(row.get("questionType") or "single_mcq").strip(),
            "questionText": str(row.get("questionText") or "").strip(),
            "options": options,
            "correctAnswer": row.get("correctAnswer"),
            "referenceAnswer": row.get("referenceAnswer") or "",
            "difficulty": str(row.get("difficulty") or "Medium").strip(),
            "marks": float(row.get("marks") or 1),
            "creationSource": "imported",
            "reviewStatus": "Draft",
        }
        _, err = create_question(payload, actor_id)
        if err:
            errors.append({"row": idx, "error": err[0]})
        else:
            created += 1

    return {"created": created, "errors": errors}, None
