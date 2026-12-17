import os
import sys
from datetime import timedelta
from werkzeug.security import generate_password_hash
from app.config import Settings
from app.database import init_db
from app.services.evaluation_service import calculate_grade
from app.utils.helpers import utc_now
from scripts.create_indexes import create_indexes
from scripts.seed_admin import seed_admin


def seed_all_data(db=None, reset=False):
    if db is None:
        db = init_db(Settings)

    if reset:
        for col in (
            "departments", "academic_years", "semesters", "subjects", "batches",
            "faculty", "students", "enrollments", "questions", "examinations",
            "exam_assignments", "exam_attempts", "student_answers", "evaluations",
            "results", "practice_sessions", "feedback", "examination_events",
            "notifications", "audit_logs",
        ):
            db[col].delete_many({})
        db.users.delete_many({"role": {"$ne": "admin"}})

    create_indexes(db)
    seed_admin(db)

    if not reset and db.departments.find_one({"code": "CSE"}) and db.examinations.find_one({"code": "AIML-IA-001"}):
        print("[INFO] Institutional data already seeded. Pass --reset to re-seed cleanly.")
        return

    now = utc_now()
    default_faculty_pw = os.getenv("DEMO_FACULTY_PASSWORD", "Faculty@123")
    default_student_pw = os.getenv("DEMO_STUDENT_PASSWORD", "Student@123")

    # 1. Departments (4)
    def ensure_dept(doc):
        ex = db.departments.find_one({"code": doc["code"]})
        return ex["_id"] if ex else db.departments.insert_one(doc).inserted_id

    cse_id = ensure_dept({
        "name": "Computer Science and Engineering", "code": "CSE", "degreeType": "B.Tech.",
        "durationYears": 4, "totalSemesters": 8,
        "description": "Department of Computer Science and Artificial Intelligence",
        "programmes": [], "isActive": True, "createdAt": now, "updatedAt": now,
    })
    ece_id = ensure_dept({
        "name": "Electronics and Communication Engineering", "code": "ECE", "degreeType": "B.Tech.",
        "durationYears": 4, "totalSemesters": 8,
        "description": "Department of Electronics and Communication",
        "programmes": [], "isActive": True, "createdAt": now, "updatedAt": now,
    })
    it_id = ensure_dept({
        "name": "Information Technology", "code": "IT", "degreeType": "B.Tech.",
        "durationYears": 4, "totalSemesters": 8,
        "description": "Department of Information Technology",
        "programmes": [], "isActive": True, "createdAt": now, "updatedAt": now,
    })
    me_id = ensure_dept({
        "name": "Mechanical Engineering", "code": "ME", "degreeType": "B.E.",
        "durationYears": 4, "totalSemesters": 8,
        "description": "Department of Mechanical Engineering",
        "programmes": [], "isActive": True, "createdAt": now, "updatedAt": now,
    })

    # 2. Academic Years (3) & Semesters (4)
    def ensure_ay(name, start, end, dept_id, batch_name, active):
        ex = db.academic_years.find_one({"name": name})
        return ex["_id"] if ex else db.academic_years.insert_one({
            "name": name, "startDate": start, "endDate": end,
            "departmentId": dept_id, "batchName": batch_name,
            "isActive": active, "createdAt": now, "updatedAt": now,
        }).inserted_id

    ensure_ay("2024-2025", "2024", "2025", cse_id, "CSE-2024-A", False)
    ensure_ay("2025-2026", "2025", "2026", cse_id, "CSE-2025-A", False)
    ay_26_id = ensure_ay("2026-2027", "2026", "2027", cse_id, "CSE-2026-A", True)

    def ensure_sem(num, dept_id):
        ex = db.semesters.find_one({"number": num, "academicYearId": ay_26_id})
        return ex["_id"] if ex else db.semesters.insert_one({
            "name": f"Semester {num}", "number": num, "academicYearId": ay_26_id, "departmentId": dept_id,
            "startDate": "2026-07-01", "endDate": "2026-12-31", "isActive": True, "createdAt": now, "updatedAt": now,
        }).inserted_id

    sem3_id = ensure_sem(3, cse_id)
    sem5_id = ensure_sem(5, cse_id)
    sem6_id = ensure_sem(6, cse_id)
    sem7_id = ensure_sem(7, cse_id)

    # 3. Faculty (5)
    faculty_specs = [
        ("Dr. Ananya Sharma", "ananya.faculty@examai.edu", "FAC001", cse_id),
        ("Prof. Rajesh Kumar", "rajesh.faculty@examai.edu", "FAC002", cse_id),
        ("Dr. Meera Nair", "meera.faculty@examai.edu", "FAC003", ece_id),
        ("Prof. Arun Prakash", "arun.faculty@examai.edu", "FAC004", it_id),
        ("Dr. Kavitha Menon", "kavitha.faculty@examai.edu", "FAC005", me_id),
    ]
    faculty_ids = []
    for name, email, emp_id, dept in faculty_specs:
        existing_u = db.users.find_one({"email": email})
        if existing_u:
            uid = existing_u["_id"]
        else:
            uid = db.users.insert_one({
                "fullName": name, "email": email,
                "passwordHash": generate_password_hash(default_faculty_pw),
                "role": "faculty", "isActive": True, "preferences": {"notifications": True},
                "createdAt": now, "updatedAt": now, "lastLoginAt": None,
            }).inserted_id
            db.faculty.insert_one({
                "userId": uid, "employeeId": emp_id, "departmentId": dept,
                "assignedSubjects": [], "assignedBatches": [], "status": "active",
            })
        faculty_ids.append(uid)

    # 4. Subjects (8 across multiple semesters & departments)
    def ensure_subject(doc):
        ex = db.subjects.find_one({"code": doc["code"]})
        return ex["_id"] if ex else db.subjects.insert_one(doc).inserted_id

    subj_ai = ensure_subject({
        "name": "Artificial Intelligence & Machine Learning", "code": "CS701",
        "departmentId": cse_id, "semesterId": sem5_id, "semesterNumber": 5,
        "topics": ["Machine Learning Fundamentals", "Natural Language Processing", "Deep Learning", "Machine Learning Lifecycle"],
        "credits": 4, "facultyIds": [faculty_ids[0]], "isActive": True, "createdAt": now, "updatedAt": now,
    })
    subj_db = ensure_subject({
        "name": "Database Management Systems", "code": "CS702",
        "departmentId": cse_id, "semesterId": sem5_id, "semesterNumber": 5,
        "topics": ["Normalization", "Indexing", "Transactions"],
        "credits": 4, "facultyIds": [faculty_ids[1]], "isActive": True, "createdAt": now, "updatedAt": now,
    })
    subj_ds = ensure_subject({
        "name": "Data Structures & Algorithms", "code": "CS301",
        "departmentId": cse_id, "semesterId": sem3_id, "semesterNumber": 3,
        "topics": ["Trees", "Graphs", "Dynamic Programming"],
        "credits": 4, "facultyIds": [faculty_ids[0]], "isActive": True, "createdAt": now, "updatedAt": now,
    })
    subj_os = ensure_subject({
        "name": "Operating Systems", "code": "CS601",
        "departmentId": cse_id, "semesterId": sem6_id, "semesterNumber": 6,
        "topics": ["Scheduling", "Memory Management", "Deadlocks"],
        "credits": 3, "facultyIds": [faculty_ids[1]], "isActive": True, "createdAt": now, "updatedAt": now,
    })
    subj_cc = ensure_subject({
        "name": "Cloud Computing & Distributed Systems", "code": "IT501",
        "departmentId": it_id, "semesterId": sem5_id, "semesterNumber": 5,
        "topics": ["Virtualization", "Distributed Consensus", "Microservices"],
        "credits": 3, "facultyIds": [faculty_ids[3]], "isActive": True, "createdAt": now, "updatedAt": now,
    })
    subj_sec = ensure_subject({
        "name": "Network Security & Cryptography", "code": "IT601",
        "departmentId": it_id, "semesterId": sem6_id, "semesterNumber": 6,
        "topics": ["Symmetric Encryption", "RSA", "TLS"],
        "credits": 3, "facultyIds": [faculty_ids[3]], "isActive": True, "createdAt": now, "updatedAt": now,
    })
    subj_dsp = ensure_subject({
        "name": "Digital Signal Processing", "code": "EC501",
        "departmentId": ece_id, "semesterId": sem5_id, "semesterNumber": 5,
        "topics": ["FFT", "IIR Filters", "Sampling"],
        "credits": 4, "facultyIds": [faculty_ids[2]], "isActive": True, "createdAt": now, "updatedAt": now,
    })
    subj_thermo = ensure_subject({
        "name": "Engineering Thermodynamics", "code": "ME301",
        "departmentId": me_id, "semesterId": sem3_id, "semesterNumber": 3,
        "topics": ["Laws of Thermodynamics", "Entropy", "Heat Engines"],
        "credits": 4, "facultyIds": [faculty_ids[4]], "isActive": True, "createdAt": now, "updatedAt": now,
    })

    db.faculty.update_one({"userId": faculty_ids[0]}, {"$set": {"assignedSubjects": [subj_ai, subj_ds]}})
    db.faculty.update_one({"userId": faculty_ids[1]}, {"$set": {"assignedSubjects": [subj_db, subj_os]}})
    db.faculty.update_one({"userId": faculty_ids[2]}, {"$set": {"assignedSubjects": [subj_dsp]}})
    db.faculty.update_one({"userId": faculty_ids[3]}, {"$set": {"assignedSubjects": [subj_cc, subj_sec]}})
    db.faculty.update_one({"userId": faculty_ids[4]}, {"$set": {"assignedSubjects": [subj_thermo]}})

    # 5. Batches (4)
    def ensure_batch(name, dept_id, sem_id, sem_num, sec, fac_list, sub_list):
        ex = db.batches.find_one({"name": name})
        return ex["_id"] if ex else db.batches.insert_one({
            "name": name, "departmentId": dept_id, "semesterId": sem_id, "semesterNumber": sem_num,
            "academicYearId": ay_26_id, "section": sec, "facultyIds": fac_list,
            "subjectIds": sub_list, "isActive": True, "createdAt": now, "updatedAt": now,
        }).inserted_id

    batch_cse_id = ensure_batch("CSE-2026-A", cse_id, sem5_id, 5, "A", [faculty_ids[0], faculty_ids[1]], [subj_ai, subj_db])
    ensure_batch("CSE-2025-B", cse_id, sem7_id, 7, "B", [faculty_ids[1]], [subj_os])
    batch_ece_id = ensure_batch("ECE-2026-A", ece_id, sem5_id, 5, "A", [faculty_ids[2]], [subj_dsp])
    batch_it_id = ensure_batch("IT-2026-A", it_id, sem5_id, 5, "A", [faculty_ids[3]], [subj_cc, subj_sec])

    # 6. Students (25 across CSE, ECE, IT) & Enrollments
    first_names = [
        "Aarav", "Diya", "Karthik", "Sneha", "Vikram", "Ananya", "Rohan", "Priya", "Siddharth", "Meera",
        "Aditya", "Kavya", "Nikhil", "Pooja", "Rahul", "Nandini", "Arjun", "Swathi", "Pranav", "Divya",
        "Harish", "Lakshmi", "Surya", "Nithya", "Varun",
    ]
    last_names = ["Patel", "Nair", "Subramanian", "Iyer", "Reddy", "Menon", "Verma", "Krishnan", "Rao", "Bhat"]
    cse_students, ece_students, it_students = [], [], []
    for i in range(1, 26):
        email = f"student{i}@examai.edu"
        if i <= 18:
            dept_id, b_id, subjs, prefix, fac_id = cse_id, batch_cse_id, [subj_ai, subj_db], "CSE", faculty_ids[0]
        elif i <= 22:
            dept_id, b_id, subjs, prefix, fac_id = ece_id, batch_ece_id, [subj_dsp], "ECE", faculty_ids[2]
        else:
            dept_id, b_id, subjs, prefix, fac_id = it_id, batch_it_id, [subj_cc], "IT", faculty_ids[3]

        existing_s = db.users.find_one({"email": email})
        if existing_s:
            uid = existing_s["_id"]
        else:
            full_name = f"{first_names[i - 1]} {last_names[(i - 1) % len(last_names)]}"
            uid = db.users.insert_one({
                "fullName": full_name, "email": email,
                "passwordHash": generate_password_hash(default_student_pw),
                "role": "student", "isActive": True, "preferences": {"notifications": True},
                "createdAt": now, "updatedAt": now, "lastLoginAt": None,
            }).inserted_id
            db.students.insert_one({
                "userId": uid, "registrationNumber": f"{prefix}2026{i:03d}",
                "departmentId": dept_id, "academicYearId": ay_26_id, "semesterId": sem5_id,
                "semesterNumber": 5, "batchId": b_id, "facultyId": fac_id, "subjectIds": subjs,
                "section": "A", "enrollmentDate": now, "status": "active",
            })
        for sub in subjs:
            db.enrollments.update_one(
                {"studentId": uid, "subjectId": sub, "status": "active"},
                {"$set": {"batchId": b_id, "academicYearId": ay_26_id, "createdAt": now}},
                upsert=True,
            )
        if i <= 18:
            cse_students.append(uid)
        elif i <= 22:
            ece_students.append(uid)
        else:
            it_students.append(uid)

    # 7. Question Bank (22 questions across all 7 types & multiple subjects)
    ai_questions_spec = [
        {"topic": "Machine Learning Fundamentals", "questionType": "single_mcq", "questionText": "Which learning method uses labelled data?", "options": ["Supervised", "Unsupervised", "Reinforcement", "Random"], "correctAnswer": "Supervised", "difficulty": "Medium", "marks": 2.0, "estimatedTime": 60, "explanation": "Supervised learning trains on labelled input-output pairs."},
        {"topic": "Machine Learning Fundamentals", "questionType": "single_mcq", "questionText": "Which algorithm groups similar data points?", "options": ["Linear Regression", "K-Means Clustering", "Naive Bayes", "Logistic Regression"], "correctAnswer": "K-Means Clustering", "difficulty": "Medium", "marks": 2.0, "estimatedTime": 60, "explanation": "K-Means partitions data points into k clusters."},
        {"topic": "Machine Learning Fundamentals", "questionType": "single_mcq", "questionText": "Which technique predicts continuous numerical values?", "options": ["Classification", "Clustering", "Regression", "Tokenization"], "correctAnswer": "Regression", "difficulty": "Medium", "marks": 2.0, "estimatedTime": 60, "explanation": "Regression models continuous numeric targets."},
        {"topic": "Natural Language Processing", "questionType": "single_mcq", "questionText": "Which technique measures word importance in documents?", "options": ["ReLU", "TF-IDF", "Dropout", "Gradient Descent"], "correctAnswer": "TF-IDF", "difficulty": "Medium", "marks": 2.0, "estimatedTime": 60, "explanation": "TF-IDF measures term importance across a corpus."},
        {"topic": "Machine Learning Fundamentals", "questionType": "true_false", "questionText": "Unsupervised learning requires labelled data.", "options": ["True", "False"], "correctAnswer": "False", "difficulty": "Easy", "marks": 1.0, "estimatedTime": 30, "explanation": "Unsupervised learning uses unlabelled data."},
        {"topic": "Deep Learning", "questionType": "true_false", "questionText": "Deep learning is a subset of machine learning.", "options": ["True", "False"], "correctAnswer": "True", "difficulty": "Easy", "marks": 1.0, "estimatedTime": 30, "explanation": "Deep learning is a subfield of machine learning."},
        {"topic": "Natural Language Processing", "questionType": "fill_blank", "questionText": "The process of dividing text into smaller units is called ____.", "options": [], "correctAnswer": "Tokenization", "acceptedAnswers": ["tokenization", "tokenisation"], "difficulty": "Medium", "marks": 5.0, "estimatedTime": 90, "explanation": "Tokenization splits text into words or subwords."},
        {"topic": "Machine Learning Fundamentals", "questionType": "fill_blank", "questionText": "A model performing well on training data but poorly on unseen data suffers from ____.", "options": [], "correctAnswer": "Overfitting", "acceptedAnswers": ["overfitting"], "difficulty": "Medium", "marks": 5.0, "estimatedTime": 90, "explanation": "Overfitting occurs when a model memorizes training data."},
        {"topic": "Machine Learning Fundamentals", "questionType": "short_answer", "questionText": "Explain supervised and unsupervised learning.", "options": [], "correctAnswer": None, "referenceAnswer": "Supervised learning uses labelled datasets to train models for classification and regression tasks. Unsupervised learning uses unlabelled datasets to discover hidden patterns and relationships through techniques such as clustering.", "rubric": ["labelled datasets", "classification and regression", "unlabelled datasets", "clustering"], "difficulty": "Medium", "marks": 10.0, "estimatedTime": 240, "explanation": "Contrast labelled vs unlabelled learning."},
        {"topic": "Machine Learning Lifecycle", "questionType": "descriptive", "questionText": "Explain the machine learning lifecycle.", "options": [], "correctAnswer": None, "referenceAnswer": "The machine learning lifecycle consists of problem definition, data collection, data preprocessing, exploratory data analysis, feature selection, model selection, model training, model evaluation, deployment and monitoring.", "rubric": ["problem definition", "data preprocessing", "feature selection", "model training", "model evaluation", "deployment and monitoring"], "difficulty": "Hard", "marks": 20.0, "estimatedTime": 420, "explanation": "Describe end-to-end lifecycle stages."},
    ]

    extra_ai_spec = [
        {"subjectId": subj_ai, "topic": "Deep Learning", "questionType": "multiple_mcq", "questionText": "Select all activation functions used in neural networks:", "options": ["ReLU", "Sigmoid", "K-Means", "Tanh"], "correctAnswer": ["ReLU", "Sigmoid", "Tanh"], "difficulty": "Medium", "marks": 3.0, "estimatedTime": 60, "explanation": "ReLU, Sigmoid, and Tanh are activation functions."},
        {"subjectId": subj_ai, "topic": "Machine Learning Fundamentals", "questionType": "numerical", "questionText": "If a binary classifier has TP=40, FP=10, FN=10, what is precision (0 to 1)?", "options": [], "correctAnswer": "0.8", "numericTolerance": 0.05, "difficulty": "Medium", "marks": 2.0, "estimatedTime": 90, "explanation": "Precision = TP / (TP + FP) = 40 / 50 = 0.8."},
    ]

    db_questions_spec = [
        {"subjectId": subj_db, "topic": "Normalization", "questionType": "single_mcq", "questionText": "Which normal form eliminates transitive dependencies of non-prime attributes on a candidate key?", "options": ["1NF", "2NF", "3NF", "BCNF"], "correctAnswer": "3NF", "difficulty": "Medium", "marks": 2.0, "estimatedTime": 60, "explanation": "3NF removes transitive functional dependencies."},
        {"subjectId": subj_db, "topic": "Transactions", "questionType": "true_false", "questionText": "ACID stands for Atomicity, Consistency, Isolation, and Durability.", "options": ["True", "False"], "correctAnswer": "True", "difficulty": "Easy", "marks": 2.0, "estimatedTime": 30, "explanation": "ACID guarantees reliable transaction processing."},
        {"subjectId": subj_db, "topic": "Indexing", "questionType": "descriptive", "questionText": "Explain how B+ Tree indexing improves range query performance in relational databases.", "options": [], "correctAnswer": None, "referenceAnswer": "B+ Trees store all data pointers in linked leaf nodes, enabling fast logarithmic key lookup and sequential range scans without revisiting internal nodes.", "rubric": ["linked leaf nodes", "logarithmic lookup", "sequential range scans"], "difficulty": "Medium", "marks": 6.0, "estimatedTime": 180, "explanation": "Discuss linked leaf nodes and balanced tree depth."},
    ]

    it_questions_spec = [
        {"subjectId": subj_cc, "topic": "Virtualization", "questionType": "single_mcq", "questionText": "Which component manages virtual machines on a physical host?", "options": ["Hypervisor", "Compiler", "Router", "Linker"], "correctAnswer": "Hypervisor", "difficulty": "Easy", "marks": 2.0, "estimatedTime": 45, "explanation": "A hypervisor creates and runs virtual machines."},
        {"subjectId": subj_cc, "topic": "Microservices", "questionType": "true_false", "questionText": "Microservices share a single monolithic database by default.", "options": ["True", "False"], "correctAnswer": "False", "difficulty": "Medium", "marks": 2.0, "estimatedTime": 30, "explanation": "Microservices typically own isolated data stores."},
        {"subjectId": subj_cc, "topic": "Distributed Consensus", "questionType": "short_answer", "questionText": "What is the purpose of Raft or Paxos in distributed systems?", "options": [], "correctAnswer": None, "referenceAnswer": "Consensus algorithms like Raft and Paxos ensure replicated nodes agree on a single state or leader even when faults occur.", "rubric": ["consensus", "replicated nodes", "fault tolerance"], "difficulty": "Hard", "marks": 6.0, "estimatedTime": 180, "explanation": "Explain leader election and log replication."},
    ]

    ece_questions_spec = [
        {"subjectId": subj_dsp, "topic": "FFT", "questionType": "single_mcq", "questionText": "What is the time complexity of Radix-2 FFT for N samples?", "options": ["O(N^2)", "O(N log N)", "O(N)", "O(log N)"], "correctAnswer": "O(N log N)", "difficulty": "Medium", "marks": 2.0, "estimatedTime": 60, "explanation": "FFT reduces DFT complexity from O(N^2) to O(N log N)."},
        {"subjectId": subj_dsp, "topic": "Sampling", "questionType": "fill_blank", "questionText": "According to Nyquist theorem, sampling rate must be at least ____ the maximum signal frequency.", "options": [], "correctAnswer": "twice", "acceptedAnswers": ["2x", "double", "twice"], "difficulty": "Easy", "marks": 3.0, "estimatedTime": 60, "explanation": "fs >= 2 * fmax prevents aliasing."},
    ]

    def insert_questions(specs, default_subj, creator, status="Approved"):
        snaps = []
        for q in specs:
            sid = q.get("subjectId", default_subj)
            existing_q = db.questions.find_one({"subjectId": sid, "questionText": q["questionText"]})
            if existing_q:
                qdoc = existing_q
            else:
                qdoc = {
                    "subjectId": sid, "topic": q["topic"], "questionType": q["questionType"],
                    "questionText": q["questionText"], "options": q.get("options", []),
                    "correctAnswer": q.get("correctAnswer"), "acceptedAnswers": q.get("acceptedAnswers", []),
                    "referenceAnswer": q.get("referenceAnswer", ""), "rubric": q.get("rubric", []),
                    "explanation": q.get("explanation", ""), "difficulty": q.get("difficulty", "Medium"),
                    "marks": float(q["marks"]), "estimatedTime": q.get("estimatedTime", 60),
                    "numericTolerance": float(q.get("numericTolerance", 0.0)),
                    "creationSource": "manual", "reviewStatus": status, "version": 1,
                    "createdBy": creator, "createdAt": now, "updatedAt": now,
                }
                qdoc["_id"] = db.questions.insert_one(qdoc).inserted_id
            snaps.append({
                "questionId": qdoc["_id"], "topic": qdoc["topic"], "questionType": qdoc["questionType"],
                "questionText": qdoc["questionText"], "options": list(qdoc.get("options") or []),
                "correctAnswer": qdoc.get("correctAnswer"), "acceptedAnswers": list(qdoc.get("acceptedAnswers") or []),
                "referenceAnswer": qdoc.get("referenceAnswer", ""), "rubric": list(qdoc.get("rubric") or []),
                "explanation": qdoc.get("explanation", ""), "difficulty": qdoc["difficulty"],
                "marks": float(qdoc["marks"]), "numericTolerance": float(qdoc.get("numericTolerance", 0.0)),
                "section": "Section A",
            })
        return snaps

    aiml_snaps = insert_questions(ai_questions_spec, subj_ai, faculty_ids[0])
    insert_questions(extra_ai_spec, subj_ai, faculty_ids[0])
    dbms_snaps = insert_questions(db_questions_spec, subj_db, faculty_ids[1])
    it_snaps = insert_questions(it_questions_spec, subj_cc, faculty_ids[3])
    ece_snaps = insert_questions(ece_questions_spec, subj_dsp, faculty_ids[2])

    # 8. Examinations (5 across Published, Results Published, Scheduled, Draft)
    exam_aiml_id = db.examinations.insert_one({
        "title": "AI & ML - Internal Assessment I", "code": "AIML-IA-001",
        "description": "Assessment covering machine learning fundamentals, NLP and deep learning concepts.",
        "subjectId": subj_ai, "departmentId": cse_id, "academicYearId": ay_26_id,
        "semesterId": sem5_id, "semesterNumber": 5, "year": "Third Year", "section": "A", "difficulty": "Medium",
        "createdBy": faculty_ids[0], "examinationType": "Internal Assessment",
        "duration": 30, "totalMarks": 50.0, "passingMarks": 20.0,
        "instructions": "1. 10 questions carrying 50 marks.\n2. Duration: 30 minutes.\n3. Passing mark: 20/50.",
        "startTime": now - timedelta(hours=1), "endTime": now + timedelta(days=7),
        "questionSnapshots": aiml_snaps,
        "configuration": {
            "shuffleQuestions": False, "shuffleOptions": False, "negativeMarking": False,
            "negativeMarkFraction": 0.0, "partialCreditMcq": True, "maximumAttempts": 2,
            "autoSave": True, "autoSubmit": True, "allowQuestionNavigation": True,
            "monitoringEnabled": True, "allowAnswerReviewAfterPublish": True,
            "resultReleasePolicy": "manual_publish", "aiEvaluationEnabled": True, "facultyReviewRequired": True,
        },
        "status": "Published", "version": 1, "createdAt": now, "updatedAt": now,
    }).inserted_id

    exam_dbms_id = db.examinations.insert_one({
        "title": "DBMS Mid-Term Assessment", "code": "CS702-MT-01",
        "description": "Assessment covering Normalization, ACID Transactions, and B+ Tree Indexing.",
        "subjectId": subj_db, "departmentId": cse_id, "academicYearId": ay_26_id,
        "semesterId": sem5_id, "semesterNumber": 5, "year": "Third Year", "section": "A", "difficulty": "Medium",
        "createdBy": faculty_ids[1], "examinationType": "Mid-Term Examination",
        "duration": 30, "totalMarks": 10.0, "passingMarks": 4.0,
        "instructions": "Read each question carefully before answering.",
        "startTime": now - timedelta(days=5), "endTime": now - timedelta(days=4),
        "questionSnapshots": dbms_snaps,
        "configuration": {"maximumAttempts": 1, "allowAnswerReviewAfterPublish": True, "resultReleasePolicy": "manual_publish"},
        "status": "Results Published", "version": 1, "createdAt": now - timedelta(days=6), "updatedAt": now - timedelta(days=3),
    }).inserted_id

    exam_it_id = db.examinations.insert_one({
        "title": "Cloud Computing Quiz I", "code": "IT501-QZ-01",
        "description": "Assessment covering Virtualization, Microservices, and Distributed Consensus.",
        "subjectId": subj_cc, "departmentId": it_id, "academicYearId": ay_26_id,
        "semesterId": sem5_id, "semesterNumber": 5, "year": "Third Year", "section": "A", "difficulty": "Medium",
        "createdBy": faculty_ids[3], "examinationType": "Quiz",
        "duration": 20, "totalMarks": 10.0, "passingMarks": 4.0,
        "instructions": "Complete all 3 questions within 20 minutes.",
        "startTime": now - timedelta(days=2), "endTime": now - timedelta(days=1),
        "questionSnapshots": it_snaps,
        "configuration": {"maximumAttempts": 1, "allowAnswerReviewAfterPublish": True, "resultReleasePolicy": "manual_publish"},
        "status": "Results Published", "version": 1, "createdAt": now - timedelta(days=3), "updatedAt": now - timedelta(days=1),
    }).inserted_id

    exam_up_id = db.examinations.insert_one({
        "title": "AI & ML - Internal Assessment II", "code": "AIML-IA-002",
        "description": "Upcoming assessment on Deep Learning and Transformer architectures.",
        "subjectId": subj_ai, "departmentId": cse_id, "academicYearId": ay_26_id,
        "semesterId": sem5_id, "semesterNumber": 5, "year": "Third Year", "section": "A", "difficulty": "Hard",
        "createdBy": faculty_ids[0], "examinationType": "Internal Assessment",
        "duration": 45, "totalMarks": 50.0, "passingMarks": 20.0,
        "instructions": "Upcoming scheduled examination.",
        "startTime": now + timedelta(days=3), "endTime": now + timedelta(days=3, hours=2),
        "questionSnapshots": aiml_snaps,
        "configuration": {"maximumAttempts": 1, "resultReleasePolicy": "manual_publish"},
        "status": "Scheduled", "version": 1, "createdAt": now, "updatedAt": now,
    }).inserted_id

    db.examinations.insert_one({
        "title": "Digital Signal Processing IA-I", "code": "EC501-IA-01",
        "description": "Draft assessment on FFT and Sampling Theorem.",
        "subjectId": subj_dsp, "departmentId": ece_id, "academicYearId": ay_26_id,
        "semesterId": sem5_id, "semesterNumber": 5, "year": "Third Year", "section": "A", "difficulty": "Medium",
        "createdBy": faculty_ids[2], "examinationType": "Internal Assessment",
        "duration": 30, "totalMarks": 5.0, "passingMarks": 2.0,
        "instructions": "Draft examination.",
        "questionSnapshots": ece_snaps,
        "configuration": {"maximumAttempts": 1, "resultReleasePolicy": "manual_publish"},
        "status": "Draft", "version": 1, "createdAt": now, "updatedAt": now,
    })

    for eid in (exam_aiml_id, exam_dbms_id, exam_up_id):
        for sid in cse_students:
            db.exam_assignments.update_one(
                {"examinationId": eid, "studentId": sid},
                {"$set": {"attemptLimit": 2, "extraTimeMinutes": 0, "eligibilityStatus": "eligible", "assignedAt": now}},
                upsert=True,
            )
    for sid in it_students:
        db.exam_assignments.update_one(
            {"examinationId": exam_it_id, "studentId": sid},
            {"$set": {"attemptLimit": 1, "extraTimeMinutes": 0, "eligibilityStatus": "eligible", "assignedAt": now}},
            upsert=True,
        )

    # 9. Published Attempts, Evaluations & Results across CSE (CS702) and IT (IT501)
    cse_scores = [8.5, 9.0, 7.0, 6.5, 8.0, 3.5, 9.5, 7.5]
    first_result_id = None
    for idx, stu_uid in enumerate(cse_students[:8]):
        obtained = cse_scores[idx]
        pct = round((obtained / 10.0) * 100.0, 2)
        att_id = db.exam_attempts.insert_one({
            "examinationId": exam_dbms_id, "studentId": stu_uid, "attemptNumber": 1,
            "startedAt": now - timedelta(days=4, hours=2), "deadline": now - timedelta(days=4, hours=1, minutes=30),
            "submittedAt": now - timedelta(days=4, hours=1, minutes=40),
            "status": "submitted", "submissionReason": "manual_submission",
            "questionOrder": [str(s["questionId"]) for s in dbms_snaps], "optionOrder": {},
        }).inserted_id

        ans_vals = ["3NF", "True", "B+ Trees store pointers in linked leaf nodes for fast logarithmic lookup and sequential range scans."]
        for s_idx, snap in enumerate(dbms_snaps):
            db.student_answers.insert_one({
                "attemptId": att_id, "questionId": snap["questionId"], "studentId": stu_uid,
                "answer": ans_vals[s_idx], "markedForReview": False, "revision": 1, "savedAt": now - timedelta(days=4),
            })
            marks_awarded = snap["marks"] if (s_idx < 2 and obtained >= 4.0) else (0.0 if s_idx < 2 else max(0.0, round(obtained - 4.0, 2)))
            db.evaluations.insert_one({
                "attemptId": att_id, "questionId": snap["questionId"], "questionType": snap["questionType"],
                "maximumMarks": snap["marks"], "objectiveMarks": marks_awarded if s_idx < 2 else None,
                "aiSuggestedMarks": marks_awarded if s_idx == 2 else None,
                "facultyApprovedMarks": marks_awarded, "evaluationStatus": "approved",
                "evaluationComments": "Evaluated and approved by faculty.",
                "evaluatedBy": str(faculty_ids[1]), "evaluatedAt": now - timedelta(days=3),
            })

        res_id = db.results.insert_one({
            "attemptId": att_id, "examinationId": exam_dbms_id, "studentId": stu_uid, "subjectId": subj_db,
            "totalMarks": 10.0, "obtainedMarks": obtained, "objectiveMarks": 4.0 if obtained >= 4.0 else 0.0,
            "descriptiveMarks": max(0.0, round(obtained - 4.0, 2)),
            "percentage": pct, "grade": calculate_grade(pct), "passStatus": "Pass" if obtained >= 4.0 else "Fail",
            "correctCount": 3 if obtained >= 4.0 else 1, "incorrectCount": 0 if obtained >= 4.0 else 2,
            "unansweredCount": 0, "pendingReviewCount": 0,
            "topicBreakdown": [
                {"topic": "Normalization", "totalMarks": 2.0, "obtainedMarks": 2.0 if obtained >= 4.0 else 0.0, "accuracy": 100.0 if obtained >= 4.0 else 0.0},
                {"topic": "Transactions", "totalMarks": 2.0, "obtainedMarks": 2.0 if obtained >= 4.0 else 0.0, "accuracy": 100.0 if obtained >= 4.0 else 0.0},
                {"topic": "Indexing", "totalMarks": 6.0, "obtainedMarks": max(0.0, round(obtained - 4.0, 2)), "accuracy": round((max(0.0, obtained - 4.0) / 6.0) * 100, 1)},
            ],
            "sectionBreakdown": [{"section": "Section A", "totalMarks": 10.0, "obtainedMarks": obtained}],
            "status": "Published", "publishedAt": now - timedelta(days=3), "version": 1,
            "createdAt": now - timedelta(days=4), "updatedAt": now - timedelta(days=3),
        }).inserted_id
        if idx == 0:
            first_result_id = res_id

    for idx, stu_uid in enumerate(it_students):
        obtained = [8.0, 9.0, 7.5][idx % 3]
        pct = round((obtained / 10.0) * 100.0, 2)
        att_id = db.exam_attempts.insert_one({
            "examinationId": exam_it_id, "studentId": stu_uid, "attemptNumber": 1,
            "startedAt": now - timedelta(days=2), "deadline": now - timedelta(days=2) + timedelta(minutes=20),
            "submittedAt": now - timedelta(days=2) + timedelta(minutes=15),
            "status": "submitted", "submissionReason": "manual_submission",
            "questionOrder": [str(s["questionId"]) for s in it_snaps], "optionOrder": {},
        }).inserted_id
        for s_idx, snap in enumerate(it_snaps):
            db.student_answers.insert_one({
                "attemptId": att_id, "questionId": snap["questionId"], "studentId": stu_uid,
                "answer": snap["correctAnswer"] or "Raft ensures consensus across replicated nodes.",
                "markedForReview": False, "revision": 1, "savedAt": now - timedelta(days=2),
            })
            marks_awarded = snap["marks"] if s_idx < 2 else round(obtained - 4.0, 2)
            db.evaluations.insert_one({
                "attemptId": att_id, "questionId": snap["questionId"], "questionType": snap["questionType"],
                "maximumMarks": snap["marks"], "objectiveMarks": marks_awarded if s_idx < 2 else None,
                "aiSuggestedMarks": marks_awarded if s_idx == 2 else None,
                "facultyApprovedMarks": marks_awarded, "evaluationStatus": "approved",
                "evaluationComments": "Approved.", "evaluatedBy": str(faculty_ids[3]), "evaluatedAt": now - timedelta(days=1),
            })
        db.results.insert_one({
            "attemptId": att_id, "examinationId": exam_it_id, "studentId": stu_uid, "subjectId": subj_cc,
            "totalMarks": 10.0, "obtainedMarks": obtained, "objectiveMarks": 4.0, "descriptiveMarks": round(obtained - 4.0, 2),
            "percentage": pct, "grade": calculate_grade(pct), "passStatus": "Pass",
            "correctCount": 3, "incorrectCount": 0, "unansweredCount": 0, "pendingReviewCount": 0,
            "topicBreakdown": [{"topic": "Distributed Consensus", "totalMarks": 6.0, "obtainedMarks": round(obtained - 4.0, 2), "accuracy": 75.0}],
            "sectionBreakdown": [{"section": "Section A", "totalMarks": 10.0, "obtainedMarks": obtained}],
            "status": "Published", "publishedAt": now - timedelta(days=1), "version": 1,
            "createdAt": now - timedelta(days=2), "updatedAt": now - timedelta(days=1),
        })

    # 10. Pending AI Review Attempts (Students 2 & 3 on AIML-IA-001) + Integrity Events
    for stu_uid in cse_students[1:3]:
        att_pending_id = db.exam_attempts.insert_one({
            "examinationId": exam_aiml_id, "studentId": stu_uid, "attemptNumber": 1,
            "startedAt": now - timedelta(minutes=40), "deadline": now - timedelta(minutes=10),
            "submittedAt": now - timedelta(minutes=15),
            "status": "submitted", "submissionReason": "manual_submission",
            "questionOrder": [str(s["questionId"]) for s in aiml_snaps], "optionOrder": {},
        }).inserted_id
        for snap in aiml_snaps:
            ans_val = snap["correctAnswer"] if snap["correctAnswer"] is not None else "Supervised learning uses labelled data while unsupervised learning discovers patterns in unlabelled data."
            db.student_answers.insert_one({
                "attemptId": att_pending_id, "questionId": snap["questionId"], "studentId": stu_uid,
                "answer": ans_val, "markedForReview": False, "revision": 1, "savedAt": now - timedelta(minutes=16),
            })
            is_obj = snap["questionType"] not in ("short_answer", "descriptive")
            db.evaluations.insert_one({
                "attemptId": att_pending_id, "questionId": snap["questionId"], "questionType": snap["questionType"],
                "maximumMarks": snap["marks"], "objectiveMarks": snap["marks"] if is_obj else None,
                "aiSuggestedMarks": round(snap["marks"] * 0.75, 2) if not is_obj else None,
                "facultyApprovedMarks": snap["marks"] if is_obj else None,
                "evaluationStatus": "auto_graded" if is_obj else "pending_review",
                "evaluationComments": "Provisional AI evaluation awaiting faculty review." if not is_obj else "Exact match.",
                "evaluatedBy": "system" if is_obj else "ai_provisional", "evaluatedAt": now - timedelta(minutes=15),
            })
        db.results.insert_one({
            "attemptId": att_pending_id, "examinationId": exam_aiml_id, "studentId": stu_uid, "subjectId": subj_ai,
            "totalMarks": 50.0, "obtainedMarks": 42.5, "objectiveMarks": 20.0, "descriptiveMarks": 22.5,
            "percentage": 85.0, "grade": "A", "passStatus": "Pass",
            "correctCount": 10, "incorrectCount": 0, "unansweredCount": 0, "pendingReviewCount": 2,
            "topicBreakdown": [{"topic": "Machine Learning Fundamentals", "totalMarks": 21.0, "obtainedMarks": 18.5, "accuracy": 88.1}],
            "sectionBreakdown": [{"section": "Section A", "totalMarks": 50.0, "obtainedMarks": 42.5}],
            "status": "Pending Evaluation", "version": 1, "createdAt": now - timedelta(minutes=15), "updatedAt": now - timedelta(minutes=15),
        })
        db.examination_events.insert_one({
            "attemptId": att_pending_id, "examinationId": exam_aiml_id, "studentId": stu_uid,
            "eventType": "tab_switch", "eventTime": now - timedelta(minutes=25),
            "safeMetadata": {"visibilityState": "hidden"}, "reviewStatus": "pending",
        })

    # 11. Practice Sessions, Feedback, Notifications, Audit Logs, System Settings
    for p_idx in range(3):
        db.practice_sessions.insert_one({
            "studentId": cse_students[p_idx], "subjectId": subj_ai, "topic": "Machine Learning Fundamentals",
            "currentDifficulty": "Medium", "questions": [{"questionId": aiml_snaps[0]["questionId"], "isCorrect": True, "difficulty": "Medium"}],
            "score": 1, "totalAttempted": 1, "status": "completed", "createdAt": now - timedelta(days=1), "completedAt": now - timedelta(days=1),
        })
    db.feedback.insert_many([
        {"studentId": cse_students[0], "category": "revaluation", "examinationId": exam_dbms_id, "resultId": first_result_id, "message": "Requesting review of Q3 descriptive rubric marks.", "status": "Open", "createdAt": now - timedelta(days=2), "updatedAt": now - timedelta(days=2)},
        {"studentId": cse_students[2], "category": "general", "examinationId": exam_dbms_id, "message": "Timer and auto-save worked smoothly.", "status": "Resolved", "facultyResponse": "Thank you for the feedback.", "createdAt": now - timedelta(days=2), "updatedAt": now - timedelta(days=1)},
    ])
    db.notifications.insert_many([
        {"userId": cse_students[0], "type": "exam_assigned", "title": "New Examination Assigned: AI & ML - Internal Assessment I", "message": "You have been assigned to AIML-IA-001.", "isRead": False, "createdAt": now},
        {"userId": cse_students[0], "type": "result_published", "title": "Results Published: DBMS Mid-Term Assessment", "message": "Your result for CS702-MT-01 is now available.", "isRead": False, "createdAt": now - timedelta(days=3)},
        {"userId": faculty_ids[0], "type": "submission_review", "title": "Pending AI Evaluation Review", "message": "Students submitted AIML-IA-001 for AI-assisted review.", "isRead": False, "createdAt": now - timedelta(minutes=15)},
        {"userId": faculty_ids[1], "type": "revaluation", "title": "New Revaluation Request", "message": "Aarav Patel requested a review on CS702-MT-01.", "isRead": False, "createdAt": now - timedelta(days=2)},
    ])
    db.audit_logs.insert_many([
        {"actorId": faculty_ids[0], "action": "examination.publish", "resourceType": "examination", "resourceId": exam_aiml_id, "outcome": "success", "createdAt": now},
        {"actorId": faculty_ids[1], "action": "results.publish", "resourceType": "examination", "resourceId": exam_dbms_id, "outcome": "success", "createdAt": now - timedelta(days=3)},
        {"actorId": faculty_ids[3], "action": "results.publish", "resourceType": "examination", "resourceId": exam_it_id, "outcome": "success", "createdAt": now - timedelta(days=1)},
    ])
    db.system_settings.update_one(
        {"key": "institutionName"},
        {"$set": {"key": "institutionName", "value": "ExamAI University", "updatedAt": now}},
        upsert=True,
    )
    print("[SUCCESS] Rich real-time testing data seeded across all modules.")


if __name__ == "__main__":
    seed_all_data(reset="--reset" in sys.argv)
