from fastapi import APIRouter, Depends, Request
from app.config import Settings
from app.database import get_db
from app.dependencies.auth import (
    create_access_token,
    decode_token,
    get_current_user,
    get_optional_token_payload,
    get_refresh_payload,
    rate_limit,
)
from app.schemas.common import (
    ChangePasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
)
from app.services.auth_service import (
    authenticate_user,
    change_user_password,
    register_student,
    revoke_token,
    update_user_profile,
)
from app.utils.helpers import api_error, api_response, serialize_doc, to_object_id

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


def _set_cookie_with_csrf(resp, name: str, token: str, csrf_cookie_name: str = None, max_age: int = 7200):
    resp.set_cookie(
        key=name,
        value=token,
        httponly=True,
        secure=Settings.JWT_COOKIE_SECURE,
        samesite=Settings.JWT_COOKIE_SAMESITE,
        max_age=max_age,
    )
    if csrf_cookie_name:
        payload = decode_token(token)
        resp.set_cookie(
            key=csrf_cookie_name,
            value=payload.get("csrf", ""),
            httponly=False,
            secure=Settings.JWT_COOKIE_SECURE,
            samesite=Settings.JWT_COOKIE_SAMESITE,
            max_age=max_age,
        )


@router.post("/register", dependencies=[Depends(rate_limit(10, 60))])
def register(body: RegisterRequest, request: Request):
    enabled = getattr(request.app.state, "enable_public_registration", Settings.ENABLE_PUBLIC_REGISTRATION)
    user, err = register_student(body.model_dump(), public_registration_enabled=enabled)
    if err:
        return api_error(err[0], err[1])
    return api_response(user, "Registration successful", 201)


@router.post("/login", dependencies=[Depends(rate_limit(20, 60))])
def login(body: LoginRequest):
    result, err = authenticate_user(body.email, body.password)
    if err:
        return api_error(err[0], err[1])

    resp = api_response(
        {"user": result["user"], "accessToken": result["accessToken"]},
        "Login successful",
        200,
    )
    _set_cookie_with_csrf(
        resp,
        Settings.JWT_ACCESS_COOKIE_NAME,
        result["accessToken"],
        csrf_cookie_name=Settings.JWT_CSRF_COOKIE_NAME,
        max_age=int(Settings.JWT_ACCESS_TOKEN_EXPIRES.total_seconds()),
    )
    _set_cookie_with_csrf(
        resp,
        Settings.JWT_REFRESH_COOKIE_NAME,
        result["refreshToken"],
        max_age=int(Settings.JWT_REFRESH_TOKEN_EXPIRES.total_seconds()),
    )
    return resp


@router.post("/refresh")
def refresh(payload: dict = Depends(get_refresh_payload)):
    access_token = create_access_token(
        identity=payload["sub"],
        role=payload.get("role"),
    )
    resp = api_response({"accessToken": access_token}, "Token refreshed", 200)
    _set_cookie_with_csrf(
        resp,
        Settings.JWT_ACCESS_COOKIE_NAME,
        access_token,
        csrf_cookie_name=Settings.JWT_CSRF_COOKIE_NAME,
        max_age=int(Settings.JWT_ACCESS_TOKEN_EXPIRES.total_seconds()),
    )
    return resp


@router.post("/logout")
def logout(request: Request):
    jwt_data = get_optional_token_payload(request)
    if jwt_data:
        revoke_token(jwt_data.get("jti"), jwt_data.get("exp"))
    resp = api_response(None, "Logged out successfully", 200)
    resp.delete_cookie(Settings.JWT_ACCESS_COOKIE_NAME)
    resp.delete_cookie(Settings.JWT_REFRESH_COOKIE_NAME)
    resp.delete_cookie(Settings.JWT_CSRF_COOKIE_NAME)
    return resp


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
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


@router.patch("/profile")
def update_profile(body: ProfileUpdateRequest, user: dict = Depends(get_current_user)):
    updated = update_user_profile(user["_id"], body.model_dump(exclude_unset=True))
    return api_response(updated, "Profile updated")


@router.post("/change-password")
def change_password(body: ChangePasswordRequest, user: dict = Depends(get_current_user)):
    _, err = change_user_password(
        user["_id"],
        body.currentPassword,
        body.newPassword,
    )
    if err:
        return api_error(err[0], err[1])
    return api_response(None, "Password changed successfully")
