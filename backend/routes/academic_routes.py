from flask import Blueprint, request
from middleware.auth import auth_required, role_required, get_current_user
from database import get_db
from services.academic_service import (
    list_entities,
    create_department,
    update_department,
    delete_or_archive_entity,
    create_academic_year,
    create_semester,
    create_course,
    create_subject,
    create_batch,
    create_enrollment,
)
from utils.helpers import api_response, api_error, paginate_params, to_object_id, serialize_doc, utc_now

academic_bp = Blueprint("academic", __name__, url_prefix="/api/v1")


def _generic_update(col_name, entity_id, data, allowed_fields):
    db = get_db()
    oid = to_object_id(entity_id)
    if not oid or not db[col_name].find_one({"_id": oid}):
        return None, ("Record not found.", 404)
    updates = {"updatedAt": utc_now()}
    for f in allowed_fields:
        if f in data:
            if f.endswith("Id"):
                updates[f] = to_object_id(data[f])
            elif f == "facultyIds" and isinstance(data[f], list):
                updates[f] = [to_object_id(x) for x in data[f] if to_object_id(x)]
            else:
                updates[f] = data[f]
    db[col_name].update_one({"_id": oid}, {"$set": updates})
    return serialize_doc(db[col_name].find_one({"_id": oid})), None


# --- Departments ---
@academic_bp.route("/departments", methods=["GET"])
@auth_required
def get_departments():
    page, limit, _ = paginate_params(request.args)
    filters = {}
    if request.args.get("isActive") is not None:
        filters["isActive"] = request.args.get("isActive").lower() == "true"
    items, meta = list_entities("departments", filters, request.args.get("search"), ["name", "code"], page, limit)
    return api_response(items, "Departments retrieved", meta=meta)


