import uuid
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token, create_refresh_token
from database import get_db
from utils.helpers import utc_now, to_object_id, serialize_doc
from validators.common import normalize_email, validate_email, validate_password_strength
from services.audit_service import log_audit


def register_student(data, public_registration_enabled=True):
    if not public_registration_enabled:
        return None, ("Public registration is currently disabled.", 403)

    full_name = (data.get("fullName") or "").strip()
    email = normalize_email(data.get("email"))
    password = data.get("password") or ""

    if not full_name:
        return None, ("Full name is required.", 400)
    if not validate_email(email):
        return None, ("A valid email address is required.", 400)
    ok, msg = validate_password_strength(password)
    if not ok:
        return None, (msg, 400)

    db = get_db()
    if db.users.find_one({"email": email}):
        return None, ("An account with this email already exists.", 409)

    reg_no = (data.get("registrationNumber") or "").strip()
    if reg_no and db.students.find_one({"registrationNumber": reg_no}):
        return None, ("Registration number already exists.", 409)

    now = utc_now()
    user_doc = {
        "fullName": full_name,
        "email": email,
        "passwordHash": generate_password_hash(password),
        "role": "student",
        "isActive": True,
        "preferences": {"notifications": True},
        "createdAt": now,
        "updatedAt": now,
        "lastLoginAt": None,
    }
    res = db.users.insert_one(user_doc)
    user_id = res.inserted_id

    student_doc = {
        "userId": user_id,
        "registrationNumber": reg_no or f"REG-{str(user_id)[-6:].upper()}",
        "departmentId": to_object_id(data.get("departmentId")),
        "courseId": to_object_id(data.get("courseId")),
        "semesterId": to_object_id(data.get("semesterId")),
        "batchId": to_object_id(data.get("batchId")),
        "section": (data.get("section") or "").strip() or None,
        "enrollmentDate": now,
        "status": "active",
    }
    db.students.insert_one(student_doc)

    log_audit(user_id, "auth.register", "user", user_id, metadata={"role": "student"})
    user_doc["_id"] = user_id
    user_doc.pop("passwordHash", None)
    return serialize_doc(user_doc), None


def authenticate_user(email, password):
    norm_email = normalize_email(email)
    if not norm_email or not password:
        return None, ("Email and password are required.", 400)

    db = get_db()
    user = db.users.find_one({"email": norm_email})
    if not user or not check_password_hash(user.get("passwordHash", ""), password):
        log_audit(None, "auth.login_failed", "user", norm_email, outcome="failure")
        return None, ("Invalid email or password.", 401)

    if not user.get("isActive", True):
        return None, ("Account is deactivated. Contact administrator.", 403)

    now = utc_now()
    db.users.update_one({"_id": user["_id"]}, {"$set": {"lastLoginAt": now, "updatedAt": now}})

    uid_str = str(user["_id"])
    additional_claims = {"role": user["role"]}
    access_token = create_access_token(identity=uid_str, additional_claims=additional_claims)
    refresh_token = create_refresh_token(identity=uid_str, additional_claims=additional_claims)

    user.pop("passwordHash", None)
    user["lastLoginAt"] = now
    log_audit(user["_id"], "auth.login", "user", user["_id"])

    return {
        "user": serialize_doc(user),
        "accessToken": access_token,
        "refreshToken": refresh_token,
    }, None


def revoke_token(jti, exp_timestamp):
    if not jti:
        return
    db = get_db()
    from datetime import datetime, timezone
    expires_at = datetime.fromtimestamp(exp_timestamp, tz=timezone.utc) if exp_timestamp else utc_now()
    db.revoked_tokens.update_one(
        {"tokenId": jti},
        {"$set": {"tokenId": jti, "expiresAt": expires_at, "createdAt": utc_now()}},
        upsert=True,
    )


def update_user_profile(user_id, data):
    db = get_db()
    uid = to_object_id(user_id)
    updates = {"updatedAt": utc_now()}
    if "fullName" in data and isinstance(data["fullName"], str) and data["fullName"].strip():
        updates["fullName"] = data["fullName"].strip()
    if "preferences" in data and isinstance(data["preferences"], dict):
        updates["preferences"] = data["preferences"]

    db.users.update_one({"_id": uid}, {"$set": updates})
    user = db.users.find_one({"_id": uid}, {"passwordHash": 0})
    log_audit(uid, "auth.profile_update", "user", uid)
    return serialize_doc(user)


def change_user_password(user_id, current_password, new_password):
    db = get_db()
    uid = to_object_id(user_id)
    user = db.users.find_one({"_id": uid})
    if not user or not check_password_hash(user.get("passwordHash", ""), current_password or ""):
        return False, ("Current password is incorrect.", 400)

    ok, msg = validate_password_strength(new_password)
    if not ok:
        return False, (msg, 400)

    db.users.update_one(
        {"_id": uid},
        {"$set": {"passwordHash": generate_password_hash(new_password), "updatedAt": utc_now()}},
    )
    log_audit(uid, "auth.change_password", "user", uid)
    return True, None
