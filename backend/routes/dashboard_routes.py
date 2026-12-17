from flask import Blueprint, current_app
from database import get_db
from middleware.auth import role_required, get_current_user
from utils.helpers import api_response, to_object_id, serialize_doc

dashboard_bp = Blueprint("dashboards", __name__, url_prefix="/api/v1/dashboard")


@dashboard_bp.route("/admin", methods=["GET"])
@role_required("admin")
def admin_dashboard():
    db = get_db()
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
        "aiModelStatus": current_app.config.get("DIFFICULTY_MODEL_STATUS", {"available": False, "mode": "rule_based_fallback"}),
    }
    recent_logs = serialize_doc(list(db.audit_logs.find({}).sort("createdAt", -1).limit(8)))
    return api_response({"stats": stats, "recentActivities": recent_logs}, "Admin dashboard data")


@dashboard_bp.route("/faculty", methods=["GET"])
@role_required("faculty", "admin")
def faculty_dashboard():
    db = get_db()
    user = get_current_user()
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


@dashboard_bp.route("/student", methods=["GET"])
@role_required("student")
def student_dashboard():
    db = get_db()
    user = get_current_user()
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
