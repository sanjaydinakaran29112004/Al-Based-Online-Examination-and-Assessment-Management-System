import io
import json
from app.ai.answer_evaluator import evaluate_descriptive_answer
from app.services.evaluation_service import recompute_attempt_result


def test_mandatory_8_java_encapsulation_cases():
    ref = "Encapsulation combines data and methods within a class and restricts direct access to internal data through controlled access methods."
    concepts = ["encapsulation", "data", "methods", "class", "access"]
    rubric = ["combines data and methods", "class", "restricts direct access", "controlled access"]
    max_marks = 10.0

    # 1. Correct Answer
    c1 = evaluate_descriptive_answer(
        "Encapsulation is the process of wrapping data and methods into a single class and protecting data using access modifiers.",
        ref, required_concepts=concepts, rubric=rubric, max_marks=max_marks,
    )
    # 2. Correct Paraphrased Answer
    c2 = evaluate_descriptive_answer(
        "It protects an object's internal state by controlling how other classes access and modify its data.",
        ref, required_concepts=concepts, rubric=rubric, max_marks=max_marks,
    )
    # 3. Partially Correct Answer
    c3 = evaluate_descriptive_answer(
        "Encapsulation means combining variables and methods inside a class.",
        ref, required_concepts=concepts, rubric=rubric, max_marks=max_marks,
    )
    # 4. Incorrect Answer
    c4 = evaluate_descriptive_answer(
        "Encapsulation means one class inherits properties from another class.",
        ref, required_concepts=concepts, rubric=rubric, max_marks=max_marks,
    )
    # 5. Unrelated Answer
    c5 = evaluate_descriptive_answer(
        "MongoDB is a NoSQL database used to store documents.",
        ref, required_concepts=concepts, rubric=rubric, max_marks=max_marks,
    )
    # 6. Empty Answer
    c6 = evaluate_descriptive_answer(
        "",
        ref, required_concepts=concepts, rubric=rubric, max_marks=max_marks,
    )
    # 7. Keyword Repetition
    c7 = evaluate_descriptive_answer(
        "Encapsulation class private data methods encapsulation class private data methods.",
        ref, required_concepts=concepts, rubric=rubric, max_marks=max_marks,
    )
    # 8. Contradictory Answer
    c8 = evaluate_descriptive_answer(
        "Encapsulation protects data by allowing unrestricted direct access to every private variable.",
        ref, required_concepts=concepts, rubric=rubric, max_marks=max_marks,
    )

    assert 0 <= c1["suggestedMarks"] <= max_marks
    assert c1["suggestedMarks"] > c4["suggestedMarks"]
    assert c1["suggestedMarks"] > c5["suggestedMarks"]
    assert c2["suggestedMarks"] > c5["suggestedMarks"]
    assert c3["suggestedMarks"] > c5["suggestedMarks"]
    assert c5["suggestedMarks"] <= 2.0
    assert c6["suggestedMarks"] == 0.0
    assert "keyword_stuffing_risk" in c7["flags"]
    assert c7["suggestedMarks"] <= 4.5
    assert c8["reviewRequired"] is True


