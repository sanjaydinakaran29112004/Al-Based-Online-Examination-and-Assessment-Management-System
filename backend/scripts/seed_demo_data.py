import os
from datetime import timedelta
from flask import Flask
from werkzeug.security import generate_password_hash
from config import Config
from database import init_db
from utils.helpers import utc_now
from scripts.seed_admin import seed_admin
from scripts.create_indexes import create_indexes


def seed_demo_data(db=None):
    if db is None:
        app = Flask(__name__)
        app.config.from_object(Config)
        db = init_db(app)

    create_indexes(db)
    seed_admin(db)

    if db.departments.find_one({"code": "CSE"}):
        print("[INFO] Demonstration data already seeded. Skipping to preserve existing records.")
        return

    now = utc_now()
    default_faculty_pw = os.getenv("DEMO_FACULTY_PASSWORD", "Faculty@123")
    default_student_pw = os.getenv("DEMO_STUDENT_PASSWORD", "Student@123")

    # 1. Departments (2)
    cse_id = db.departments.insert_one({
        "name": "Computer Science and Engineering",
        "code": "CSE",
        "description": "Department of Computer Science and AI (Demo)",
        "isActive": True, "isDemo": True, "createdAt": now, "updatedAt": now,
    }).inserted_id
    ece_id = db.departments.insert_one({
        "name": "Electronics and Communication Engineering",
        "code": "ECE",
        "description": "Department of Electronics (Demo)",
        "isActive": True, "isDemo": True, "createdAt": now, "updatedAt": now,
    }).inserted_id

    # 2. Academic Year & Semester
    ay_id = db.academic_years.insert_one({
        "name": "2025-2026", "startDate": "2025-07-01", "endDate": "2026-06-30",
        "isActive": True, "isDemo": True, "createdAt": now, "updatedAt": now,
    }).inserted_id
    sem_id = db.semesters.insert_one({
        "name": "Semester 7", "number": 7, "academicYearId": ay_id,
        "startDate": "2026-07-01", "endDate": "2026-12-31",
        "isActive": True, "isDemo": True, "createdAt": now, "updatedAt": now,
    }).inserted_id

    # 3. Courses (2)
    btech_cse = db.courses.insert_one({
        "name": "B.Tech Computer Science", "code": "BTCSE", "departmentId": cse_id,
        "duration": "4 Years", "description": "Undergraduate CSE program",
        "isActive": True, "isDemo": True, "createdAt": now, "updatedAt": now,
    }).inserted_id
    btech_ece = db.courses.insert_one({
        "name": "B.Tech Electronics", "code": "BTECE", "departmentId": ece_id,
        "duration": "4 Years", "description": "Undergraduate ECE program",
        "isActive": True, "isDemo": True, "createdAt": now, "updatedAt": now,
    }).inserted_id

    # 4. Faculty (3)
    faculty_specs = [
        ("Dr. Ananya Sharma", "ananya.faculty@examai.edu", "FAC001", cse_id),
        ("Prof. Rajesh Kumar", "rajesh.faculty@examai.edu", "FAC002", cse_id),
        ("Dr. Meera Nair", "meera.faculty@examai.edu", "FAC003", ece_id),
    ]
    faculty_ids = []
    for name, email, emp_id, dept in faculty_specs:
        uid = db.users.insert_one({
            "fullName": name, "email": email, "passwordHash": generate_password_hash(default_faculty_pw),
            "role": "faculty", "isActive": True, "isDemo": True, "preferences": {"notifications": True},
            "createdAt": now, "updatedAt": now, "lastLoginAt": None,
        }).inserted_id
        db.faculty.insert_one({
            "userId": uid, "employeeId": emp_id, "departmentId": dept,
            "assignedSubjects": [], "assignedBatches": [], "status": "active", "isDemo": True,
        })
        faculty_ids.append(uid)

    # 5. Subjects
    subj_ai = db.subjects.insert_one({
        "name": "Artificial Intelligence & Machine Learning", "code": "CS701",
        "courseId": btech_cse, "semesterId": sem_id,
        "topics": ["Search Algorithms", "Machine Learning", "Natural Language Processing"],
        "credits": 4, "facultyIds": [faculty_ids[0]], "isActive": True, "isDemo": True, "createdAt": now, "updatedAt": now,
    }).inserted_id
    subj_db = db.subjects.insert_one({
        "name": "Database Management Systems", "code": "CS702",
        "courseId": btech_cse, "semesterId": sem_id,
        "topics": ["Normalization", "Indexing", "Transactions"],
        "credits": 4, "facultyIds": [faculty_ids[1]], "isActive": True, "isDemo": True, "createdAt": now, "updatedAt": now,
    }).inserted_id
    db.faculty.update_one({"userId": faculty_ids[0]}, {"$set": {"assignedSubjects": [subj_ai]}})
    db.faculty.update_one({"userId": faculty_ids[1]}, {"$set": {"assignedSubjects": [subj_db]}})

    # 6. Batch
    batch_id = db.batches.insert_one({
        "name": "CSE-2026-A", "departmentId": cse_id, "courseId": btech_cse,
        "semesterId": sem_id, "academicYearId": ay_id, "section": "A",
        "facultyIds": [faculty_ids[0], faculty_ids[1]], "isActive": True, "isDemo": True, "createdAt": now, "updatedAt": now,
    }).inserted_id

    # 7. Students (20)
    student_ids = []
    for i in range(1, 21):
        email = f"student{i}@examai.edu"
        uid = db.users.insert_one({
            "fullName": f"Demo Student {i}", "email": email,
            "passwordHash": generate_password_hash(default_student_pw),
            "role": "student", "isActive": True, "isDemo": True, "preferences": {"notifications": True},
            "createdAt": now, "updatedAt": now, "lastLoginAt": None,
        }).inserted_id
        db.students.insert_one({
            "userId": uid, "registrationNumber": f"CSE2026{i:03d}",
            "departmentId": cse_id, "courseId": btech_cse, "semesterId": sem_id,
            "batchId": batch_id, "section": "A", "enrollmentDate": now, "status": "active", "isDemo": True,
        })
        db.enrollments.insert_one({"studentId": uid, "subjectId": subj_ai, "batchId": batch_id, "academicYearId": ay_id, "status": "active", "createdAt": now})
        db.enrollments.insert_one({"studentId": uid, "subjectId": subj_db, "batchId": batch_id, "academicYearId": ay_id, "status": "active", "createdAt": now})
        student_ids.append(uid)

    # 8. Approved Question Bank
    sample_questions = [
        {
            "subjectId": subj_ai, "topic": "Machine Learning", "questionType": "single_mcq",
            "questionText": "Which algorithm builds an ensemble of decision trees using bootstrap aggregating?",
            "options": ["Random Forest", "K-Means Clustering", "Linear Regression", "A* Search"],
            "correctAnswer": "Random Forest", "difficulty": "Easy", "marks": 2.0, "estimatedTime": 45,
            "explanation": "Random Forest combines multiple decision trees trained on bootstrap samples.",
        },
        {
            "subjectId": subj_ai, "topic": "Natural Language Processing", "questionType": "fill_blank",
            "questionText": "TF-IDF stands for Term Frequency - _____ Document Frequency.",
            "options": [], "correctAnswer": "Inverse", "acceptedAnswers": ["inverse"],
            "difficulty": "Easy", "marks": 2.0, "estimatedTime": 45,
            "explanation": "TF-IDF weights terms by term frequency and inverse document frequency.",
        },
        {
            "subjectId": subj_ai, "topic": "Search Algorithms", "questionType": "true_false",
            "questionText": "Breadth-First Search (BFS) guarantees the shortest path in an unweighted graph.",
            "options": ["True", "False"], "correctAnswer": "True",
            "difficulty": "Easy", "marks": 1.0, "estimatedTime": 30,
            "explanation": "BFS explores nodes level by level, finding the shallowest goal first.",
        },
        {
            "subjectId": subj_ai, "topic": "Natural Language Processing", "questionType": "descriptive",
            "questionText": "Explain how cosine similarity is used with TF-IDF vectors to compare two text documents.",
            "options": [], "correctAnswer": None,
            "referenceAnswer": "TF-IDF converts documents into weighted term vectors, and cosine similarity measures the cosine of the angle between those vectors to quantify lexical overlap regardless of document length.",
            "rubric": ["TF-IDF vector representation", "angle between vectors", "lexical overlap", "length normalization"],
            "difficulty": "Medium", "marks": 5.0, "estimatedTime": 240,
            "explanation": "Cosine similarity computes the normalized dot product of TF-IDF vectors.",
        },
        {
            "subjectId": subj_db, "topic": "Normalization", "questionType": "single_mcq",
            "questionText": "Which normal form eliminates transitive dependencies of non-prime attributes on a candidate key?",
            "options": ["1NF", "2NF", "3NF", "BCNF"],
            "correctAnswer": "3NF", "difficulty": "Medium", "marks": 2.0, "estimatedTime": 60,
            "explanation": "Third Normal Form (3NF) removes transitive functional dependencies.",
        },
    ]

    q_snapshots = []
    for sq in sample_questions:
        doc = {
            **sq,
            "acceptedAnswers": sq.get("acceptedAnswers", []),
            "referenceAnswer": sq.get("referenceAnswer", ""),
            "rubric": sq.get("rubric", []),
            "numericTolerance": 0.0,
            "creationSource": "manual",
            "reviewStatus": "Approved",
            "version": 1,
            "createdBy": faculty_ids[0],
            "isDemo": True,
            "createdAt": now,
            "updatedAt": now,
        }
        qid = db.questions.insert_one(doc).inserted_id
        if sq["subjectId"] == subj_ai:
            q_snapshots.append({
                "questionId": qid,
                "topic": doc["topic"],
                "questionType": doc["questionType"],
                "questionText": doc["questionText"],
                "options": doc["options"],
                "correctAnswer": doc["correctAnswer"],
                "acceptedAnswers": doc["acceptedAnswers"],
                "referenceAnswer": doc["referenceAnswer"],
                "rubric": doc["rubric"],
                "explanation": doc["explanation"],
                "difficulty": doc["difficulty"],
                "marks": doc["marks"],
                "numericTolerance": 0.0,
                "section": "Section A",
            })

    # 9. Published Demo Examination
    exam_id = db.examinations.insert_one({
        "title": "AI & ML Mid-Term Assessment (Demo)",
        "code": "CS701-DEMO-01",
        "description": "Demonstration assessment covering Search, ML, and NLP.",
        "subjectId": subj_ai,
        "courseId": btech_cse,
        "departmentId": cse_id,
        "semesterId": sem_id,
        "createdBy": faculty_ids[0],
        "examinationType": "Mid-Term Examination",
        "duration": 30,
        "totalMarks": sum(s["marks"] for s in q_snapshots),
        "passingMarks": 4.0,
        "instructions": "Answer all questions carefully. Descriptive answers are evaluated with AI assistance and reviewed by faculty.",
        "startTime": now - timedelta(hours=1),
        "endTime": now + timedelta(days=7),
        "questionSnapshots": q_snapshots,
        "configuration": {
            "shuffleQuestions": False, "shuffleOptions": False,
            "negativeMarking": False, "negativeMarkFraction": 0.25,
            "partialCreditMcq": True, "maximumAttempts": 2,
            "allowAnswerReviewAfterPublish": True, "resultReleasePolicy": "manual_publish",
        },
        "status": "Published",
        "isDemo": True,
        "version": 1,
        "createdAt": now,
        "updatedAt": now,
    }).inserted_id

    for sid in student_ids:
        db.exam_assignments.insert_one({
            "examinationId": exam_id, "studentId": sid, "attemptLimit": 2,
            "extraTimeMinutes": 0, "eligibilityStatus": "eligible", "assignedAt": now,
        })

    print("[SUCCESS] Demonstration data seeded successfully (1 Admin, 3 Faculty, 20 Students, 2 Departments, 2 Courses, 2 Subjects, 5 Questions, 1 Published Demo Exam).")


if __name__ == "__main__":
    seed_demo_data()
