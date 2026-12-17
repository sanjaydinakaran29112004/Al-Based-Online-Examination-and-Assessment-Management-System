from app.database import get_db
from app.utils.helpers import utc_now, to_object_id, serialize_doc
from app.services.audit_service import log_audit


def list_entities(collection_name, filters=None, search=None, search_fields=None, page=1, limit=20, sort_field="createdAt", sort_dir=-1):
    db = get_db()
    col = db[collection_name]
    query = dict(filters or {})
    if search and search_fields:
        regex = {"$regex": search.strip(), "$options": "i"}
        query["$or"] = [{field: regex} for field in search_fields]

    total = col.count_documents(query)
    skip = (page - 1) * limit
    cursor = col.find(query).sort(sort_field, sort_dir).skip(skip).limit(limit)
    items = serialize_doc(list(cursor))
    return items, {"page": page, "limit": limit, "total": total, "totalPages": max(1, (total + limit - 1) // limit)}


def create_department(data, actor_id):
    db = get_db()
    name = (data.get("name") or "").strip()
    code = (data.get("code") or "").strip().upper()
    if not name or not code:
        return None, ("Department name and code are required.", 400)
    if db.departments.find_one({"code": code}):
        return None, ("Department code already exists.", 409)
    now = utc_now()
    doc = {
        "name": name,
        "code": code,
        "description": (data.get("description") or "").strip(),
        "isActive": data.get("isActive", True),
        "createdAt": now,
        "updatedAt": now,
    }
    res = db.departments.insert_one(doc)
    doc["_id"] = res.inserted_id
    log_audit(actor_id, "department.create", "department", res.inserted_id)
    return serialize_doc(doc), None


def update_department(dept_id, data, actor_id):
    db = get_db()
    oid = to_object_id(dept_id)
    if not oid or not db.departments.find_one({"_id": oid}):
        return None, ("Department not found.", 404)
    updates = {"updatedAt": utc_now()}
    if "name" in data and data["name"]:
        updates["name"] = data["name"].strip()
    if "code" in data and data["code"]:
        code = data["code"].strip().upper()
        existing = db.departments.find_one({"code": code, "_id": {"$ne": oid}})
        if existing:
            return None, ("Department code already exists.", 409)
        updates["code"] = code
    if "description" in data:
        updates["description"] = (data["description"] or "").strip()
    if "isActive" in data:
        updates["isActive"] = bool(data["isActive"])
    db.departments.update_one({"_id": oid}, {"$set": updates})
    log_audit(actor_id, "department.update", "department", oid)
    return serialize_doc(db.departments.find_one({"_id": oid})), None


def delete_or_archive_entity(collection_name, entity_id, ref_checks, actor_id, resource_type):
    db = get_db()
    oid = to_object_id(entity_id)
    if not oid or not db[collection_name].find_one({"_id": oid}):
        return None, (f"{resource_type.capitalize()} not found.", 404)

    for ref_col, ref_field, msg in ref_checks:
        if db[ref_col].find_one({ref_field: oid}):
            return None, (msg, 409)

    db[collection_name].update_one(
        {"_id": oid},
        {"$set": {"isActive": False, "updatedAt": utc_now()}},
    )
    log_audit(actor_id, f"{resource_type}.archive", resource_type, oid)
    return {"archived": True, "id": str(oid)}, None


def create_academic_year(data, actor_id):
    db = get_db()
    name = (data.get("name") or "").strip()
    if not name or not data.get("startDate") or not data.get("endDate"):
        return None, ("Academic year name, startDate, and endDate are required.", 400)
    if db.academic_years.find_one({"name": name}):
        return None, ("Academic year already exists.", 409)
    now = utc_now()
    doc = {
        "name": name,
        "startDate": data["startDate"],
        "endDate": data["endDate"],
        "isActive": bool(data.get("isActive", True)),
        "createdAt": now,
        "updatedAt": now,
    }
    res = db.academic_years.insert_one(doc)
    doc["_id"] = res.inserted_id
    log_audit(actor_id, "academic_year.create", "academic_year", res.inserted_id)
    return serialize_doc(doc), None


def create_semester(data, actor_id):
    db = get_db()
    name = (data.get("name") or "").strip()
    number = data.get("number")
    ay_id = to_object_id(data.get("academicYearId"))
    if not name or number is None or not ay_id:
        return None, ("Semester name, number, and academicYearId are required.", 400)
    now = utc_now()
    doc = {
        "name": name,
        "number": int(number),
        "academicYearId": ay_id,
        "startDate": data.get("startDate"),
        "endDate": data.get("endDate"),
        "isActive": bool(data.get("isActive", True)),
        "createdAt": now,
        "updatedAt": now,
    }
    res = db.semesters.insert_one(doc)
    doc["_id"] = res.inserted_id
    log_audit(actor_id, "semester.create", "semester", res.inserted_id)
    return serialize_doc(doc), None


def create_course(data, actor_id):
    db = get_db()
    name = (data.get("name") or "").strip()
    code = (data.get("code") or "").strip().upper()
    dept_id = to_object_id(data.get("departmentId"))
    if not name or not code or not dept_id:
        return None, ("Course name, code, and departmentId are required.", 400)
    if db.courses.find_one({"code": code}):
        return None, ("Course code already exists.", 409)
    now = utc_now()
    doc = {
        "name": name,
        "code": code,
        "departmentId": dept_id,
        "duration": (data.get("duration") or "").strip(),
        "description": (data.get("description") or "").strip(),
        "isActive": bool(data.get("isActive", True)),
        "createdAt": now,
        "updatedAt": now,
    }
    res = db.courses.insert_one(doc)
    doc["_id"] = res.inserted_id
    log_audit(actor_id, "course.create", "course", res.inserted_id)
    return serialize_doc(doc), None


def create_subject(data, actor_id):
    db = get_db()
    name = (data.get("name") or "").strip()
    code = (data.get("code") or "").strip().upper()
    course_id = to_object_id(data.get("courseId"))
    sem_id = to_object_id(data.get("semesterId"))
    if not name or not code or not course_id:
        return None, ("Subject name, code, and courseId are required.", 400)
    if db.subjects.find_one({"code": code}):
        return None, ("Subject code already exists.", 409)

    faculty_ids = [to_object_id(fid) for fid in (data.get("facultyIds") or []) if to_object_id(fid)]
    topics = [t.strip() for t in (data.get("topics") or []) if isinstance(t, str) and t.strip()]
    now = utc_now()
    doc = {
        "name": name,
        "code": code,
        "courseId": course_id,
        "semesterId": sem_id,
        "topics": topics,
        "credits": int(data.get("credits", 3)),
        "facultyIds": faculty_ids,
        "isActive": bool(data.get("isActive", True)),
        "createdAt": now,
        "updatedAt": now,
    }
    res = db.subjects.insert_one(doc)
    doc["_id"] = res.inserted_id
    log_audit(actor_id, "subject.create", "subject", res.inserted_id)
    return serialize_doc(doc), None


def create_batch(data, actor_id):
    db = get_db()
    name = (data.get("name") or "").strip()
    dept_id = to_object_id(data.get("departmentId"))
    course_id = to_object_id(data.get("courseId"))
    if not name or not dept_id or not course_id:
        return None, ("Batch name, departmentId, and courseId are required.", 400)
    faculty_ids = [to_object_id(fid) for fid in (data.get("facultyIds") or []) if to_object_id(fid)]
    now = utc_now()
    doc = {
        "name": name,
        "departmentId": dept_id,
        "courseId": course_id,
        "semesterId": to_object_id(data.get("semesterId")),
        "academicYearId": to_object_id(data.get("academicYearId")),
        "section": (data.get("section") or "A").strip(),
        "facultyIds": faculty_ids,
        "isActive": bool(data.get("isActive", True)),
        "createdAt": now,
        "updatedAt": now,
    }
    res = db.batches.insert_one(doc)
    doc["_id"] = res.inserted_id
    log_audit(actor_id, "batch.create", "batch", res.inserted_id)
    return serialize_doc(doc), None


def create_enrollment(data, actor_id):
    db = get_db()
    student_id = to_object_id(data.get("studentId"))
    subject_id = to_object_id(data.get("subjectId"))
    if not student_id or not subject_id:
        return None, ("studentId and subjectId are required.", 400)
    if db.enrollments.find_one({"studentId": student_id, "subjectId": subject_id, "status": "active"}):
        return None, ("Student is already enrolled in this subject.", 409)
    now = utc_now()
    doc = {
        "studentId": student_id,
        "subjectId": subject_id,
        "batchId": to_object_id(data.get("batchId")),
        "academicYearId": to_object_id(data.get("academicYearId")),
        "status": "active",
        "createdAt": now,
    }
    res = db.enrollments.insert_one(doc)
    doc["_id"] = res.inserted_id
    log_audit(actor_id, "enrollment.create", "enrollment", res.inserted_id)
    return serialize_doc(doc), None
