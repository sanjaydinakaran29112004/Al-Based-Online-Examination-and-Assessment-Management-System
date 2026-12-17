import re

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")


def normalize_email(email):
    if not email or not isinstance(email, str):
        return ""
    return email.strip().lower()


def validate_email(email):
    norm = normalize_email(email)
    return bool(norm and EMAIL_REGEX.match(norm))


def validate_password_strength(password):
    if not password or not isinstance(password, str):
        return False, "Password is required."
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one digit."
    return True, ""


def validate_required_fields(data, required_fields):
    if not isinstance(data, dict):
        return False, {"body": "JSON request body is required."}
    errors = {}
    for field in required_fields:
        val = data.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            errors[field] = f"{field} is required."
    return len(errors) == 0, errors
