import csv
import io
from flask import Blueprint, request
from werkzeug.security import generate_password_hash
import openpyxl
from database import get_db
from middleware.auth import role_required, get_current_user
from services.audit_service import log_audit
from utils.helpers import api_response, api_error, paginate_params, to_object_id, serialize_doc, utc_now
from validators.common import normalize_email, validate_email, validate_password_strength

admin_user_bp = Blueprint("admin_users", __name__, url_prefix="/api/v1")


@admin_user_bp.route("/admin/users", methods=["GET"])
@role_required("admin")
def list_users():
    db = get_db()
    page, limit, skip = paginate_params(request.args)
    query = {}
    role = request.args.get("role")
    if role:
        query["role"] = role
    if request.args.get("isActive") is not None:
        query["isActive"] = request.args.get("isActive").lower() == "true"
    search = (request.args.get("search") or "").strip()
    if search:
        regex = {"$regex": search, "$options": "i"}
        query["$or"] = [{"fullName": regex}, {"email": regex}]

    total = db.users.count_documents(query)
    users = list(db.users.find(query, {"passwordHash": 0}).sort("createdAt", -1).skip(skip).limit(limit))
    return api_response(
        serialize_doc(users),
        "Users retrieved",
        meta={"page": page, "limit": limit, "total": total, "totalPages": max(1, (total + limit - 1) // limit)},
    )


@admin_user_bp.route("/admin/users", methods=["POST"])
@role_required("admin")
def create_user():
    actor = get_current_user()
    data = request.get_json(silent=True) or {}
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
        db.students.insert_one({
            "userId": uid,
            "registrationNumber": reg_no,
            "departmentId": to_object_id(data.get("departmentId")),
            "courseId": to_object_id(data.get("courseId")),
            "semesterId": to_object_id(data.get("semesterId")),
            "batchId": to_object_id(data.get("batchId")),
            "section": (data.get("section") or "A").strip(),
            "enrollmentDate": now,
            "status": "active",
        })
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


@admin_user_bp.route("/admin/users/<user_id>", methods=["GET"])
@role_required("admin")
def get_user_detail(user_id):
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


@admin_user_bp.route("/admin/users/<user_id>", methods=["PATCH"])
@role_required("admin")
def update_user(user_id):
    actor = get_current_user()
    db = get_db()
    uid = to_object_id(user_id)
    user = db.users.find_one({"_id": uid}) if uid else None
    if not user:
        return api_error("User not found.", 404)
    data = request.get_json(silent=True) or {}
    updates = {"updatedAt": utc_now()}
    if "fullName" in data and data["fullName"]:
        updates["fullName"] = data["fullName"].strip()
    if "isActive" in data:
        updates["isActive"] = bool(data["isActive"])
    db.users.update_one({"_id": uid}, {"$set": updates})

    if user["role"] == "student":
        p_updates = {}
        for f in ("departmentId", "courseId", "semesterId", "batchId"):
            if f in data:
                p_updates[f] = to_object_id(data[f])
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


@admin_user_bp.route("/admin/users/<user_id>/status", methods=["PATCH"])
@role_required("admin")
def toggle_user_status(user_id):
    actor = get_current_user()
    db = get_db()
    uid = to_object_id(user_id)
    user = db.users.find_one({"_id": uid}) if uid else None
    if not user:
        return api_error("User not found.", 404)
    data = request.get_json(silent=True) or {}
    is_active = bool(data.get("isActive", not user.get("isActive", True)))
    db.users.update_one({"_id": uid}, {"$set": {"isActive": is_active, "updatedAt": utc_now()}})
    log_audit(actor["_id"], "user.status_change", "user", uid, metadata={"isActive": is_active})
    return api_response({"id": str(uid), "isActive": is_active}, "User status updated")


@admin_user_bp.route("/admin/students/import", methods=["POST"])
@role_required("admin")
def bulk_import_students():
    actor = get_current_user()
    if "file" not in request.files:
        return api_error("CSV or Excel file is required.", 400)
    file = request.files["file"]
    filename = (file.filename or "").lower()
    rows = []

    try:
        if filename.endswith(".csv"):
            content = file.read().decode("utf-8-sig")
            reader = csv.DictReader(io.StringIO(content))
            rows = list(reader)
        elif filename.endswith(".xlsx"):
            wb = openpyxl.load_workbook(file, read_only=True)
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
            "courseId": to_object_id(row.get("courseId")),
            "semesterId": to_object_id(row.get("semesterId")),
            "batchId": to_object_id(row.get("batchId")),
            "section": str(row.get("section") or "A").strip(),
            "enrollmentDate": now,
            "status": "active",
        })
        created += 1

    log_audit(actor["_id"], "student.bulk_import", "student", None, metadata={"created": created, "errors": len(errors)})
    return api_response({"created": created, "errors": errors}, f"Imported {created} students")


@admin_user_bp.route("/admin/faculty", methods=["GET"])
@role_required("admin", "faculty")
def list_faculty():
    db = get_db()
    page, limit, skip = paginate_params(request.args)
    total = db.faculty.count_documents({})
    fac_docs = list(db.faculty.find({}).skip(skip).limit(limit))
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
    return api_response(items, "Faculty retrieved", meta={"page": page, "limit": limit, "total": total})


@admin_user_bp.route("/admin/students", methods=["GET"])
@role_required("admin", "faculty")
def list_students():
    db = get_db()
    page, limit, skip = paginate_params(request.args)
    query = {}
    if request.args.get("departmentId"):
        query["departmentId"] = to_object_id(request.args.get("departmentId"))
    if request.args.get("batchId"):
        query["batchId"] = to_object_id(request.args.get("batchId"))
    total = db.students.count_documents(query)
    stu_docs = list(db.students.find(query).skip(skip).limit(limit))
    user_ids = [s["userId"] for s in stu_docs if s.get("userId")]
    users_map = {u["_id"]: u for u in db.users.find({"_id": {"$in": user_ids}}, {"passwordHash": 0})}
    items = []
    for s in stu_docs:
        item = serialize_doc(s)
        u = users_map.get(s.get("userId"))
        if u:
            item["fullName"] = u.get("fullName")
            item["email"] = u.get("email")
            item["isActive"] = u.get("isActive", True)
        items.append(item)
    return api_response(items, "Students retrieved", meta={"page": page, "limit": limit, "total": total})
