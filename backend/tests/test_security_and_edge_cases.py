from tests.conftest import _create_user_and_login
from services.evaluation_service import evaluate_objective_question
from utils.helpers import sanitize_spreadsheet_cell
from scripts.seed_demo_data import seed_demo_data


def test_objective_evaluation_edge_cases():
    # Multiple MCQ partial credit
    snap_mcq = {"questionType": "multiple_mcq", "correctAnswer": ["A", "B"], "marks": 4.0}
    pts, bd = evaluate_objective_question(snap_mcq, ["A"], {"partialCreditMcq": True, "negativeMarking": False})
    assert pts == 2.0
    assert bd["isCorrect"] is False

    # Fill blank case-insensitive & alternative accepted answer
    snap_fb = {"questionType": "fill_blank", "correctAnswer": "Inverse", "acceptedAnswers": ["inv"], "marks": 2.0}
    pts_fb, bd_fb = evaluate_objective_question(snap_fb, "  INV ", {})
    assert pts_fb == 2.0
    assert bd_fb["isCorrect"] is True

    # Numerical tolerance
    snap_num = {"questionType": "numerical", "correctAnswer": "3.14", "numericTolerance": 0.05, "marks": 3.0}
    pts_num, bd_num = evaluate_objective_question(snap_num, "3.12", {})
    assert pts_num == 3.0
    assert bd_num["isCorrect"] is True

    # Negative marking applies to wrong answer, NOT unanswered
    snap_single = {"questionType": "single_mcq", "correctAnswer": "A", "marks": 4.0}
    pts_wrong, _ = evaluate_objective_question(snap_single, "B", {"negativeMarking": True, "negativeMarkFraction": 0.25})
    assert pts_wrong == -1.0
    pts_blank, _ = evaluate_objective_question(snap_single, None, {"negativeMarking": True, "negativeMarkFraction": 0.25})
    assert pts_blank == 0.0


def test_cross_faculty_ownership_isolation(client, db, admin_auth, faculty_auth):
    _, adm_h = admin_auth
    _, fac_a_h = faculty_auth
    _, fac_b_h = _create_user_and_login(client, db, "Faculty B", "facb@test.edu", "Faculty@123", "faculty")

    d = client.post("/api/v1/departments", json={"name": "IT", "code": "IT"}, headers=adm_h).get_json()["data"]
    c = client.post("/api/v1/courses", json={"name": "BTech IT", "code": "BTIT", "departmentId": d["id"]}, headers=adm_h).get_json()["data"]
    s = client.post("/api/v1/subjects", json={"name": "OS", "code": "IT401", "courseId": c["id"]}, headers=adm_h).get_json()["data"]

    q = client.post("/api/v1/questions", json={
        "subjectId": s["id"], "topic": "Processes", "questionType": "true_false",
        "questionText": "Threads share memory.", "options": ["True", "False"],
        "correctAnswer": "True", "marks": 1, "reviewStatus": "Approved",
    }, headers=fac_a_h).get_json()["data"]

    exam = client.post("/api/v1/examinations", json={
        "title": "OS Quiz", "code": "OS-Q1", "subjectId": s["id"],
        "duration": 15, "passingMarks": 1, "questionIds": [q["id"]],
    }, headers=fac_a_h).get_json()["data"]

    # Faculty B cannot view, publish, or view results of Faculty A's exam
    assert client.get(f"/api/v1/examinations/{exam['id']}", headers=fac_b_h).status_code == 403
    assert client.post(f"/api/v1/examinations/{exam['id']}/publish", headers=fac_b_h).status_code == 403
    assert client.get(f"/api/v1/faculty/examinations/{exam['id']}/results", headers=fac_b_h).status_code == 403


