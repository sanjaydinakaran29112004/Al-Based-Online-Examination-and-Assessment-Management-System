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
    all_results = list(db.results.find({}))
    avg_pct = round(sum(float(r.get("percentage", 0)) for r in all_results) / len(all_results), 1) if all_results else 0.0
    pass_count = sum(1 for r in all_results if r.get("passStatus") == "Pass")
    pass_rate = round((pass_count / len(all_results)) * 100.0, 1) if all_results else 0.0
    total_q = db.questions.count_documents({"reviewStatus": {"$ne": "Archived"}})
    approved_q = db.questions.count_documents({"reviewStatus": "Approved"})

    stats = {
        "totalStudents": db.users.count_documents({"role": "student"}),
        "totalFaculty": db.users.count_documents({"role": "faculty"}),
        "totalDepartments": db.departments.count_documents({"isActive": True}),
        "totalSubjects": db.subjects.count_documents({"isActive": True}),
        "totalBatches": db.batches.count_documents({"isActive": True}),
        "totalEnrollments": db.student_enrollments.count_documents({}),
        "totalQuestions": total_q,
        "approvedQuestions": approved_q,
        "totalExaminations": db.examinations.count_documents({}),
        "upcomingExaminations": db.examinations.count_documents({"status": "Scheduled"}),
        "activeExaminations": db.examinations.count_documents({"status": {"$in": ["Published", "Ongoing"]}}),
        "completedExaminations": db.examinations.count_documents({"status": {"$in": ["Closed", "Results Published"]}}),
        "totalAttempts": db.exam_attempts.count_documents({}),
        "pendingEvaluations": db.evaluations.count_documents({"evaluationStatus": "pending_review"}),
        "publishedResults": db.results.count_documents({"status": {"$in": ["Published", "Revised"]}}),
        "averagePercentage": avg_pct,
        "passRate": pass_rate,
        "aiModelStatus": model_status,
    }

    departments = list(db.departments.find({"isActive": True}))
    exams_all = list(db.examinations.find({}, {"questionSnapshots": 0}))
    exam_dept_map = {e["_id"]: e.get("departmentId") for e in exams_all}

    dept_distribution = []
    dept_performance = []
    for d in departments:
        did = d["_id"]
        dept_distribution.append({
            "department": d.get("code", d.get("name", "Dept")),
            "students": db.students.count_documents({"departmentId": did}),
            "subjects": db.subjects.count_documents({"departmentId": did, "isActive": True}),
            "examinations": db.examinations.count_documents({"departmentId": did}),
        })
        d_results = [r for r in all_results if exam_dept_map.get(r.get("examinationId")) == did]
        d_avg = round(sum(float(r.get("percentage", 0)) for r in d_results) / len(d_results), 1) if d_results else 0.0
        d_pass = round((sum(1 for r in d_results if r.get("passStatus") == "Pass") / len(d_results)) * 100.0, 1) if d_results else 0.0
        dept_performance.append({
            "department": d.get("code", d.get("name", "Dept")),
            "averagePercentage": d_avg,
            "passRate": d_pass,
            "submissions": len(d_results),
        })

    status_counts = {}
    for e in exams_all:
        st = e.get("status", "Draft")
        status_counts[st] = status_counts.get(st, 0) + 1
    examination_status = [{"status": k, "count": v} for k, v in status_counts.items()]

    active_questions = list(db.questions.find({"reviewStatus": {"$ne": "Archived"}}, {"questionType": 1, "difficulty": 1}))
    q_type_counts = {}
    q_diff_counts = {"Easy": 0, "Medium": 0, "Hard": 0}
    for q in active_questions:
        qt = str(q.get("questionType") or "other").replace("_", " ").title()
        q_type_counts[qt] = q_type_counts.get(qt, 0) + 1
        df = str(q.get("difficulty") or "Medium").title()
        q_diff_counts[df] = q_diff_counts.get(df, 0) + 1
    question_types = [{"type": k, "count": v} for k, v in q_type_counts.items()]
    question_difficulty = [{"difficulty": k, "count": v} for k, v in q_diff_counts.items() if v > 0]

    bands = [
        {"band": "0-39%", "min": 0, "max": 39.99, "count": 0},
        {"band": "40-59%", "min": 40, "max": 59.99, "count": 0},
        {"band": "60-79%", "min": 60, "max": 79.99, "count": 0},
        {"band": "80-100%", "min": 80, "max": 100.0, "count": 0},
    ]
    for r in all_results:
        pct = float(r.get("percentage", 0))
        for b in bands:
            if b["min"] <= pct <= b["max"]:
                b["count"] += 1
                break
    score_distribution = [{"band": b["band"], "count": b["count"]} for b in bands]

    recent_logs = serialize_doc(list(db.audit_logs.find({}).sort("createdAt", -1).limit(8)))
    return api_response({
        "stats": stats,
        "charts": {
            "departmentDistribution": dept_distribution,
            "departmentPerformance": dept_performance,
            "examinationStatus": examination_status,
            "questionTypes": question_types,
            "questionDifficulty": question_difficulty,
            "scoreDistribution": score_distribution,
        },
        "recentActivities": recent_logs,
    }, "Admin dashboard data")