def test_sample_result_84_of_100(client, db, admin_auth, faculty_auth, student_auth):
    _, adm_h = admin_auth
    _, fac_h = faculty_auth
    stu_id, stu_h = student_auth

    d = client.post("/api/v1/departments", json={"name": "CS", "code": "CS84"}, headers=adm_h).json()["data"]
    s = client.post("/api/v1/subjects", json={"name": "Java", "code": "CS840", "departmentId": d["id"]}, headers=adm_h).json()["data"]

    q_mcq = client.post("/api/v1/questions", json={
        "subjectId": s["id"], "topic": "OOP", "questionType": "single_mcq",
        "questionText": "MCQ", "options": ["A", "B"], "correctAnswer": "A", "marks": 40, "reviewStatus": "Approved",
    }, headers=fac_h).json()["data"]
    q_short = client.post("/api/v1/questions", json={
        "subjectId": s["id"], "topic": "OOP", "questionType": "short_answer",
        "questionText": "Short", "referenceAnswer": "Ref", "marks": 30, "reviewStatus": "Approved",
    }, headers=fac_h).json()["data"]
    q_desc = client.post("/api/v1/questions", json={
        "subjectId": s["id"], "topic": "OOP", "questionType": "descriptive",
        "questionText": "Desc", "referenceAnswer": "Ref", "marks": 30, "reviewStatus": "Approved",
    }, headers=fac_h).json()["data"]

    exam = client.post("/api/v1/examinations", json={
        "title": "Java Final", "code": "JAVA-84", "subjectId": s["id"],
        "duration": 60, "passingMarks": 40, "questionIds": [q_mcq["id"], q_short["id"], q_desc["id"]],
    }, headers=fac_h).json()["data"]
    client.post(f"/api/v1/examinations/{exam['id']}/publish", headers=fac_h)
    client.post(f"/api/v1/examinations/{exam['id']}/assign", json={"studentIds": [stu_id]}, headers=fac_h)

    att_id = client.post(f"/api/v1/examinations/{exam['id']}/start", headers=stu_h).json()["data"]["attempt"]["id"]
    client.put(f"/api/v1/attempts/{att_id}/answers/{q_mcq['id']}", json={"answer": "A", "revision": 1}, headers=stu_h)
    client.put(f"/api/v1/attempts/{att_id}/answers/{q_short['id']}", json={"answer": "Short ans", "revision": 1}, headers=stu_h)
    client.put(f"/api/v1/attempts/{att_id}/answers/{q_desc['id']}", json={"answer": "Desc ans", "revision": 1}, headers=stu_h)
    client.post(f"/api/v1/attempts/{att_id}/submit", json={}, headers=stu_h)

    ws = client.get(f"/api/v1/evaluations/attempts/{att_id}", headers=fac_h).json()["data"]
    ev_mcq = next(q["evaluation"] for q in ws["questions"] if q["questionId"] == q_mcq["id"])
    ev_short = next(q["evaluation"] for q in ws["questions"] if q["questionId"] == q_short["id"])
    ev_desc = next(q["evaluation"] for q in ws["questions"] if q["questionId"] == q_desc["id"])

    client.patch(f"/api/v1/evaluations/{ev_mcq['id']}", json={"facultyApprovedMarks": 34}, headers=fac_h)
    client.patch(f"/api/v1/evaluations/{ev_short['id']}", json={"facultyApprovedMarks": 24}, headers=fac_h)
    client.patch(f"/api/v1/evaluations/{ev_desc['id']}", json={"facultyApprovedMarks": 26}, headers=fac_h)
    final_res = client.post(f"/api/v1/evaluations/attempts/{att_id}/finalize", headers=fac_h).json()["data"]

    assert final_res["obtainedMarks"] == 84.0
    assert final_res["totalMarks"] == 100.0
    assert final_res["percentage"] == 84.0
    assert final_res["passStatus"] == "Pass"


def test_empty_analytics_and_json_question_import(client, admin_auth, faculty_auth, student_auth):
    _, adm_h = admin_auth
    _, fac_h = faculty_auth
    _, stu_h = student_auth

    assert client.get("/api/v1/analytics/student", headers=stu_h).status_code == 200
    assert client.get("/api/v1/analytics/faculty", headers=fac_h).status_code == 200
    assert client.get("/api/v1/analytics/admin", headers=adm_h).status_code == 200
    assert client.get("/api/v1/recommendations", headers=stu_h).status_code == 200

    d = client.post("/api/v1/departments", json={"name": "ME", "code": "ME01", "degreeType": "B.E.", "durationYears": 4}, headers=adm_h).json()["data"]
    s = client.post("/api/v1/subjects", json={"name": "Thermo", "code": "ME101", "departmentId": d["id"]}, headers=adm_h).json()["data"]

    json_payload = json.dumps([
        {"questionType": "true_false", "questionText": "Energy is conserved.", "options": ["True", "False"], "correctAnswer": "True", "marks": 1}
    ]).encode("utf-8")
    imp = client.post(
        "/api/v1/questions/import",
        data={"subjectId": s["id"]},
        files={"file": ("questions.json", io.BytesIO(json_payload), "application/json")},
        headers=fac_h,
    )
    assert imp.status_code == 200
    assert imp.json()["data"]["created"] == 1