def test_practice_workflow_and_revaluation_and_exports(client, db, admin_auth, faculty_auth, student_auth):
    _, adm_h = admin_auth
    _, fac_h = faculty_auth
    stu_id, stu_h = student_auth

    d = client.post("/api/v1/departments", json={"name": "ECE", "code": "ECE"}, headers=adm_h).get_json()["data"]
    c = client.post("/api/v1/courses", json={"name": "BE", "code": "BEE", "departmentId": d["id"]}, headers=adm_h).get_json()["data"]
    s = client.post("/api/v1/subjects", json={"name": "Signals", "code": "EC101", "courseId": c["id"]}, headers=adm_h).get_json()["data"]

    q = client.post("/api/v1/questions", json={
        "subjectId": s["id"], "topic": "FFT", "questionType": "single_mcq",
        "questionText": "FFT stands for?", "options": ["Fast Fourier Transform", "Fast File Transfer"],
        "correctAnswer": "Fast Fourier Transform", "difficulty": "Medium", "marks": 2, "reviewStatus": "Approved",
    }, headers=fac_h).get_json()["data"]

    # Adaptive Practice workflow
    p_start = client.post("/api/v1/practice/start", json={"subjectId": s["id"]}, headers=stu_h)
    assert p_start.status_code == 201
    sess_id = p_start.get_json()["data"]["sessionId"]
    p_ans = client.post(f"/api/v1/practice/{sess_id}/answer", json={"questionId": q["id"], "answer": "Fast Fourier Transform"}, headers=stu_h)
    assert p_ans.status_code == 200
    assert p_ans.get_json()["data"]["isCorrect"] is True
    assert client.post(f"/api/v1/practice/{sess_id}/complete", headers=stu_h).status_code == 200

    # Exam + Excel export + Revaluation workflow
    exam = client.post("/api/v1/examinations", json={
        "title": "Signals Quiz", "code": "EC-Q1", "subjectId": s["id"],
        "duration": 15, "passingMarks": 1, "questionIds": [q["id"]],
    }, headers=fac_h).get_json()["data"]
    client.post(f"/api/v1/examinations/{exam['id']}/publish", headers=fac_h)
    client.post(f"/api/v1/examinations/{exam['id']}/assign", json={"studentIds": [stu_id]}, headers=fac_h)

    att_id = client.post(f"/api/v1/examinations/{exam['id']}/start", headers=stu_h).get_json()["data"]["attempt"]["id"]
    client.put(f"/api/v1/attempts/{att_id}/answers/{q['id']}", json={"answer": "Fast File Transfer", "revision": 1}, headers=stu_h)
    client.post(f"/api/v1/attempts/{att_id}/submit", json={}, headers=stu_h)
    client.post(f"/api/v1/examinations/{exam['id']}/results/publish", headers=fac_h)

    res_list = client.get("/api/v1/student/results", headers=stu_h).get_json()["data"]
    res_id = res_list[0]["id"]

    # Excel export
    xlsx_res = client.get(f"/api/v1/reports/examinations/{exam['id']}/excel", headers=fac_h)
    assert xlsx_res.status_code == 200
    assert "spreadsheetml" in xlsx_res.content_type

    # Revaluation request -> Faculty resolves with revisedMarks
    fb = client.post("/api/v1/feedback", json={"category": "revaluation", "examinationId": exam["id"], "message": "Please recheck Q1"}, headers=stu_h).get_json()["data"]
    upd = client.patch(f"/api/v1/feedback/{fb['id']}/status", json={
        "status": "Resolved", "facultyResponse": "Marks updated", "resultId": res_id, "revisedMarks": 2.0,
    }, headers=fac_h)
    assert upd.status_code == 200
    revised = client.get(f"/api/v1/results/{res_id}", headers=stu_h).get_json()["data"]
    assert revised["status"] == "Revised"
    assert revised["obtainedMarks"] == 2.0


def test_spreadsheet_formula_injection_and_demo_seed_idempotency(db):
    assert sanitize_spreadsheet_cell("=CMD|' /C calc'!A0") == "'=CMD|' /C calc'!A0"
    assert sanitize_spreadsheet_cell("+SUM(1,2)") == "'+SUM(1,2)"
    assert sanitize_spreadsheet_cell("Normal text") == "Normal text"

    seed_demo_data(db)
    count_users_1 = db.users.count_documents({})
    seed_demo_data(db)
    count_users_2 = db.users.count_documents({})
    assert count_users_1 == count_users_2
    assert count_users_1 == 24  # 1 admin + 3 faculty + 20 students
