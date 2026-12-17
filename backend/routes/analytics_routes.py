from flask import Blueprint
from database import get_db
from middleware.auth import role_required, get_current_user
from utils.helpers import api_response, to_object_id, serialize_doc, utc_now

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/v1")


def _compute_student_recommendations(db, sid):
    results = list(db.results.find({"studentId": sid, "status": {"$in": ["Published", "Revised"]}}))
    practice = list(db.practice_sessions.find({"studentId": sid, "status": "completed"}))

    if not results and not practice:
        return []

    topic_stats = {}
    for r in results:
        for tb in (r.get("topicBreakdown") or []):
            t = tb.get("topic", "General")
            topic_stats.setdefault(t, {"obtained": 0.0, "total": 0.0})
            topic_stats[t]["obtained"] += float(tb.get("obtainedMarks", 0))
            topic_stats[t]["total"] += float(tb.get("totalMarks", 0))

    recommendations = []
    for topic, vals in topic_stats.items():
        if vals["total"] <= 0:
            continue
        acc = round((vals["obtained"] / vals["total"]) * 100.0, 1)
        if acc < 50.0:
            recommendations.append({
                "topic": topic,
                "accuracy": acc,
                "priority": "high",
                "recommendation": f"Review '{topic}' fundamentals and start Easy-level adaptive practice.",
                "reason": f"Your recent assessment accuracy in '{topic}' is {acc}% (below 50%).",
            })
        elif acc < 75.0:
            recommendations.append({
                "topic": topic,
                "accuracy": acc,
                "priority": "medium",
                "recommendation": f"Attempt Medium-level practice questions in '{topic}' to strengthen consistency.",
                "reason": f"Your accuracy in '{topic}' is {acc}% (room for improvement toward mastery).",
            })
        else:
            recommendations.append({
                "topic": topic,
                "accuracy": acc,
                "priority": "low",
                "recommendation": f"Challenge yourself with Hard-level questions in '{topic}'.",
                "reason": f"Strong performance in '{topic}' with {acc}% accuracy.",
            })

    if not recommendations and results:
        avg = sum(r.get("percentage", 0) for r in results) / len(results)
        recommendations.append({
            "topic": "Overall",
            "accuracy": round(avg, 1),
            "priority": "medium" if avg < 70 else "low",
            "recommendation": "Continue regular adaptive practice across your enrolled subjects.",
            "reason": f"Based on your average score of {avg:.1f}% across {len(results)} published result(s).",
        })

    return recommendations


@analytics_bp.route("/analytics/student", methods=["GET"])
@role_required("student")
def student_analytics():
    db = get_db()
    user = get_current_user()
    sid = to_object_id(user["_id"])

    results = list(db.results.find({"studentId": sid, "status": {"$in": ["Published", "Revised"]}}).sort("publishedAt", 1))
    practice = list(db.practice_sessions.find({"studentId": sid}))

    exam_ids = [r["examinationId"] for r in results]
    exams = {e["_id"]: e for e in db.examinations.find({"_id": {"$in": exam_ids}})}
    subjects = {s["_id"]: s for s in db.subjects.find({})}

    progress_over_time = []
    subject_perf = {}
    topic_perf = {}

    for r in results:
        ex = exams.get(r["examinationId"], {})
        subj = subjects.get(r.get("subjectId"), {})
        subj_name = subj.get("name", "Subject")
        pct = float(r.get("percentage", 0))
        progress_over_time.append({
            "examinationTitle": ex.get("title", "Exam"),
            "percentage": pct,
            "obtainedMarks": r.get("obtainedMarks", 0),
            "totalMarks": r.get("totalMarks", 0),
        })
        subject_perf.setdefault(subj_name, {"subject": subj_name, "scores": []})
        subject_perf[subj_name]["scores"].append(pct)

        for tb in (r.get("topicBreakdown") or []):
            t = tb.get("topic", "General")
            topic_perf.setdefault(t, {"topic": t, "obtained": 0.0, "total": 0.0})
            topic_perf[t]["obtained"] += float(tb.get("obtainedMarks", 0))
            topic_perf[t]["total"] += float(tb.get("totalMarks", 0))

    subject_summary = [
        {"subject": k, "averagePercentage": round(sum(v["scores"]) / len(v["scores"]), 2), "attempts": len(v["scores"])}
        for k, v in subject_perf.items()
    ]
    topic_summary = [
        {
            "topic": v["topic"],
            "accuracy": round((v["obtained"] / v["total"]) * 100.0, 2) if v["total"] > 0 else 0.0,
        }
        for v in topic_perf.values()
    ]

    percentages = [float(r.get("percentage", 0)) for r in results]
    pass_count = sum(1 for r in results if r.get("passStatus") == "Pass")

    return api_response({
        "summary": {
            "totalAttended": db.exam_attempts.count_documents({"studentId": sid, "status": "submitted"}),
            "publishedResults": len(results),
            "averagePercentage": round(sum(percentages) / len(percentages), 2) if percentages else 0.0,
            "highestScore": max(percentages) if percentages else 0.0,
            "passRate": round((pass_count / len(results)) * 100.0, 2) if results else 0.0,
            "practiceSessions": len(practice),
        },
        "progressOverTime": progress_over_time,
        "subjectPerformance": subject_summary,
        "topicPerformance": topic_summary,
    }, "Student analytics retrieved")


