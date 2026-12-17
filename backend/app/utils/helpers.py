from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId
from fastapi.responses import JSONResponse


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


def api_response(data=None, message="Success", status_code=200, meta=None):
    payload = {"success": 200 <= status_code < 300, "message": message}
    if data is not None:
        payload["data"] = serialize_doc(data)
    if meta is not None:
        payload["meta"] = meta
    return JSONResponse(content=payload, status_code=status_code)


def api_error(message="An error occurred", status_code=400, errors=None, code=None):
    payload = {"success": False, "message": message}
    if code:
        payload["code"] = code
    if errors:
        payload["errors"] = errors
    return JSONResponse(content=payload, status_code=status_code)


def paginate_params(page=1, limit=20, max_limit=100):
    p = max(1, int(page or 1))
    l = min(max_limit, max(1, int(limit or 20)))
    skip = (p - 1) * l
    return p, l, skip


def sanitize_spreadsheet_cell(value):
    """Prevent CSV/Excel formula injection in user-controlled text."""
    if value is None:
        return ""
    s = str(value)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s
