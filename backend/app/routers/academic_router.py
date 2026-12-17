from typing import Optional
from fastapi import APIRouter, Body, Depends
from app.database import get_db
from app.dependencies.auth import get_current_user, require_roles
from app.services.academic_service import (
    create_academic_year,
    create_batch,
    create_course,
    create_department,
    create_enrollment,
    create_semester,
    create_subject,
    delete_or_archive_entity,
    list_entities,
    update_department,
)
from app.utils.helpers import api_error, api_response, paginate_params, serialize_doc, to_object_id, utc_now

router = APIRouter(prefix="/api/v1", tags=["Academic Management"])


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
@router.get("/departments", dependencies=[Depends(get_current_user)])
def get_departments(page: int = 1, limit: int = 20, search: Optional[str] = None, isActive: Optional[str] = None):
    p, l, _ = paginate_params(page, limit)
    filters = {}
    if isActive is not None:
        filters["isActive"] = isActive.lower() == "true"
    items, meta = list_entities("departments", filters, search, ["name", "code"], p, l)
    return api_response(items, "Departments retrieved", meta=meta)


@router.post("/departments")
def post_department(data: dict = Body(default={}), user: dict = Depends(require_roles("admin"))):
    doc, err = create_department(data, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Department created", 201)


@router.patch("/departments/{dept_id}")
def patch_department(dept_id: str, data: dict = Body(default={}), user: dict = Depends(require_roles("admin"))):
    doc, err = update_department(dept_id, data, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Department updated")


@router.delete("/departments/{dept_id}")
def delete_department(dept_id: str, user: dict = Depends(require_roles("admin"))):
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
@router.get("/academic-years", dependencies=[Depends(get_current_user)])
def get_academic_years(page: int = 1, limit: int = 20, search: Optional[str] = None):
    p, l, _ = paginate_params(page, limit)
    items, meta = list_entities("academic_years", {}, search, ["name"], p, l)
    return api_response(items, "Academic years retrieved", meta=meta)


@router.post("/academic-years")
def post_academic_year(data: dict = Body(default={}), user: dict = Depends(require_roles("admin"))):
    doc, err = create_academic_year(data, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Academic year created", 201)


@router.patch("/academic-years/{ay_id}", dependencies=[Depends(require_roles("admin"))])
def patch_academic_year(ay_id: str, data: dict = Body(default={})):
    doc, err = _generic_update("academic_years", ay_id, data, ["name", "startDate", "endDate", "isActive"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Academic year updated")


# --- Semesters ---
@router.get("/semesters", dependencies=[Depends(get_current_user)])
def get_semesters(page: int = 1, limit: int = 20, search: Optional[str] = None, academicYearId: Optional[str] = None):
    p, l, _ = paginate_params(page, limit)
    filters = {}
    if academicYearId:
        filters["academicYearId"] = to_object_id(academicYearId)
    items, meta = list_entities("semesters", filters, search, ["name"], p, l)
    return api_response(items, "Semesters retrieved", meta=meta)


@router.post("/semesters")
def post_semester(data: dict = Body(default={}), user: dict = Depends(require_roles("admin"))):
    doc, err = create_semester(data, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Semester created", 201)


@router.patch("/semesters/{sem_id}", dependencies=[Depends(require_roles("admin"))])
def patch_semester(sem_id: str, data: dict = Body(default={})):
    doc, err = _generic_update("semesters", sem_id, data, ["name", "number", "academicYearId", "startDate", "endDate", "isActive"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Semester updated")


# --- Courses ---
@router.get("/courses", dependencies=[Depends(get_current_user)])
def get_courses(page: int = 1, limit: int = 20, search: Optional[str] = None, departmentId: Optional[str] = None):
    p, l, _ = paginate_params(page, limit)
    filters = {}
    if departmentId:
        filters["departmentId"] = to_object_id(departmentId)
    items, meta = list_entities("courses", filters, search, ["name", "code"], p, l)
    return api_response(items, "Courses retrieved", meta=meta)


@router.post("/courses")
def post_course(data: dict = Body(default={}), user: dict = Depends(require_roles("admin"))):
    doc, err = create_course(data, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Course created", 201)


@router.patch("/courses/{course_id}", dependencies=[Depends(require_roles("admin"))])
def patch_course(course_id: str, data: dict = Body(default={})):
    doc, err = _generic_update("courses", course_id, data, ["name", "code", "departmentId", "duration", "description", "isActive"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Course updated")


# --- Subjects ---
@router.get("/subjects")
def get_subjects(
    page: int = 1,
    limit: int = 20,
    search: Optional[str] = None,
    courseId: Optional[str] = None,
    semesterId: Optional[str] = None,
    assignedOnly: str = "false",
    user: dict = Depends(get_current_user),
):
    p, l, _ = paginate_params(page, limit)
    filters = {}
    if courseId:
        filters["courseId"] = to_object_id(courseId)
    if semesterId:
        filters["semesterId"] = to_object_id(semesterId)
    if user.get("role") == "faculty" and assignedOnly.lower() == "true":
        filters["facultyIds"] = to_object_id(user["_id"])
    items, meta = list_entities("subjects", filters, search, ["name", "code"], p, l)
    return api_response(items, "Subjects retrieved", meta=meta)


@router.post("/subjects")
def post_subject(data: dict = Body(default={}), user: dict = Depends(require_roles("admin"))):
    doc, err = create_subject(data, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Subject created", 201)


@router.patch("/subjects/{subject_id}", dependencies=[Depends(require_roles("admin"))])
def patch_subject(subject_id: str, data: dict = Body(default={})):
    doc, err = _generic_update("subjects", subject_id, data, ["name", "code", "courseId", "semesterId", "topics", "credits", "facultyIds", "isActive"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Subject updated")


@router.delete("/subjects/{subject_id}")
def delete_subject(subject_id: str, user: dict = Depends(require_roles("admin"))):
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
@router.get("/batches", dependencies=[Depends(get_current_user)])
def get_batches(page: int = 1, limit: int = 20, search: Optional[str] = None, courseId: Optional[str] = None):
    p, l, _ = paginate_params(page, limit)
    filters = {}
    if courseId:
        filters["courseId"] = to_object_id(courseId)
    items, meta = list_entities("batches", filters, search, ["name", "section"], p, l)
    return api_response(items, "Batches retrieved", meta=meta)


@router.post("/batches")
def post_batch(data: dict = Body(default={}), user: dict = Depends(require_roles("admin"))):
    doc, err = create_batch(data, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Batch created", 201)


@router.patch("/batches/{batch_id}", dependencies=[Depends(require_roles("admin"))])
def patch_batch(batch_id: str, data: dict = Body(default={})):
    doc, err = _generic_update("batches", batch_id, data, ["name", "departmentId", "courseId", "semesterId", "academicYearId", "section", "facultyIds", "isActive"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Batch updated")


# --- Enrollments ---
@router.get("/enrollments", dependencies=[Depends(require_roles("admin", "faculty"))])
def get_enrollments(page: int = 1, limit: int = 20, subjectId: Optional[str] = None, studentId: Optional[str] = None):
    p, l, _ = paginate_params(page, limit)
    filters = {}
    if subjectId:
        filters["subjectId"] = to_object_id(subjectId)
    if studentId:
        filters["studentId"] = to_object_id(studentId)
    items, meta = list_entities("enrollments", filters, None, None, p, l)
    return api_response(items, "Enrollments retrieved", meta=meta)


@router.post("/enrollments")
def post_enrollment(data: dict = Body(default={}), user: dict = Depends(require_roles("admin"))):
    doc, err = create_enrollment(data, user["_id"])
    if err:
        return api_error(err[0], err[1])
    return api_response(doc, "Enrollment created", 201)