@analytics_bp.route("/analytics/faculty", methods=["GET"])
@role_required("faculty", "admin")
def faculty_analytics():
    db = get_db()
    results = list(db.results.find({}))
    questions = list(db.questions.find({"reviewStatus": {"$ne": "Archived"}}))

    diff_counts = {"Easy": 0, "Medium": 0, "Hard": 0}
    for q in questions:
        d = q.get("difficulty", "Medium")
        diff_counts[d] = diff_counts.get(d, 0) + 1

    avg_score = round(sum(r.get("percentage", 0) for r in results) / len(results), 2) if results else 0.0
    pass_rate = round(sum(1 for r in results if r.get("passStatus") == "Pass") / len(results) * 100.0, 2) if results else 0.0

    return api_response({
        "averagePercentage": avg_score,
        "passRate": pass_rate,
        "totalEvaluatedResults": len(results),
        "difficultyDistribution": [{"difficulty": k, "count": v} for k, v in diff_counts.items()],
    }, "Faculty analytics retrieved")


@analytics_bp.route("/analytics/admin", methods=["GET"])
@role_required("admin")
def admin_analytics():
    db = get_db()
    depts = list(db.departments.find({"isActive": True}))
    dept_stats = []
    for d in depts:
        stu_count = db.students.count_documents({"departmentId": d["_id"]})
        dept_stats.append({"department": d["name"], "students": stu_count})

    exams = list(db.examinations.find({}))
    status_counts = {}
    for e in exams:
        st = e.get("status", "Draft")
        status_counts[st] = status_counts.get(st, 0) + 1

    return api_response({
        "departmentParticipation": dept_stats,
        "examinationStatusBreakdown": [{"status": k, "count": v} for k, v in status_counts.items()],
    }, "Admin analytics retrieved")


@analytics_bp.route("/analytics/examinations/<exam_id>", methods=["GET"])
@role_required("admin", "faculty")
def exam_analytics(exam_id):
    db = get_db()
    eid = to_object_id(exam_id)
    results = list(db.results.find({"examinationId": eid}))
    pcts = [float(r.get("percentage", 0)) for r in results]
    pass_count = sum(1 for r in results if r.get("passStatus") == "Pass")
    return api_response({
        "totalResults": len(results),
        "averagePercentage": round(sum(pcts) / len(pcts), 2) if pcts else 0.0,
        "highestPercentage": max(pcts) if pcts else 0.0,
        "lowestPercentage": min(pcts) if pcts else 0.0,
        "passRate": round((pass_count / len(results)) * 100.0, 2) if results else 0.0,
    }, "Examination analytics retrieved")


@analytics_bp.route("/recommendations", methods=["GET"])
@role_required("student")
def get_recommendations():
    db = get_db()
    user = get_current_user()
    sid = to_object_id(user["_id"])
    recs = _compute_student_recommendations(db, sid)
    return api_response(recs, "Personalized recommendations retrieved")