@router.get("/faculty")
def faculty_dashboard(user: dict = Depends(require_roles("faculty", "admin"))):
    db = get_db()
    uid = to_object_id(user["_id"])
    is_faculty = str(user.get("role") or "").lower() == "faculty"
    if is_faculty:
        assigned_subj_ids = [s["_id"] for s in db.subjects.find({"facultyIds": uid}, {"_id": 1})]
        exam_or = [{"createdBy": uid}]
        if assigned_subj_ids:
            exam_or.append({"subjectId": {"$in": assigned_subj_ids}})
        exam_filter = {"$or": exam_or}
        q_filter = {"reviewStatus": {"$ne": "Archived"}, **({"subjectId": {"$in": assigned_subj_ids}} if assigned_subj_ids else {"createdBy": uid})}
    else:
        assigned_subj_ids = [s["_id"] for s in db.subjects.find({"isActive": True}, {"_id": 1})]
        exam_filter = {}
        q_filter = {"reviewStatus": {"$ne": "Archived"}}
    exam_ids = [e["_id"] for e in db.examinations.find(exam_filter, {"_id": 1})]

    fac_results = list(db.results.find({"examinationId": {"$in": exam_ids}}))
    fac_avg = round(sum(float(r.get("percentage", 0)) for r in fac_results) / len(fac_results), 1) if fac_results else 0.0
    fac_pass_rate = round((sum(1 for r in fac_results if r.get("passStatus") == "Pass") / len(fac_results)) * 100.0, 1) if fac_results else 0.0
    assigned_count = len(assigned_subj_ids) if is_faculty else db.subjects.count_documents({"isActive": True})

    eval_filter = {"examinationId": {"$in": exam_ids}} if exam_ids else {"_id": None}
    pending_evals = db.evaluations.count_documents({**eval_filter, "evaluationStatus": "pending_review"})
    completed_evals = db.evaluations.count_documents({**eval_filter, "evaluationStatus": {"$ne": "pending_review"}})

    stats = {
        "assignedSubjects": assigned_count or db.subjects.count_documents({"isActive": True}),
        "totalQuestions": db.questions.count_documents(q_filter),
        "approvedQuestions": db.questions.count_documents({**q_filter, "reviewStatus": "Approved"}),
        "pendingQuestionReviews": db.questions.count_documents({**q_filter, "reviewStatus": {"$in": ["Draft", "Pending Review"]}}),
        "totalExaminations": len(exam_ids),
        "scheduledExaminations": db.examinations.count_documents({**exam_filter, "status": {"$in": ["Scheduled", "Published"]}}),
        "activeExaminations": db.examinations.count_documents({**exam_filter, "status": {"$in": ["Published", "Ongoing"]}}),
        "submittedAttempts": db.exam_attempts.count_documents({"examinationId": {"$in": exam_ids}, "status": "submitted"}),
        "pendingEvaluations": pending_evals,
        "completedEvaluations": completed_evals,
        "publishedResults": db.results.count_documents({"examinationId": {"$in": exam_ids}, "status": {"$in": ["Published", "Revised"]}}),
        "averageScore": fac_avg,
        "passRate": fac_pass_rate,
    }
    recent_exams = serialize_doc(list(db.examinations.find(exam_filter, {"questionSnapshots": 0}).sort("createdAt", -1).limit(5)))
    exam_perf = []
    for ex in recent_exams:
        ex_oid = to_object_id(ex["id"])
        r_list = [r for r in fac_results if r.get("examinationId") == ex_oid]
        avg_e = round(sum(float(r.get("percentage", 0)) for r in r_list) / len(r_list), 1) if r_list else 0.0
        pass_e = round((sum(1 for r in r_list if r.get("passStatus") == "Pass") / len(r_list)) * 100.0, 1) if r_list else 0.0
        exam_perf.append({
            "code": ex.get("code", ex.get("title", "Exam")),
            "title": ex.get("title", "Exam"),
            "averagePercentage": avg_e,
            "passRate": pass_e,
            "submissions": len(r_list),
        })

    fac_questions = list(db.questions.find(q_filter, {"questionType": 1, "difficulty": 1}))
    q_type_counts = {}
    q_diff_counts = {"Easy": 0, "Medium": 0, "Hard": 0}
    for q in fac_questions:
        qt = str(q.get("questionType") or "other").replace("_", " ").title()
        q_type_counts[qt] = q_type_counts.get(qt, 0) + 1
        df = str(q.get("difficulty") or "Medium").title()
        q_diff_counts[df] = q_diff_counts.get(df, 0) + 1
    question_types = [{"type": k, "count": v} for k, v in q_type_counts.items()]
    question_difficulty = [{"difficulty": k, "count": v} for k, v in q_diff_counts.items() if v > 0]
    evaluation_breakdown = [
        {"status": "Pending Review", "count": pending_evals},
        {"status": "Evaluated", "count": completed_evals},
    ]

    return api_response({
        "stats": stats,
        "recentExaminations": recent_exams,
        "charts": {
            "examPerformance": exam_perf,
            "questionTypes": question_types,
            "questionDifficulty": question_difficulty,
            "evaluationBreakdown": evaluation_breakdown,
        },
    }, "Faculty dashboard data")


