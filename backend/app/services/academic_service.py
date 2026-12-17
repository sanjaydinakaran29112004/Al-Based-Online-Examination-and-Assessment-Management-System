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


def _compute_total_semesters(duration_years, explicit_semesters=None):
    if explicit_semesters is not None and str(explicit_semesters).strip() != "":
        val = int(explicit_semesters)
        if val <= 0:
            raise ValueError("Total semesters must be positive.")
        return val
    return max(1, int(round(float(duration_years) * 2)))


def create_department(data, actor_id):
    db = get_db()
    name = (data.get("name") or "").strip()
    code = (data.get("code") or "").strip().upper()
    if not name or not code:
        return None, ("Department name and code are required.", 400)
    if db.departments.find_one({"code": code}):
        return None, ("Department code already exists.", 409)

    degree_type = (data.get("degreeType") or "B.Tech.").strip()
    try:
        raw_dur = data.get("durationYears", 4)
        duration_years = int(raw_dur) if raw_dur is not None and str(raw_dur).strip() != "" else 4
        if duration_years <= 0:
            return None, ("Course duration must be positive.", 400)
        total_semesters = _compute_total_semesters(duration_years, data.get("totalSemesters"))
    except (TypeError, ValueError):
        return None, ("Invalid course duration or total semesters.", 400)

    programmes = data.get("programmes") if isinstance(data.get("programmes"), list) else []
    now = utc_now()
    doc = {
        "name": name,
        "code": code,
        "degreeType": degree_type,
        "durationYears": duration_years,
        "totalSemesters": total_semesters,
        "description": (data.get("description") or "").strip(),
        "programmes": programmes,
        "isActive": bool(data.get("isActive", True)),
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
    existing_dept = db.departments.find_one({"_id": oid}) if oid else None
    if not existing_dept:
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
    if "degreeType" in data and data["degreeType"] is not None:
        updates["degreeType"] = str(data["degreeType"]).strip()
    try:
        if "durationYears" in data and data["durationYears"] is not None and str(data["durationYears"]).strip() != "":
            dur = int(data["durationYears"])
            if dur <= 0:
                return None, ("Course duration must be positive.", 400)
            updates["durationYears"] = dur
            if "totalSemesters" not in data or data["totalSemesters"] is None or str(data["totalSemesters"]).strip() == "":
                updates["totalSemesters"] = _compute_total_semesters(dur)
        if "totalSemesters" in data and data["totalSemesters"] is not None and str(data["totalSemesters"]).strip() != "":
            updates["totalSemesters"] = _compute_total_semesters(
                updates.get("durationYears", existing_dept.get("durationYears", 4)),
                data["totalSemesters"],
            )
    except (TypeError, ValueError):
        return None, ("Invalid course duration or total semesters.", 400)
    if "description" in data:
        updates["description"] = (data["description"] or "").strip()
    if "programmes" in data and isinstance(data["programmes"], list):
        updates["programmes"] = data["programmes"]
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

    db[collection_name].delete_one({"_id": oid})
    log_audit(actor_id, f"{resource_type}.delete", resource_type, oid)
    return {"deleted": True, "id": str(oid)}, None


def create_academic_year(data, actor_id):
    db = get_db()
    name = (data.get("name") or "").strip()
    if not name or not data.get("startDate") or not data.get("endDate"):
        return None, ("Academic year name, startDate, and endDate are required.", 400)
    if db.academic_years.find_one({"name": name}):
        return None, ("Academic year already exists.", 409)
    dept_id = to_object_id(data.get("departmentId"))
    batch_name = (data.get("batchName") or "").strip()
    batch_ids = [to_object_id(bid) for bid in (data.get("batchIds") or []) if to_object_id(bid)]
    if batch_name and not batch_ids:
        matched = db.batches.find_one({"name": batch_name})
        if matched:
            batch_ids = [matched["_id"]]
    now = utc_now()
    doc = {
        "name": name,
        "startDate": data["startDate"],
        "endDate": data["endDate"],
        "departmentId": dept_id,
        "batchName": batch_name,
        "batchIds": batch_ids,
        "isActive": bool(data.get("isActive", True)),
        "createdAt": now,
        "updatedAt": now,
    }
    res = db.academic_years.insert_one(doc)
    doc["_id"] = res.inserted_id
    if batch_ids:
        db.batches.update_many(
            {"_id": {"$in": batch_ids}},
            {"$set": {"academicYearId": res.inserted_id, "updatedAt": now}},
        )
    log_audit(actor_id, "academic_year.create", "academic_year", res.inserted_id)
    return serialize_doc(doc), None


def create_semester(data, actor_id):
    db = get_db()
    name = (data.get("name") or "").strip()
    number = data.get("number")
    ay_id = to_object_id(data.get("academicYearId"))
    dept_id = to_object_id(data.get("departmentId"))
    if not name or number is None or not ay_id:
        return None, ("Semester name, number, and academicYearId are required.", 400)
    now = utc_now()
    doc = {
        "name": name,
        "number": int(number),
        "academicYearId": ay_id,
        "departmentId": dept_id,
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


def create_subject(data, actor_id):
    db = get_db()
    name = (data.get("name") or "").strip()
    code = (data.get("code") or "").strip().upper()
    dept_id = to_object_id(data.get("departmentId"))
    sem_id = to_object_id(data.get("semesterId"))
    if not name or not code or not dept_id:
        return None, ("Subject name, code, and departmentId are required.", 400)
    if not db.departments.find_one({"_id": dept_id}):
        return None, ("Department not found.", 404)
    if db.subjects.find_one({"code": code}):
        return None, ("Subject code already exists.", 409)

    faculty_ids = [to_object_id(fid) for fid in (data.get("facultyIds") or []) if to_object_id(fid)]
    topics = [t.strip() for t in (data.get("topics") or []) if isinstance(t, str) and t.strip()]
    now = utc_now()
    doc = {
        "name": name,
        "code": code,
        "departmentId": dept_id,
        "semesterId": sem_id,
        "semesterNumber": int(data["semesterNumber"]) if data.get("semesterNumber") else None,
        "topics": topics,
        "credits": int(data.get("credits", 3)),
        "facultyIds": faculty_ids,
        "isActive": bool(data.get("isActive", True)),
        "createdAt": now,
        "updatedAt": now,
    }
    res = db.subjects.insert_one(doc)
    doc["_id"] = res.inserted_id
    if faculty_ids:
        db.faculty.update_many(
            {"userId": {"$in": faculty_ids}},
            {"$addToSet": {"assignedSubjects": res.inserted_id}},
        )
    log_audit(actor_id, "subject.create", "subject", res.inserted_id)
    return serialize_doc(doc), None


def create_batch(data, actor_id):
    db = get_db()
    name = (data.get("name") or "").strip()
    dept_id = to_object_id(data.get("departmentId"))
    subject_ids = [to_object_id(sid) for sid in (data.get("subjectIds") or []) if to_object_id(sid)]
    faculty_ids = [to_object_id(fid) for fid in (data.get("facultyIds") or []) if to_object_id(fid)]

    subj_docs = list(db.subjects.find({"_id": {"$in": subject_ids}})) if subject_ids else []
    if not dept_id and subj_docs:
        dept_id = subj_docs[0].get("departmentId")
    if not faculty_ids and subj_docs:
        for sd in subj_docs:
            for fid in (sd.get("facultyIds") or []):
                if fid not in faculty_ids:
                    faculty_ids.append(fid)

    if not name or (not dept_id and not subject_ids):
        return None, ("Batch name and at least one subject or department are required.", 400)
    if dept_id and not db.departments.find_one({"_id": dept_id}):
        return None, ("Department not found.", 404)

    sem_num = int(data["semesterNumber"]) if data.get("semesterNumber") else (subj_docs[0].get("semesterNumber") if subj_docs else None)
    now = utc_now()
    doc = {
        "name": name,
        "departmentId": dept_id,
        "semesterId": to_object_id(data.get("semesterId")),
        "semesterNumber": sem_num,
        "academicYearId": to_object_id(data.get("academicYearId")),
        "section": (data.get("section") or "A").strip(),
        "facultyIds": faculty_ids,
        "subjectIds": subject_ids,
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


def _infer_degree_and_duration(course_doc):
    import re
    name = (course_doc.get("name") or "").strip()
    duration_raw = str(course_doc.get("duration") or "").strip()
    degree = "B.Tech."
    for candidate in ("B.Tech.", "B.E.", "B.Sc.", "M.Tech.", "M.E.", "M.Sc.", "BCA", "MCA", "MBA", "Ph.D."):
        token = candidate.rstrip(".").lower()
        if token in name.lower():
            degree = candidate
            break
    match = re.search(r"(\d+)", duration_raw)
    years = int(match.group(1)) if match else 4
    years = max(1, years)
    return degree, years, years * 2


def migrate_courses_to_departments(db=None):
    """
    Safely migrate legacy 'courses' collection records into 'departments',
    preserving multiple distinct degree programmes, updating dependent
    references on subjects/batches/students/examinations, and removing 'courses'.
    """
    if db is None:
        db = get_db()

    if "courses" not in db.list_collection_names():
        return {"migratedCourses": 0, "dropped": False}

    courses = list(db.courses.find({}))
    course_to_dept = {}
    grouped = {}
    for c in courses:
        dept_id = c.get("departmentId")
        if dept_id:
            course_to_dept[c["_id"]] = dept_id
            grouped.setdefault(dept_id, []).append(c)

    now = utc_now()
    for dept_id, dept_courses in grouped.items():
        dept = db.departments.find_one({"_id": dept_id})
        if not dept:
            continue
        existing_progs = list(dept.get("programmes") or [])
        existing_codes = {p.get("code") for p in existing_progs if p.get("code")}
        for c in dept_courses:
            deg, yrs, sems = _infer_degree_and_duration(c)
            if c.get("code") not in existing_codes:
                existing_progs.append({
                    "name": c.get("name", ""),
                    "code": c.get("code", ""),
                    "degreeType": deg,
                    "durationYears": yrs,
                    "totalSemesters": sems,
                    "description": c.get("description", ""),
                    "isActive": c.get("isActive", True),
                })
        first_deg, first_yrs, first_sems = _infer_degree_and_duration(dept_courses[0])
        dept_updates = {
            "programmes": existing_progs,
            "updatedAt": now,
        }
        if not dept.get("degreeType"):
            dept_updates["degreeType"] = first_deg
        if not dept.get("durationYears"):
            dept_updates["durationYears"] = first_yrs
        if not dept.get("totalSemesters"):
            dept_updates["totalSemesters"] = first_sems
        db.departments.update_one({"_id": dept_id}, {"$set": dept_updates})

    for col_name in ("subjects", "batches", "students", "examinations"):
        col = db[col_name]
        for doc in col.find({"courseId": {"$exists": True}}):
            cid = doc.get("courseId")
            update_op = {"$unset": {"courseId": ""}}
            if cid in course_to_dept and not doc.get("departmentId"):
                update_op["$set"] = {"departmentId": course_to_dept[cid]}
            col.update_one({"_id": doc["_id"]}, update_op)

    db.drop_collection("courses")
    return {"migratedCourses": len(courses), "dropped": True}
