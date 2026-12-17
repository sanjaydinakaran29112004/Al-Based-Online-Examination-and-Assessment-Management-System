import time
import uuid
from collections import defaultdict
from datetime import datetime, timezone
import jwt
from fastapi import Depends, HTTPException, Request
from app.config import Settings
from app.database import get_db
from app.utils.helpers import to_object_id


class APIError(Exception):
    def __init__(self, message: str, status_code: int = 400, code: str = None, errors: dict = None):
        self.message = message
        self.status_code = status_code
        self.code = code
        self.errors = errors


def create_access_token(identity: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": identity,
        "role": role,
        "type": "access",
        "jti": str(uuid.uuid4()),
        "csrf": str(uuid.uuid4()),
        "iat": now,
        "nbf": now,
        "exp": now + Settings.JWT_ACCESS_TOKEN_EXPIRES,
    }
    return jwt.encode(payload, Settings.JWT_SECRET_KEY, algorithm=Settings.JWT_ALGORITHM)


def create_refresh_token(identity: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": identity,
        "role": role,
        "type": "refresh",
        "jti": str(uuid.uuid4()),
        "csrf": str(uuid.uuid4()),
        "iat": now,
        "nbf": now,
        "exp": now + Settings.JWT_REFRESH_TOKEN_EXPIRES,
    }
    return jwt.encode(payload, Settings.JWT_SECRET_KEY, algorithm=Settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, Settings.JWT_SECRET_KEY, algorithms=[Settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise APIError("Session expired. Please log in again.", 401, code="TOKEN_EXPIRED")
    except jwt.InvalidTokenError:
        raise APIError("Invalid authentication token.", 401, code="INVALID_TOKEN")


def _extract_token(request: Request, token_type: str = "access"):
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip(), "header"

    cookie_name = Settings.JWT_ACCESS_COOKIE_NAME if token_type == "access" else Settings.JWT_REFRESH_COOKIE_NAME
    cookie_token = request.cookies.get(cookie_name)
    if cookie_token:
        return cookie_token, "cookie"

    return None, None


def _verify_and_load_user(request: Request, expected_type: str = "access"):
    token, source = _extract_token(request, expected_type)
    if not token:
        raise APIError("Authentication token is missing.", 401, code="UNAUTHORIZED")

    payload = decode_token(token)
    if payload.get("type") != expected_type:
        raise APIError("Invalid token type.", 401, code="INVALID_TOKEN")

    if source == "cookie" and getattr(request.app.state, "csrf_protect", Settings.JWT_COOKIE_CSRF_PROTECT):
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            csrf_header = request.headers.get("X-CSRF-TOKEN")
            if not csrf_header or csrf_header != payload.get("csrf"):
                raise APIError("Missing or invalid CSRF token.", 401, code="CSRF_ERROR")

    jti = payload.get("jti")
    db = get_db()
    if jti and db.revoked_tokens.find_one({"tokenId": jti}) is not None:
        raise APIError("Token has been revoked.", 401, code="TOKEN_REVOKED")

    uid = to_object_id(payload.get("sub"))
    user = db.users.find_one({"_id": uid}) if uid else None
    if not user or not user.get("isActive", True):
        raise APIError("Authentication required or account deactivated", 401, code="UNAUTHORIZED")

    user.pop("passwordHash", None)
    return user, payload


def get_current_user(request: Request) -> dict:
    user, _ = _verify_and_load_user(request, expected_type="access")
    return user


def get_refresh_payload(request: Request) -> dict:
    _, payload = _verify_and_load_user(request, expected_type="refresh")
    return payload


def get_optional_token_payload(request: Request):
    token, _ = _extract_token(request, "access")
    if not token:
        return None
    try:
        return decode_token(token)
    except APIError:
        return None


def require_roles(*roles):
    normalized_roles = {str(r).strip().lower() for r in roles}

    def dependency(user: dict = Depends(get_current_user)) -> dict:
        user_role = str(user.get("role") or "").strip().lower()
        if user_role in ("admin", "superadmin", "administrator"):
            return user
        if user_role not in normalized_roles:
            raise APIError("You do not have permission to perform this action", 403, code="FORBIDDEN")
        return user

    return dependency


def is_faculty_owner(user: dict, resource_owner_id) -> bool:
    if not user:
        return False
    if str(user.get("role") or "").strip().lower() in ("admin", "superadmin", "administrator"):
        return True
    return str(user.get("_id")) == str(resource_owner_id)


# Lightweight sliding-window rate limiter
_RATE_BUCKETS = defaultdict(list)


def rate_limit(max_calls: int = 20, window_seconds: int = 60):
    def dependency(request: Request):
        if not getattr(request.app.state, "ratelimit_enabled", Settings.RATELIMIT_ENABLED):
            return
        client_ip = request.client.host if request.client else "unknown"
        key = f"{client_ip}:{request.url.path}"
        now = time.time()
        bucket = [ts for ts in _RATE_BUCKETS[key] if now - ts < window_seconds]
        if len(bucket) >= max_calls:
            raise APIError("Too many requests. Please slow down.", 429, code="RATE_LIMITED")
        bucket.append(now)
        _RATE_BUCKETS[key] = bucket
    return dependency
