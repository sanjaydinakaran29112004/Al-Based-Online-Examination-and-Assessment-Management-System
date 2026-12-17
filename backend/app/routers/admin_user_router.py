import csv
import io
from typing import Optional
from fastapi import APIRouter, Body, Depends, File, UploadFile
from werkzeug.security import generate_password_hash
import openpyxl
from app.database import get_db
from app.dependencies.auth import require_roles
from app.services.audit_service import log_audit
from app.utils.helpers import api_error, api_response, paginate_params, serialize_doc, to_object_id, utc_now
from app.validators.common import normalize_email, validate_email, validate_password_strength

router = APIRouter(prefix="/api/v1", tags=["User Management"])


@router.get("/admin/users", dependencies=[Depends(require_roles("admin"))])
def list_users(
    page: int = 1,
    limit: int = 20,
    role: Optional[str] = None,
    isActive: Optional[str] = None,
    search: Optional[str] = None,
):
    db = get_db()
    p, l, skip = paginate_params(page, limit)
    query = {}
    if role:
        query["role"] = role
    if isActive is not None:
        query["isActive"] = isActive.lower() == "true"
    s = (search or "").strip()
    if s:
        regex = {"$regex": s, "$options": "i"}
        query["$or"] = [{"fullName": regex}, {"email": regex}]

    total = db.users.count_documents(query)
    users = list(db.users.find(query, {"passwordHash": 0}).sort("createdAt", -1).skip(skip).limit(l))
    return api_response(
        serialize_doc(users),
        "Users retrieved",
        meta={"page": p, "limit": l, "total": total, "totalPages": max(1, (total + l - 1) // l)},
    )


@router.post("/admin/users")
def create_user(data: dict = Body(default={}), actor: dict = Depends(require_roles("admin"))):
    full_name = (data.get("fullName") or "").strip()
    email = normalize_email(data.get("email"))
    password = data.get("password") or ""
    role = (data.get("role") or "student").strip().lower()

    if role not in ("admin", "faculty", "student"):
        return api_error("Invalid role. Must be admin, faculty, or student.", 400)
    if not full_name or not validate_email(email):
        return api_error("Valid fullName and email are required.", 400)
    ok, msg = validate_password_strength(password)
    if not ok:
        return api_error(msg, 400)

    db = get_db()
    if db.users.find_one({"email": email}):
        return api_error("Email already exists.", 409)

    now = utc_now()
    user_doc = {
        "fullName": full_name,
        "email": email,
        "passwordHash": generate_password_hash(password),
        "role": role,
        "isActive": bool(data.get("isActive", True)),
        "preferences": {"notifications": True},
        "createdAt": now,
        "updatedAt": now,
        "lastLoginAt": None,
    }
    res = db.users.insert_one(user_doc)
    uid = res.inserted_id

    if role == "student":
        reg_no = (data.get("registrationNumber") or "").strip() or f"REG-{str(uid)[-6:].upper()}"
        if db.students.find_one({"registrationNumber": reg_no}):
            db.users.delete_one({"_id": uid})
            return api_error("Registration number already exists.", 409)
        batch_id = to_object_id(data.get("batchId"))
        batch_doc = db.batches.find_one({"_id": batch_id}) if batch_id else None
        dept_id = to_object_id(data.get("departmentId")) or (batch_doc.get("departmentId") if batch_doc else None)
        ay_id = to_object_id(data.get("academicYearId")) or (batch_doc.get("academicYearId") if batch_doc else None)
        sem_id = to_object_id(data.get("semesterId")) or (batch_doc.get("semesterId") if batch_doc else None)
        sem_num = int(data["semesterNumber"]) if data.get("semesterNumber") else (batch_doc.get("semesterNumber") if batch_doc else None)
        fac_id = to_object_id(data.get("facultyId")) or ((batch_doc.get("facultyIds") or [None])[0] if batch_doc else None)
        subj_ids = [to_object_id(x) for x in (data.get("subjectIds") or []) if to_object_id(x)]
        if not subj_ids and batch_doc:
            subj_ids = list(batch_doc.get("subjectIds") or [])
        sec_val = (data.get("section") or (batch_doc.get("section") if batch_doc else None) or "A").strip()

        db.students.insert_one({
            "userId": uid,
            "registrationNumber": reg_no,
            "departmentId": dept_id,
            "academicYearId": ay_id,
            "semesterId": sem_id,
            "semesterNumber": sem_num,
            "batchId": batch_id,
            "facultyId": fac_id,
            "subjectIds": subj_ids,
            "section": sec_val,
            "enrollmentDate": now,
            "status": "active",
        })
        for sid_obj in subj_ids:
            db.enrollments.update_one(
                {"studentId": uid, "subjectId": sid_obj, "status": "active"},
                {"$set": {"batchId": batch_id, "academicYearId": ay_id, "createdAt": now}},
                upsert=True,
            )
            for ex in db.examinations.find({"subjectId": sid_obj, "status": {"$in": ["Published", "Ongoing"]}}):
                db.exam_assignments.update_one(
                    {"examinationId": ex["_id"], "studentId": uid},
                    {
                        "$set": {
                            "attemptLimit": int((ex.get("configuration") or {}).get("maximumAttempts", 1)),
                            "extraTimeMinutes": 0,
                            "eligibilityStatus": "eligible",
                            "assignedAt": now,
                        }
                    },
                    upsert=True,
                )
    elif role == "faculty":
        emp_id = (data.get("employeeId") or "").strip() or f"FAC-{str(uid)[-6:].upper()}"
        if db.faculty.find_one({"employeeId": emp_id}):
            db.users.delete_one({"_id": uid})
            return api_error("Employee ID already exists.", 409)
        db.faculty.insert_one({
            "userId": uid,
            "employeeId": emp_id,
            "departmentId": to_object_id(data.get("departmentId")),
            "assignedSubjects": [to_object_id(x) for x in (data.get("assignedSubjects") or []) if to_object_id(x)],
            "assignedBatches": [to_object_id(x) for x in (data.get("assignedBatches") or []) if to_object_id(x)],
            "status": "active",
        })

    log_audit(actor["_id"], "user.create", "user", uid, metadata={"role": role})
    user_doc["_id"] = uid
    user_doc.pop("passwordHash", None)
    return api_response(serialize_doc(user_doc), "User created", 201)


@router.get("/admin/users/{user_id}", dependencies=[Depends(require_roles("admin"))])
def get_user_detail(user_id: str):
    db = get_db()
    uid = to_object_id(user_id)
    user = db.users.find_one({"_id": uid}, {"passwordHash": 0}) if uid else None
    if not user:
        return api_error("User not found.", 404)
    result = serialize_doc(user)
    if user["role"] == "student":
        result["profile"] = serialize_doc(db.students.find_one({"userId": uid}))
    elif user["role"] == "faculty":
        result["profile"] = serialize_doc(db.faculty.find_one({"userId": uid}))
    return api_response(result, "User details retrieved")


@router.patch("/admin/users/{user_id}")
def update_user(user_id: str, data: dict = Body(default={}), actor: dict = Depends(require_roles("admin"))):
    db = get_db()
    uid = to_object_id(user_id)
    user = db.users.find_one({"_id": uid}) if uid else None
    if not user:
        return api_error("User not found.", 404)
    updates = {"updatedAt": utc_now()}
    if "fullName" in data and data["fullName"]:
        updates["fullName"] = data["fullName"].strip()
    if "isActive" in data:
        updates["isActive"] = bool(data["isActive"])
    db.users.update_one({"_id": uid}, {"$set": updates})

    if user["role"] == "student":
        p_updates = {}
        for f in ("departmentId", "academicYearId", "semesterId", "batchId", "facultyId"):
            if f in data:
                p_updates[f] = to_object_id(data[f])
        if "semesterNumber" in data:
            p_updates["semesterNumber"] = int(data["semesterNumber"]) if data["semesterNumber"] else None
        if p_updates.get("batchId"):
            batch_doc = db.batches.find_one({"_id": p_updates["batchId"]})
            if batch_doc:
                p_updates.setdefault("departmentId", batch_doc.get("departmentId"))
                p_updates.setdefault("academicYearId", batch_doc.get("academicYearId"))
                p_updates.setdefault("semesterId", batch_doc.get("semesterId"))
                p_updates.setdefault("semesterNumber", batch_doc.get("semesterNumber"))
                if not p_updates.get("facultyId") and batch_doc.get("facultyIds"):
                    p_updates["facultyId"] = batch_doc["facultyIds"][0]
                if "subjectIds" not in data and batch_doc.get("subjectIds"):
                    data["subjectIds"] = [str(x) for x in batch_doc["subjectIds"]]
        if "subjectIds" in data and isinstance(data["subjectIds"], list):
            subj_ids = [to_object_id(x) for x in data["subjectIds"] if to_object_id(x)]
            p_updates["subjectIds"] = subj_ids
            now_upd = utc_now()
            for sid_obj in subj_ids:
                db.enrollments.update_one(
                    {"studentId": uid, "subjectId": sid_obj, "status": "active"},
                    {"$set": {"academicYearId": p_updates.get("academicYearId"), "createdAt": now_upd}},
                    upsert=True,
                )
                for ex in db.examinations.find({"subjectId": sid_obj, "status": {"$in": ["Published", "Ongoing"]}}):
                    db.exam_assignments.update_one(
                        {"examinationId": ex["_id"], "studentId": uid},
                        {
                            "$set": {
                                "attemptLimit": int((ex.get("configuration") or {}).get("maximumAttempts", 1)),
                                "extraTimeMinutes": 0,
                                "eligibilityStatus": "eligible",
                                "assignedAt": now_upd,
                            }
                        },
                        upsert=True,
                    )
        if "section" in data:
            p_updates["section"] = data["section"]
        if "registrationNumber" in data and data["registrationNumber"]:
            p_updates["registrationNumber"] = data["registrationNumber"].strip()
        if p_updates:
            db.students.update_one({"userId": uid}, {"$set": p_updates})
    elif user["role"] == "faculty":
        p_updates = {}
        if "departmentId" in data:
            p_updates["departmentId"] = to_object_id(data["departmentId"])
        if "assignedSubjects" in data and isinstance(data["assignedSubjects"], list):
            p_updates["assignedSubjects"] = [to_object_id(x) for x in data["assignedSubjects"] if to_object_id(x)]
        if "assignedBatches" in data and isinstance(data["assignedBatches"], list):
            p_updates["assignedBatches"] = [to_object_id(x) for x in data["assignedBatches"] if to_object_id(x)]
        if p_updates:
            db.faculty.update_one({"userId": uid}, {"$set": p_updates})

    log_audit(actor["_id"], "user.update", "user", uid)
    updated = db.users.find_one({"_id": uid}, {"passwordHash": 0})
    return api_response(serialize_doc(updated), "User updated")


@router.patch("/admin/users/{user_id}/status")
def toggle_user_status(user_id: str, data: dict = Body(default={}), actor: dict = Depends(require_roles("admin"))):
    db = get_db()
    uid = to_object_id(user_id)
    user = db.users.find_one({"_id": uid}) if uid else None
    if not user:
        return api_error("User not found.", 404)
    is_active = bool(data.get("isActive", not user.get("isActive", True)))
    db.users.update_one({"_id": uid}, {"$set": {"isActive": is_active, "updatedAt": utc_now()}})
    log_audit(actor["_id"], "user.status_change", "user", uid, metadata={"isActive": is_active})
    return api_response({"id": str(uid), "isActive": is_active}, "User status updated")


@router.delete("/admin/users/{user_id}")
def delete_user(user_id: str, actor: dict = Depends(require_roles("admin"))):
    db = get_db()
    uid = to_object_id(user_id)
    user = db.users.find_one({"_id": uid}) if uid else None
    if not user:
        return api_error("User not found.", 404)
    if str(user["_id"]) == str(actor["_id"]):
        return api_error("Cannot delete your own admin account.", 400)

    if user.get("role") == "student":
        if db.exam_attempts.find_one({"studentId": uid}):
            db.users.update_one({"_id": uid}, {"$set": {"isActive": False, "updatedAt": utc_now()}})
            db.students.update_one({"userId": uid}, {"$set": {"status": "archived"}})
            log_audit(actor["_id"], "user.archive", "user", uid)
            return api_response({"id": str(uid), "archived": True}, "Student has exam history and was archived")
        db.students.delete_one({"userId": uid})
        db.enrollments.delete_many({"studentId": uid})
    elif user.get("role") == "faculty":
        if db.examinations.find_one({"createdBy": uid}):
            db.users.update_one({"_id": uid}, {"$set": {"isActive": False, "updatedAt": utc_now()}})
            db.faculty.update_one({"userId": uid}, {"$set": {"status": "archived"}})
            log_audit(actor["_id"], "user.archive", "user", uid)
            return api_response({"id": str(uid), "archived": True}, "Faculty has created examinations and was archived")
        db.faculty.delete_one({"userId": uid})

    db.users.delete_one({"_id": uid})
    log_audit(actor["_id"], "user.delete", "user", uid)
    return api_response({"id": str(uid), "deleted": True}, "User deleted")


@router.post("/admin/students/import")
async def bulk_import_students(file: UploadFile = File(...), actor: dict = Depends(require_roles("admin"))):
    filename = (file.filename or "").lower()
    raw = await file.read()
    rows = []

    try:
        if filename.endswith(".csv"):
            content = raw.decode("utf-8-sig")
            rows = list(csv.DictReader(io.StringIO(content)))
        elif filename.endswith(".xlsx"):
            wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True)
            ws = wb.active
            data_rows = list(ws.iter_rows(values_only=True))
            if data_rows:
                headers = [str(h).strip() if h is not None else "" for h in data_rows[0]]
                for r in data_rows[1:]:
                    rows.append({headers[i]: (r[i] if i < len(r) else None) for i in range(len(headers))})
        else:
            return api_error("Unsupported file format. Upload .csv or .xlsx.", 400)
    except Exception as exc:
        return api_error(f"Failed to parse import file: {exc}", 400)

    db = get_db()
    created = 0
    errors = []
    now = utc_now()

    for idx, row in enumerate(rows, start=2):
        full_name = str(row.get("fullName") or row.get("name") or "").strip()
        email = normalize_email(str(row.get("email") or ""))
        reg_no = str(row.get("registrationNumber") or row.get("regNo") or "").strip()
        default_pw = str(row.get("password") or "Student@123").strip()

        if not full_name or not validate_email(email):
            errors.append({"row": idx, "error": "Missing or invalid fullName/email"})
            continue
        if db.users.find_one({"email": email}):
            errors.append({"row": idx, "error": f"Duplicate email: {email}"})
            continue
        if reg_no and db.students.find_one({"registrationNumber": reg_no}):
            errors.append({"row": idx, "error": f"Duplicate registrationNumber: {reg_no}"})
            continue

        res = db.users.insert_one({
            "fullName": full_name,
            "email": email,
            "passwordHash": generate_password_hash(default_pw),
            "role": "student",
            "isActive": True,
            "preferences": {"notifications": True},
            "createdAt": now,
            "updatedAt": now,
            "lastLoginAt": None,
        })
        uid = res.inserted_id
        db.students.insert_one({
            "userId": uid,
            "registrationNumber": reg_no or f"REG-{str(uid)[-6:].upper()}",
            "departmentId": to_object_id(row.get("departmentId")),
            "semesterId": to_object_id(row.get("semesterId")),
            "batchId": to_object_id(row.get("batchId")),
            "section": str(row.get("section") or "A").strip(),
            "enrollmentDate": now,
            "status": "active",
        })
        created += 1

    log_audit(actor["_id"], "student.bulk_import", "student", None, metadata={"created": created, "errors": len(errors)})
    return api_response({"created": created, "errors": errors}, f"Imported {created} students")


@router.get("/admin/faculty", dependencies=[Depends(require_roles("admin", "faculty"))])
def list_faculty(page: int = 1, limit: int = 20):
    db = get_db()
    p, l, skip = paginate_params(page, limit)
    total = db.faculty.count_documents({})
    fac_docs = list(db.faculty.find({}).skip(skip).limit(l))
    user_ids = [f["userId"] for f in fac_docs if f.get("userId")]
    users_map = {u["_id"]: u for u in db.users.find({"_id": {"$in": user_ids}}, {"passwordHash": 0})}
    items = []
    for f in fac_docs:
        item = serialize_doc(f)
        u = users_map.get(f.get("userId"))
        if u:
            item["fullName"] = u.get("fullName")
            item["email"] = u.get("email")
            item["isActive"] = u.get("isActive", True)
        items.append(item)
    return api_response(items, "Faculty retrieved", meta={"page": p, "limit": l, "total": total})


@router.get("/admin/students", dependencies=[Depends(require_roles("admin", "faculty"))])
def list_students(
    page: int = 1,
    limit: int = 20,
    departmentId: Optional[str] = None,
    batchId: Optional[str] = None,
    assignedOnly: str = "false",
    user: dict = Depends(require_roles("admin", "faculty")),
):
    db = get_db()
    p, l, skip = paginate_params(page, limit)
    query = {}
    if departmentId:
        query["departmentId"] = to_object_id(departmentId)
    if batchId:
        query["batchId"] = to_object_id(batchId)

    if str(user.get("role") or "").lower() == "faculty" and assignedOnly.lower() != "false":
        fac_uid = to_object_id(user["_id"])
        assigned_subjects = list(db.subjects.find({"facultyIds": fac_uid}))
        subj_ids = [s["_id"] for s in assigned_subjects]
        fac_profile = db.faculty.find_one({"userId": fac_uid}) or {}
        fac_batches = list(fac_profile.get("assignedBatches") or [])
        direct_batch_ids = [b["_id"] for b in db.batches.find({"facultyIds": fac_uid}, {"_id": 1})]
        subject_batch_ids = [
            b["_id"]
            for b in db.batches.find({"subjectIds": {"$in": subj_ids}})
        ] if subj_ids else []
        all_fac_batches = list(dict.fromkeys([*fac_batches, *direct_batch_ids, *subject_batch_ids]))
        enrolled_user_ids = [
            e["studentId"]
            for e in db.enrollments.find({"subjectId": {"$in": subj_ids}, "status": "active"})
            if e.get("studentId")
        ] if subj_ids else []

        or_clauses = [{"facultyId": fac_uid}]
        if enrolled_user_ids:
            or_clauses.append({"userId": {"$in": enrolled_user_ids}})
        if subj_ids:
            or_clauses.append({"subjectIds": {"$in": subj_ids}})
        if all_fac_batches:
            or_clauses.append({"batchId": {"$in": all_fac_batches}})
        if or_clauses:
            query["$or"] = or_clauses
        else:
            return api_response([], "Students retrieved", meta={"page": p, "limit": l, "total": 0})
    total = db.students.count_documents(query)
    stu_docs = list(db.students.find(query).skip(skip).limit(l))
    user_ids = [s["userId"] for s in stu_docs if s.get("userId")]
    users_map = {u["_id"]: u for u in db.users.find({"_id": {"$in": user_ids}}, {"passwordHash": 0})}
    enr_map = {}
    for en in db.enrollments.find({"studentId": {"$in": user_ids}, "status": "active"}):
        enr_map.setdefault(en["studentId"], []).append(str(en["subjectId"]))
    items = []
    for s in stu_docs:
        item = serialize_doc(s)
        existing_subjs = item.get("subjectIds") or []
        item["subjectIds"] = list(dict.fromkeys([*existing_subjs, *enr_map.get(s.get("userId"), [])]))
        u = users_map.get(s.get("userId"))
        if u:
            item["fullName"] = u.get("fullName")
            item["email"] = u.get("email")
            item["isActive"] = u.get("isActive", True)
        items.append(item)
    return api_response(items, "Students retrieved", meta={"page": p, "limit": l, "total": total})
