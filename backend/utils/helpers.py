from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId
from flask import jsonify


def utc_now():
    return datetime.now(timezone.utc)


def to_object_id(value):
    if isinstance(value, ObjectId):
        return value
    if not value or not isinstance(value, str):
        return None
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None


def serialize_doc(doc):
    if doc is None:
        return None
    if isinstance(doc, list):
        return [serialize_doc(item) for item in doc]
    if isinstance(doc, dict):
        result = {}
        for k, v in doc.items():
            if k == "_id":
                result["id"] = str(v)
            elif isinstance(v, ObjectId):
                result[k] = str(v)
            elif isinstance(v, datetime):
                dt = v if v.tzinfo else v.replace(tzinfo=timezone.utc)
                result[k] = dt.isoformat()
            elif isinstance(v, (dict, list)):
                result[k] = serialize_doc(v)
            else:
                result[k] = v
        return result
    if isinstance(doc, ObjectId):
        return str(doc)
    if isinstance(doc, datetime):
        dt = doc if doc.tzinfo else doc.replace(tzinfo=timezone.utc)
        return dt.isoformat()
    return doc


def api_response(data=None, message="Success", status=200, meta=None):
    payload = {"success": 200 <= status < 300, "message": message}
    if data is not None:
        payload["data"] = serialize_doc(data)
    if meta is not None:
        payload["meta"] = meta
    return jsonify(payload), status


def api_error(message="An error occurred", status=400, errors=None, code=None):
    payload = {"success": False, "message": message}
    if code:
        payload["code"] = code
    if errors:
        payload["errors"] = errors
    return jsonify(payload), status


def paginate_params(args, default_limit=20, max_limit=100):
    try:
        page = max(1, int(args.get("page", 1)))
    except (ValueError, TypeError):
        page = 1
    try:
        limit = min(max_limit, max(1, int(args.get("limit", default_limit))))
    except (ValueError, TypeError):
        limit = default_limit
    skip = (page - 1) * limit
    return page, limit, skip


def sanitize_spreadsheet_cell(value):
    """Prevent CSV/Excel formula injection in user-controlled text."""
    if value is None:
        return ""
    s = str(value)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s
