from flask import Blueprint, request, current_app
from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity,
    get_jwt,
    create_access_token,
    set_access_cookies,
    set_refresh_cookies,
    unset_jwt_cookies,
)
from extensions import limiter
from middleware.auth import auth_required, get_current_user
from services.auth_service import (
    register_student,
    authenticate_user,
    revoke_token,
    update_user_profile,
    change_user_password,
)
from utils.helpers import api_response, api_error, serialize_doc
from database import get_db
from utils.helpers import to_object_id

auth_bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")


@auth_bp.route("/register", methods=["POST"])
@limiter.limit("10 per minute")
def register():
    data = request.get_json(silent=True) or {}
    enabled = current_app.config.get("ENABLE_PUBLIC_REGISTRATION", True)
    user, err = register_student(data, public_registration_enabled=enabled)
    if err:
        return api_error(err[0], err[1])
    return api_response(user, "Registration successful", 201)


@auth_bp.route("/login", methods=["POST"])
@limiter.limit("20 per minute")
def login():
    data = request.get_json(silent=True) or {}
    result, err = authenticate_user(data.get("email"), data.get("password"))
    if err:
        return api_error(err[0], err[1])

    resp, status = api_response(
        {"user": result["user"], "accessToken": result["accessToken"]},
        "Login successful",
        200,
    )
    set_access_cookies(resp, result["accessToken"])
    set_refresh_cookies(resp, result["refreshToken"])
    return resp, status


@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    identity = get_jwt_identity()
    claims = get_jwt()
    access_token = create_access_token(
        identity=identity,
        additional_claims={"role": claims.get("role")},
    )
    resp, status = api_response({"accessToken": access_token}, "Token refreshed", 200)
    set_access_cookies(resp, access_token)
    return resp, status


@auth_bp.route("/logout", methods=["POST"])
@jwt_required(optional=True)
def logout():
    jwt_data = get_jwt()
    if jwt_data:
        revoke_token(jwt_data.get("jti"), jwt_data.get("exp"))
    resp, status = api_response(None, "Logged out successfully", 200)
    unset_jwt_cookies(resp)
    return resp, status


@auth_bp.route("/me", methods=["GET"])
@auth_required
def me():
    user = get_current_user()
    db = get_db()
    uid = to_object_id(user["_id"])
    profile = None
    if user.get("role") == "student":
        profile = db.students.find_one({"userId": uid})
    elif user.get("role") == "faculty":
        profile = db.faculty.find_one({"userId": uid})
    data = serialize_doc(user)
    if profile:
        data["profile"] = serialize_doc(profile)
    return api_response(data, "User profile retrieved")


@auth_bp.route("/profile", methods=["PATCH"])
@auth_required
def update_profile():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    updated = update_user_profile(user["_id"], data)
    return api_response(updated, "Profile updated")


@auth_bp.route("/change-password", methods=["POST"])
@auth_required
def change_password():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    ok, err = change_user_password(
        user["_id"],
        data.get("currentPassword"),
        data.get("newPassword"),
    )
    if err:
        return api_error(err[0], err[1])
    return api_response(None, "Password changed successfully")
