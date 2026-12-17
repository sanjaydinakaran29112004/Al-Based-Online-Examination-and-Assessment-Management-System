from fastapi import APIRouter, Depends, Request
from app.database import get_db
from app.dependencies.auth import require_roles
from app.utils.helpers import api_response, serialize_doc, to_object_id

router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboards"])


@router.get("/admin", dependencies=[Depends(require_roles("admin"))])
def admin_dashboard(request: Request):
    db = get_db()
    model_status = getattr(
        request.app.state,
        "difficulty_model_status",
        {"available": False, "mode": "rule_based_fallback"},
    )
    stats = {
        "totalStudents": db.users.count_documents({"role": "student"}),
        "totalFaculty": db.users.count_documents({"role": "faculty"}),
        "totalDepartments": db.departments.count_documents({"isActive": True}),
        "totalCourses": db.courses.count_documents({"isActive": True}),
        "totalSubjects": db.subjects.count_documents({"isActive": True}),
        "totalExaminations": db.examinations.count_documents({}),
        "activeExaminations": db.examinations.count_documents({"status": {"$in": ["Published", "Ongoing"]}}),
        "completedExaminations": db.examinations.count_documents({"status": {"$in": ["Closed", "Results Published"]}}),
        "totalAttempts": db.exam_attempts.count_documents({}),
        "pendingEvaluations": db.evaluations.count_documents({"evaluationStatus": "pending_review"}),
        "publishedResults": db.results.count_documents({"status": {"$in": ["Published", "Revised"]}}),
        "aiModelStatus": model_status,
    }
    recent_logs = serialize_doc(list(db.audit_logs.find({}).sort("createdAt", -1).limit(8)))
    return api_response({"stats": stats, "recentActivities": recent_logs}, "Admin dashboard data")


@router.get("/faculty")
def faculty_dashboard(user: dict = Depends(require_roles("faculty", "admin"))):
    db = get_db()
    uid = to_object_id(user["_id"])
    exam_filter = {"createdBy": uid} if user["role"] == "faculty" else {}
    exam_ids = [e["_id"] for e in db.examinations.find(exam_filter, {"_id": 1})]

    stats = {
        "assignedSubjects": db.subjects.count_documents({"facultyIds": uid} if user["role"] == "faculty" else {"isActive": True}),
        "totalQuestions": db.questions.count_documents({"reviewStatus": {"$ne": "Archived"}}),
        "approvedQuestions": db.questions.count_documents({"reviewStatus": "Approved"}),
        "pendingQuestionReviews": db.questions.count_documents({"reviewStatus": {"$in": ["Draft", "Pending Review"]}}),
        "scheduledExaminations": db.examinations.count_documents({**exam_filter, "status": {"$in": ["Scheduled", "Published"]}}),
        "activeExaminations": db.examinations.count_documents({**exam_filter, "status": {"$in": ["Published", "Ongoing"]}}),
        "submittedAttempts": db.exam_attempts.count_documents({"examinationId": {"$in": exam_ids}, "status": "submitted"}),
        "pendingEvaluations": db.evaluations.count_documents({"evaluationStatus": "pending_review"}),
        "publishedResults": db.results.count_documents({"examinationId": {"$in": exam_ids}, "status": {"$in": ["Published", "Revised"]}}),
    }
    recent_exams = serialize_doc(list(db.examinations.find(exam_filter, {"questionSnapshots": 0}).sort("createdAt", -1).limit(5)))
    return api_response({"stats": stats, "recentExaminations": recent_exams}, "Faculty dashboard data")


@router.get("/student")
def student_dashboard(user: dict = Depends(require_roles("student"))):
    db = get_db()
    sid = to_object_id(user["_id"])

    assignments = list(db.exam_assignments.find({"studentId": sid}))
    exam_ids = [a["examinationId"] for a in assignments]
    active_exams = db.examinations.count_documents({"_id": {"$in": exam_ids}, "status": {"$in": ["Published", "Ongoing"]}})
    published_results = list(db.results.find({"studentId": sid, "status": {"$in": ["Published", "Revised"]}}).sort("publishedAt", -1))
    avg_pct = round(sum(r.get("percentage", 0) for r in published_results) / len(published_results), 2) if published_results else 0.0

    stats = {
        "assignedExaminations": len(assignments),
        "activeExaminations": active_exams,
        "completedAttempts": db.exam_attempts.count_documents({"studentId": sid, "status": "submitted"}),
        "publishedResultsCount": len(published_results),
        "averagePercentage": avg_pct,
        "practiceSessionsCount": db.practice_sessions.count_documents({"studentId": sid}),
        "unreadNotifications": db.notifications.count_documents({"userId": sid, "isRead": False}),
    }
    recent_results = serialize_doc(published_results[:5])
    return api_response({"stats": stats, "recentResults": recent_results}, "Student dashboard data")
