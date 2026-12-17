from fastapi import APIRouter, Body, Depends
from app.database import get_db
from app.dependencies.auth import get_current_user, is_faculty_owner, require_roles
from app.services.audit_service import log_audit
from app.services.evaluation_service import calculate_grade
from app.services.notification_service import notify_users
from app.utils.helpers import api_error, api_response, serialize_doc, to_object_id, utc_now

router = APIRouter(prefix="/api/v1", tags=["Results"])


@router.get("/student/results")
def get_student_results(user: dict = Depends(require_roles("student"))):
    db = get_db()
    sid = to_object_id(user["_id"])
    results = list(
        db.results.find({"studentId": sid, "status": {"$in": ["Published", "Revised", "Finalized", "Pending Evaluation"]}}).sort("createdAt", -1)
    )
    exam_ids = list({r["examinationId"] for r in results})
    exams = {e["_id"]: e for e in db.examinations.find({"_id": {"$in": exam_ids}})}
    items = []
    for r in results:
        ex = exams.get(r["examinationId"], {})
        item = serialize_doc(r)
        item["examinationTitle"] = ex.get("title", "")
        item["examinationCode"] = ex.get("code", "")
        items.append(item)
    return api_response(items, "Published results retrieved")


@router.get("/results/{result_id}")
def get_result_detail(result_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    rid = to_object_id(result_id)
    res = db.results.find_one({"_id": rid}) if rid else None
    if not res:
        return api_error("Result not found.", 404)

    if user["role"] == "student":
        if str(res["studentId"]) != str(user["_id"]):
            return api_error("Access denied.", 403)
        if res.get("status") not in ("Published", "Revised", "Finalized", "Pending Evaluation"):
            return api_error("Result is not available yet.", 403)

    exam = db.examinations.find_one({"_id": res["examinationId"]})
    student = db.users.find_one({"_id": res["studentId"]}, {"passwordHash": 0})
    is_published = res.get("status") in ("Published", "Revised")
    allow_review = is_published and (bool(exam.get("configuration", {}).get("allowAnswerReviewAfterPublish", True)) if exam else False)

    data = serialize_doc(res)
    data["examinationTitle"] = exam.get("title", "") if exam else ""
    data["examinationCode"] = exam.get("code", "") if exam else ""
    data["studentName"] = student.get("fullName", "") if student else ""

    if user["role"] in ("admin", "faculty") or allow_review:
        evals = {str(e["questionId"]): e for e in db.evaluations.find({"attemptId": res["attemptId"]})}
        answers = {str(a["questionId"]): a for a in db.student_answers.find({"attemptId": res["attemptId"]})}
        review_items = []
        for snap in (exam.get("questionSnapshots") or []):
            qid_str = str(snap["questionId"])
            ev = evals.get(qid_str, {})
            ans = answers.get(qid_str, {})
            review_items.append({
                "questionId": qid_str,
                "questionText": snap.get("questionText"),
                "questionType": snap.get("questionType"),
                "topic": snap.get("topic"),
                "maximumMarks": snap.get("marks"),
                "studentAnswer": ans.get("answer"),
                "correctAnswer": snap.get("correctAnswer"),
                "explanation": snap.get("explanation"),
                "awardedMarks": ev.get("facultyApprovedMarks"),
                "comments": ev.get("evaluationComments"),
            })
        data["questionReview"] = review_items

    return api_response(data, "Result details retrieved")


def _can_faculty_access_exam_results(db, user, exam):
    if not exam:
        return False
    if is_faculty_owner(user, exam.get("createdBy")):
        return True
    fac_uid = to_object_id(user.get("_id"))
    if fac_uid and exam.get("subjectId"):
        return bool(db.subjects.find_one({"_id": exam["subjectId"], "facultyIds": fac_uid}))
    return False


@router.get("/faculty/examinations/{exam_id}/results")
def get_exam_results(exam_id: str, user: dict = Depends(require_roles("admin", "faculty"))):
    db = get_db()
    eid = to_object_id(exam_id)
    exam = db.examinations.find_one({"_id": eid}) if eid else None
    if not exam:
        return api_error("Examination not found.", 404)
    if not _can_faculty_access_exam_results(db, user, exam):
        return api_error("You do not have permission to view results for this examination.", 403)

    results = list(db.results.find({"examinationId": eid}).sort("obtainedMarks", -1))
    stu_ids = [r["studentId"] for r in results]
    students = {u["_id"]: u for u in db.users.find({"_id": {"$in": stu_ids}}, {"passwordHash": 0})}
    items = []
    for r in results:
        item = serialize_doc(r)
        stu = students.get(r["studentId"], {})
        item["studentName"] = stu.get("fullName", "")
        item["studentEmail"] = stu.get("email", "")
        items.append(item)
    return api_response(items, "Examination results retrieved")


@router.post("/examinations/{exam_id}/results/publish")
def publish_exam_results(exam_id: str, user: dict = Depends(require_roles("admin", "faculty"))):
    db = get_db()
    eid = to_object_id(exam_id)
    exam = db.examinations.find_one({"_id": eid}) if eid else None
    if not exam:
        return api_error("Examination not found.", 404)
    if not _can_faculty_access_exam_results(db, user, exam):
        return api_error("You do not have permission to publish results for this examination.", 403)

    now = utc_now()
    finalized = list(db.results.find({"examinationId": eid, "status": {"$in": ["Finalized", "Published", "Revised"]}}))
    if not finalized:
        return api_error("No finalized results available to publish. Please finalize evaluations first.", 400)

    db.results.update_many(
        {"examinationId": eid, "status": "Finalized"},
        {"$set": {"status": "Published", "publishedAt": now, "updatedAt": now}},
    )
    db.examinations.update_one({"_id": eid}, {"$set": {"status": "Results Published", "updatedAt": now}})

    student_ids = [r["studentId"] for r in finalized]
    notify_users(
        student_ids,
        "result_published",
        f"Results Published: {exam['title']}",
        f"Your results for {exam['title']} ({exam['code']}) have been published.",
    )
    log_audit(user["_id"], "results.publish", "examination", eid, metadata={"count": len(finalized)})
    return api_response({"publishedCount": len(finalized)}, "Results published successfully")


@router.post("/results/{result_id}/revise")
def revise_result(result_id: str, data: dict = Body(default={}), user: dict = Depends(require_roles("admin", "faculty"))):
    db = get_db()
    rid = to_object_id(result_id)
    res = db.results.find_one({"_id": rid}) if rid else None
    if not res:
        return api_error("Result not found.", 404)

    new_marks = float(data.get("obtainedMarks", res["obtainedMarks"]))
    total_marks = float(res["totalMarks"])
    if new_marks < 0 or new_marks > total_marks:
        return api_error(f"Obtained marks must be between 0 and {total_marks}.", 400)

    pct = round((new_marks / total_marks) * 100.0, 2) if total_marks > 0 else 0.0
    exam = db.examinations.find_one({"_id": res["examinationId"]})
    passing = float(exam.get("passingMarks", 0)) if exam else 0.0
    pass_status = "Pass" if new_marks >= passing else "Fail"

    db.results.update_one(
        {"_id": rid},
        {
            "$set": {
                "obtainedMarks": round(new_marks, 2),
                "percentage": pct,
                "grade": calculate_grade(pct),
                "passStatus": pass_status,
                "status": "Revised",
                "revisionReason": data.get("reason", "Faculty revision"),
                "version": res.get("version", 1) + 1,
                "updatedAt": utc_now(),
            }
        },
    )
    log_audit(user["_id"], "result.revise", "result", rid, metadata={"newMarks": new_marks, "reason": data.get("reason")})
    return api_response(serialize_doc(db.results.find_one({"_id": rid})), "Result revised")