def test_department_management_and_course_migration(client, db, admin_auth):
    _, adm_h = admin_auth

    # Obsolete /courses endpoint is removed
    assert client.get("/api/v1/courses", headers=adm_h).status_code == 404

    # Create department with auto-calculated totalSemesters
    create_res = client.post("/api/v1/departments", json={
        "name": "Computer Science",
        "code": "CS",
        "degreeType": "B.Tech.",
        "durationYears": 4,
        "description": "Core CS department",
    }, headers=adm_h)
    assert create_res.status_code == 201
    dept = create_res.json()["data"]
    assert dept["degreeType"] == "B.Tech."
    assert dept["durationYears"] == 4
    assert dept["totalSemesters"] == 8

    # Duplicate department code blocked
    dup_res = client.post("/api/v1/departments", json={"name": "CS Dup", "code": "CS"}, headers=adm_h)
    assert dup_res.status_code == 409

    # Edit department with custom totalSemesters override
    upd_res = client.patch(f"/api/v1/departments/{dept['id']}", json={
        "degreeType": "M.Tech.",
        "durationYears": 2,
        "totalSemesters": 5,
    }, headers=adm_h)
    assert upd_res.status_code == 200
    assert upd_res.json()["data"]["totalSemesters"] == 5

    # Legacy courses migration preserves multiple programmes and updates references
    from bson import ObjectId
    from app.services.academic_service import migrate_courses_to_departments
    dept_oid = ObjectId(dept["id"])
    c1_id = db.courses.insert_one({"name": "B.Tech CSE", "code": "BTCSE", "departmentId": dept_oid, "duration": "4 Years"}).inserted_id
    c2_id = db.courses.insert_one({"name": "M.Tech AI", "code": "MTAI", "departmentId": dept_oid, "duration": "2 Years"}).inserted_id
    subj_id = db.subjects.insert_one({"name": "Algorithms", "code": "CS201", "courseId": c1_id}).inserted_id
    batch_id = db.batches.insert_one({"name": "CS-A", "departmentId": dept_oid, "courseId": c1_id}).inserted_id

    mig = migrate_courses_to_departments(db)
    assert mig["migratedCourses"] == 2
    assert mig["dropped"] is True
    assert "courses" not in db.list_collection_names()

    updated_dept = db.departments.find_one({"_id": dept_oid})
    assert len(updated_dept["programmes"]) == 2
    updated_subj = db.subjects.find_one({"_id": subj_id})
    assert updated_subj["departmentId"] == dept_oid
    assert "courseId" not in updated_subj
    updated_batch = db.batches.find_one({"_id": batch_id})
    assert "courseId" not in updated_batch

    # Cannot archive department referenced by subjects/batches
    arch_blocked = client.delete(f"/api/v1/departments/{dept['id']}", headers=adm_h)
    assert arch_blocked.status_code == 409

    # Standalone department can be archived
    d2 = client.post("/api/v1/departments", json={"name": "Civil", "code": "CE", "durationYears": 4}, headers=adm_h).json()["data"]
    arch_ok = client.delete(f"/api/v1/departments/{d2['id']}", headers=adm_h)
    assert arch_ok.status_code == 200