@router.get("/student")
def student_dashboard(user: dict = Depends(require_roles("student"))):
    db = get_db()
    sid = to_object_id(user["_id"])

    assignments = list(db.exam_assignments.find({"studentId": sid}))
    exam_ids = [a["examinationId"] for a in assignments]
    active_exams = db.examinations.count_documents({"_id": {"$in": exam_ids}, "status": {"$in": ["Published", "Ongoing"]}})
    published_results = list(db.results.find({"studentId": sid, "status": {"$in": ["Published", "Revised", "Finalized", "Pending Evaluation"]}}).sort("createdAt", -1))
    avg_pct = round(sum(r.get("percentage", 0) for r in published_results) / len(published_results), 2) if published_results else 0.0

    highest_pct = round(max((float(r.get("percentage", 0)) for r in published_results), default=0.0), 1)
    stats = {
        "assignedExaminations": len(assignments),
        "activeExaminations": active_exams,
        "completedAttempts": db.exam_attempts.count_documents({"studentId": sid, "status": "submitted"}),
        "publishedResultsCount": len(published_results),
        "averagePercentage": avg_pct,
        "highestPercentage": highest_pct,
        "practiceSessionsCount": db.practice_sessions.count_documents({"studentId": sid}),
        "unreadNotifications": db.notifications.count_documents({"userId": sid, "isRead": False}),
    }
    recent_results = serialize_doc(published_results[:5])
    exam_map = {e["_id"]: e for e in db.examinations.find({"_id": {"$in": [r["examinationId"] for r in published_results]}}, {"code": 1, "title": 1})}
    score_trend = [
        {
            "exam": exam_map.get(r["examinationId"], {}).get("code", "Exam"),
            "percentage": float(r.get("percentage", 0)),
        }
        for r in reversed(published_results[:8])
    ]
    return api_response({"stats": stats, "recentResults": recent_results, "charts": {"scoreTrend": score_trend}}, "Student dashboard data")
