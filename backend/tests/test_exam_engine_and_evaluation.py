from datetime import timedelta
from bson import ObjectId
from utils.helpers import utc_now


def _setup_subject(client, admin_headers):
    d = client.post("/api/v1/departments", json={"name": "CSE", "code": "CSE"}, headers=admin_headers).get_json()["data"]
    c = client.post("/api/v1/courses", json={"name": "BTech", "code": "BT", "departmentId": d["id"]}, headers=admin_headers).get_json()["data"]
    s = client.post("/api/v1/subjects", json={"name": "AI", "code": "CS701", "courseId": c["id"], "topics": ["NLP", "ML"]}, headers=admin_headers).get_json()["data"]
    return s


def test_full_exam_evaluation_result_workflow(client, db, admin_auth, faculty_auth, student_auth, other_student_auth):
    _, adm_h = admin_auth
    _, fac_h = faculty_auth
    stu_id, stu_h = student_auth
    _, other_stu_h = other_student_auth

    subj = _setup_subject(client, adm_h)

    # 1. Create & approve objective + descriptive questions
    q1 = client.post("/api/v1/questions", json={
        "subjectId": subj["id"], "topic": "ML", "questionType": "single_mcq",
        "questionText": "Which is an ensemble method?", "options": ["Random Forest", "KNN"],
        "correctAnswer": "Random Forest", "marks": 2, "reviewStatus": "Approved",
    }, headers=fac_h).get_json()["data"]

    q2 = client.post("/api/v1/questions", json={
        "subjectId": subj["id"], "topic": "NLP", "questionType": "descriptive",
        "questionText": "Explain TF-IDF.", "referenceAnswer": "TF-IDF weights terms by frequency and inverse document frequency.",
        "rubric": ["frequency", "inverse document frequency"], "marks": 4, "reviewStatus": "Approved",
    }, headers=fac_h).get_json()["data"]

    # 2. Create, publish, and assign exam
    exam = client.post("/api/v1/examinations", json={
        "title": "AI Mid-Term", "code": "AI-MT-1", "subjectId": subj["id"],
        "duration": 30, "passingMarks": 3, "questionIds": [q1["id"], q2["id"]],
    }, headers=fac_h).get_json()["data"]
    assert client.post(f"/api/v1/examinations/{exam['id']}/publish", headers=fac_h).status_code == 200
    assert client.post(f"/api/v1/examinations/{exam['id']}/assign", json={"studentIds": [stu_id]}, headers=fac_h).status_code == 200

    # 3. Other student cannot start unassigned exam
    assert client.post(f"/api/v1/examinations/{exam['id']}/start", headers=other_stu_h).status_code == 403

    # 4. Assigned student starts exam; verify answer keys are NOT exposed
    start_res = client.post(f"/api/v1/examinations/{exam['id']}/start", headers=stu_h)
    assert start_res.status_code == 200
    start_data = start_res.get_json()["data"]
    attempt_id = start_data["attempt"]["id"]
    for q in start_data["questions"]:
        assert "correctAnswer" not in q
        assert "referenceAnswer" not in q

    # 5. Auto-save answers & verify browser refresh recovery
    assert client.put(f"/api/v1/attempts/{attempt_id}/answers/{q1['id']}", json={"answer": "Random Forest", "revision": 1}, headers=stu_h).status_code == 200
    assert client.put(f"/api/v1/attempts/{attempt_id}/answers/{q2['id']}", json={"answer": "TF-IDF measures term frequency and inverse document frequency.", "revision": 1}, headers=stu_h).status_code == 200

    resumed = client.get(f"/api/v1/attempts/{attempt_id}", headers=stu_h).get_json()["data"]
    assert resumed["answers"][q1["id"]]["answer"] == "Random Forest"

    # 6. Idempotent submission & late answer rejection
    sub1 = client.post(f"/api/v1/attempts/{attempt_id}/submit", json={}, headers=stu_h)
    assert sub1.status_code == 200
    assert sub1.get_json()["data"]["alreadySubmitted"] is False

    sub2 = client.post(f"/api/v1/attempts/{attempt_id}/submit", json={}, headers=stu_h)
    assert sub2.status_code == 200
    assert sub2.get_json()["data"]["alreadySubmitted"] is True

    late = client.put(f"/api/v1/attempts/{attempt_id}/answers/{q1['id']}", json={"answer": "KNN", "revision": 2}, headers=stu_h)
    assert late.status_code == 409

    # 7. Faculty reviews & finalizes evaluation, then publishes results
    eval_ws = client.get(f"/api/v1/evaluations/attempts/{attempt_id}", headers=fac_h).get_json()["data"]
    desc_eval = next(q["evaluation"] for q in eval_ws["questions"] if q["questionId"] == q2["id"])
    assert desc_eval["aiSuggestedMarks"] is not None

    assert client.patch(f"/api/v1/evaluations/{desc_eval['id']}", json={"facultyApprovedMarks": 3.5, "evaluationComments": "Good explanation"}, headers=fac_h).status_code == 200
    assert client.post(f"/api/v1/evaluations/attempts/{attempt_id}/finalize", headers=fac_h).status_code == 200
    assert client.post(f"/api/v1/examinations/{exam['id']}/results/publish", headers=fac_h).status_code == 200

    # 8. Student views published result & downloads PDF scorecard
    stu_results = client.get("/api/v1/student/results", headers=stu_h).get_json()["data"]
    assert len(stu_results) == 1
    assert stu_results[0]["obtainedMarks"] == 5.5
    assert stu_results[0]["passStatus"] == "Pass"

    pdf_res = client.get(f"/api/v1/reports/results/{stu_results[0]['id']}/pdf", headers=stu_h)
    assert pdf_res.status_code == 200
    assert pdf_res.content_type == "application/pdf"

    # Other student cannot access this result
    assert client.get(f"/api/v1/results/{stu_results[0]['id']}", headers=other_stu_h).status_code == 403


def test_deadline_expiration_rejects_late_answers(client, db, admin_auth, faculty_auth, student_auth):
    _, adm_h = admin_auth
    _, fac_h = faculty_auth
    stu_id, stu_h = student_auth

    subj = _setup_subject(client, adm_h)
    q = client.post("/api/v1/questions", json={
        "subjectId": subj["id"], "topic": "ML", "questionType": "true_false",
        "questionText": "AI is computer science.", "options": ["True", "False"],
        "correctAnswer": "True", "marks": 1, "reviewStatus": "Approved",
    }, headers=fac_h).get_json()["data"]

    exam = client.post("/api/v1/examinations", json={
        "title": "Timer Exam", "code": "TMR-1", "subjectId": subj["id"],
        "duration": 10, "passingMarks": 1, "questionIds": [q["id"]],
    }, headers=fac_h).get_json()["data"]
    client.post(f"/api/v1/examinations/{exam['id']}/publish", headers=fac_h)
    client.post(f"/api/v1/examinations/{exam['id']}/assign", json={"studentIds": [stu_id]}, headers=fac_h)

    start = client.post(f"/api/v1/examinations/{exam['id']}/start", headers=stu_h).get_json()["data"]
    aid = start["attempt"]["id"]

    # Force server deadline into the past
    db.exam_attempts.update_one({"_id": ObjectId(aid)}, {"$set": {"deadline": utc_now() - timedelta(minutes=1)}})

    late_save = client.put(f"/api/v1/attempts/{aid}/answers/{q['id']}", json={"answer": "True", "revision": 1}, headers=stu_h)
    assert late_save.status_code == 409