def test_student_subject_faculty_and_exam_flow(client, admin_auth):
    _, adm_h = admin_auth

    dept = client.post("/api/v1/departments", json={"name": "CSE", "code": "CSEFLOW", "durationYears": 4}, headers=adm_h).json()["data"]
    ay = client.post("/api/v1/academic-years", json={"name": "2026-2027", "startDate": "2026", "endDate": "2027", "departmentId": dept["id"]}, headers=adm_h).json()["data"]

    fac_a = client.post("/api/v1/admin/users", json={"fullName": "Fac A", "email": "faca@flow.edu", "password": "Password1", "role": "faculty", "employeeId": "FACA1"}, headers=adm_h).json()["data"]
    fac_b = client.post("/api/v1/admin/users", json={"fullName": "Fac B", "email": "facb@flow.edu", "password": "Password1", "role": "faculty", "employeeId": "FACB1"}, headers=adm_h).json()["data"]

    s1 = client.post("/api/v1/subjects", json={"name": "Subject 1", "code": "SUB1", "departmentId": dept["id"], "facultyIds": [fac_a["id"]]}, headers=adm_h).json()["data"]
    s2 = client.post("/api/v1/subjects", json={"name": "Subject 2", "code": "SUB2", "departmentId": dept["id"], "facultyIds": [fac_b["id"]]}, headers=adm_h).json()["data"]

    stu = client.post("/api/v1/admin/users", json={
        "fullName": "Student Flow",
        "email": "stuflow@flow.edu",
        "password": "Password1",
        "role": "student",
        "registrationNumber": "REGFLOW1",
        "departmentId": dept["id"],
        "academicYearId": ay["id"],
        "subjectIds": [s1["id"]],
    }, headers=adm_h).json()["data"]

    fac_a_tok = client.post("/api/v1/auth/login", json={"email": "faca@flow.edu", "password": "Password1"}).json()["data"]["accessToken"]
    fac_b_tok = client.post("/api/v1/auth/login", json={"email": "facb@flow.edu", "password": "Password1"}).json()["data"]["accessToken"]
    stu_tok = client.post("/api/v1/auth/login", json={"email": "stuflow@flow.edu", "password": "Password1"}).json()["data"]["accessToken"]

    fac_a_h = {"Authorization": f"Bearer {fac_a_tok}"}
    fac_b_h = {"Authorization": f"Bearer {fac_b_tok}"}
    stu_h = {"Authorization": f"Bearer {stu_tok}"}

    # Faculty A sees Student Flow; Faculty B does not
    fa_students = client.get("/api/v1/admin/students?assignedOnly=true", headers=fac_a_h).json()["data"]
    fb_students = client.get("/api/v1/admin/students?assignedOnly=true", headers=fac_b_h).json()["data"]
    assert any(st["userId"] == stu["id"] for st in fa_students)
    assert all(st["userId"] != stu["id"] for st in fb_students)

    # Faculty A creates and publishes exam for Subject 1 -> Student Flow sees it automatically
    q = client.post("/api/v1/questions", json={
        "subjectId": s1["id"], "topic": "Unit 1", "questionType": "true_false",
        "questionText": "Flow test?", "options": ["True", "False"], "correctAnswer": "True",
        "marks": 2, "reviewStatus": "Approved",
    }, headers=fac_a_h).json()["data"]
    exam = client.post("/api/v1/examinations", json={
        "title": "Flow Exam", "code": "FLOW-1", "subjectId": s1["id"],
        "duration": 30, "passingMarks": 1, "questionIds": [q["id"]],
    }, headers=fac_a_h).json()["data"]
    assert client.post(f"/api/v1/examinations/{exam['id']}/publish", headers=fac_a_h).status_code == 200

    stu_exams = client.get("/api/v1/student/examinations", headers=stu_h).json()["data"]
    assert any(item["examination"]["id"] == exam["id"] for item in stu_exams)


def test_seed_all_data_populates_all_modules(db):
    from scripts.seed_all_data import seed_all_data

    seed_all_data(db)
    seed_all_data(db)

    assert db.departments.count_documents({}) >= 4
    assert db.academic_years.count_documents({}) >= 3
    assert db.subjects.count_documents({}) >= 8
    assert db.batches.count_documents({}) >= 4
    assert db.faculty.count_documents({}) == 5
    assert db.students.count_documents({}) == 25
    assert db.questions.count_documents({}) >= 20
    assert db.examinations.count_documents({}) >= 5
    assert db.exam_attempts.count_documents({}) >= 6
    assert db.evaluations.count_documents({}) >= 15
    assert db.results.count_documents({}) >= 6
    assert db.practice_sessions.count_documents({}) >= 1
    assert db.feedback.count_documents({}) >= 1
    assert db.examination_events.count_documents({}) >= 1
    assert db.notifications.count_documents({}) >= 3
    assert db.audit_logs.count_documents({}) >= 2
