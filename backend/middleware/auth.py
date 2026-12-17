from functools import wraps
from flask import g
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from database import get_db
from utils.helpers import to_object_id, api_error


def _load_active_user():
    identity = get_jwt_identity()
    uid = to_object_id(identity)
    if not uid:
        return None
    db = get_db()
    user = db.users.find_one({"_id": uid})
    if not user or not user.get("isActive", True):
        return None
    user.pop("passwordHash", None)
    return user


def auth_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        user = _load_active_user()
        if not user:
            return api_error("Authentication required or account deactivated", 401, code="UNAUTHORIZED")
        g.current_user = user
        return fn(*args, **kwargs)
    return wrapper


def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user = _load_active_user()
            if not user:
                return api_error("Authentication required or account deactivated", 401, code="UNAUTHORIZED")
            if user.get("role") not in roles:
                return api_error("You do not have permission to perform this action", 403, code="FORBIDDEN")
            g.current_user = user
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def get_current_user():
    return getattr(g, "current_user", None)


def is_faculty_owner(user, resource_owner_id):
    if not user:
        return False
    if user.get("role") == "admin":
        return True
    return str(user.get("_id")) == str(resource_owner_id)