@academic_bp.route("/departments", methods=["POST"])
@role_required("admin")
def post_department():
    user = get_current_user()
    doc, err = create_department(request.get_json(silent=True) or {}, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Department created", 201)


@academic_bp.route("/departments/<dept_id>", methods=["PATCH"])
@role_required("admin")
def patch_department(dept_id):
    user = get_current_user()
    doc, err = update_department(dept_id, request.get_json(silent=True) or {}, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Department updated")


@academic_bp.route("/departments/<dept_id>", methods=["DELETE"])
@role_required("admin")
def delete_department(dept_id):
    user = get_current_user()
    res, err = delete_or_archive_entity(
        "departments",
        dept_id,
        [("courses", "departmentId", "Cannot archive department referenced by courses.")],
        user["_id"],
        "department",
    )
    if err:
        return api_error(err[0], err[1])
    return api_response(res, "Department archived")


# --- Academic Years ---
@academic_bp.route("/academic-years", methods=["GET"])
@auth_required
def get_academic_years():
    page, limit, _ = paginate_params(request.args)
    items, meta = list_entities("academic_years", {}, request.args.get("search"), ["name"], page, limit)
    return api_response(items, "Academic years retrieved", meta=meta)


@academic_bp.route("/academic-years", methods=["POST"])
@role_required("admin")
def post_academic_year():
    user = get_current_user()
    doc, err = create_academic_year(request.get_json(silent=True) or {}, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Academic year created", 201)


@academic_bp.route("/academic-years/<ay_id>", methods=["PATCH"])
@role_required("admin")
def patch_academic_year(ay_id):
    doc, err = _generic_update("academic_years", ay_id, request.get_json(silent=True) or {}, ["name", "startDate", "endDate", "isActive"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Academic year updated")


# --- Semesters ---
@academic_bp.route("/semesters", methods=["GET"])
@auth_required
def get_semesters():
    page, limit, _ = paginate_params(request.args)
    filters = {}
    if request.args.get("academicYearId"):
        filters["academicYearId"] = to_object_id(request.args.get("academicYearId"))
    items, meta = list_entities("semesters", filters, request.args.get("search"), ["name"], page, limit)
    return api_response(items, "Semesters retrieved", meta=meta)


@academic_bp.route("/semesters", methods=["POST"])
@role_required("admin")
def post_semester():
    user = get_current_user()
    doc, err = create_semester(request.get_json(silent=True) or {}, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Semester created", 201)


@academic_bp.route("/semesters/<sem_id>", methods=["PATCH"])
@role_required("admin")
def patch_semester(sem_id):
    doc, err = _generic_update("semesters", sem_id, request.get_json(silent=True) or {}, ["name", "number", "academicYearId", "startDate", "endDate", "isActive"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Semester updated")


# --- Courses ---
@academic_bp.route("/courses", methods=["GET"])
@auth_required
def get_courses():
    page, limit, _ = paginate_params(request.args)
    filters = {}
    if request.args.get("departmentId"):
        filters["departmentId"] = to_object_id(request.args.get("departmentId"))
    items, meta = list_entities("courses", filters, request.args.get("search"), ["name", "code"], page, limit)
    return api_response(items, "Courses retrieved", meta=meta)


@academic_bp.route("/courses", methods=["POST"])
@role_required("admin")
def post_course():
    user = get_current_user()
    doc, err = create_course(request.get_json(silent=True) or {}, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Course created", 201)


@academic_bp.route("/courses/<course_id>", methods=["PATCH"])
@role_required("admin")
def patch_course(course_id):
    doc, err = _generic_update("courses", course_id, request.get_json(silent=True) or {}, ["name", "code", "departmentId", "duration", "description", "isActive"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Course updated")


# --- Subjects ---
@academic_bp.route("/subjects", methods=["GET"])
@auth_required
def get_subjects():
    user = get_current_user()
    page, limit, _ = paginate_params(request.args)
    filters = {}
    if request.args.get("courseId"):
        filters["courseId"] = to_object_id(request.args.get("courseId"))
    if request.args.get("semesterId"):
        filters["semesterId"] = to_object_id(request.args.get("semesterId"))
    if user.get("role") == "faculty" and request.args.get("assignedOnly", "false").lower() == "true":
        filters["facultyIds"] = to_object_id(user["_id"])
    items, meta = list_entities("subjects", filters, request.args.get("search"), ["name", "code"], page, limit)
    return api_response(items, "Subjects retrieved", meta=meta)


@academic_bp.route("/subjects", methods=["POST"])
@role_required("admin")
def post_subject():
    user = get_current_user()
    doc, err = create_subject(request.get_json(silent=True) or {}, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Subject created", 201)


@academic_bp.route("/subjects/<subject_id>", methods=["PATCH"])
@role_required("admin")
def patch_subject(subject_id):
    doc, err = _generic_update("subjects", subject_id, request.get_json(silent=True) or {}, ["name", "code", "courseId", "semesterId", "topics", "credits", "facultyIds", "isActive"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Subject updated")


@academic_bp.route("/subjects/<subject_id>", methods=["DELETE"])
@role_required("admin")
def delete_subject(subject_id):
    user = get_current_user()
    res, err = delete_or_archive_entity(
        "subjects",
        subject_id,
        [("examinations", "subjectId", "Cannot archive subject referenced by examinations.")],
        user["_id"],
        "subject",
    )
    if err:
        return api_error(err[0], err[1])
    return api_response(res, "Subject archived")


# --- Batches ---
@academic_bp.route("/batches", methods=["GET"])
@auth_required
def get_batches():
    page, limit, _ = paginate_params(request.args)
    filters = {}
    if request.args.get("courseId"):
        filters["courseId"] = to_object_id(request.args.get("courseId"))
    items, meta = list_entities("batches", filters, request.args.get("search"), ["name", "section"], page, limit)
    return api_response(items, "Batches retrieved", meta=meta)


@academic_bp.route("/batches", methods=["POST"])
@role_required("admin")
def post_batch():
    user = get_current_user()
    doc, err = create_batch(request.get_json(silent=True) or {}, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Batch created", 201)


@academic_bp.route("/batches/<batch_id>", methods=["PATCH"])
@role_required("admin")
def patch_batch(batch_id):
    doc, err = _generic_update("batches", batch_id, request.get_json(silent=True) or {}, ["name", "departmentId", "courseId", "semesterId", "academicYearId", "section", "facultyIds", "isActive"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Batch updated")


# --- Enrollments ---
@academic_bp.route("/enrollments", methods=["GET"])
@role_required("admin", "faculty")
def get_enrollments():
    page, limit, _ = paginate_params(request.args)
    filters = {}
    if request.args.get("subjectId"):
        filters["subjectId"] = to_object_id(request.args.get("subjectId"))
    if request.args.get("studentId"):
        filters["studentId"] = to_object_id(request.args.get("studentId"))
    items, meta = list_entities("enrollments", filters, None, None, page, limit)
    return api_response(items, "Enrollments retrieved", meta=meta)


@academic_bp.route("/enrollments", methods=["POST"])
@role_required("admin")
def post_enrollment():
    user = get_current_user()
    doc, err = create_enrollment(request.get_json(silent=True) or {}, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Enrollment created", 201)
