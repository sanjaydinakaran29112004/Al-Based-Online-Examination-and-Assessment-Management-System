# AI-Based Online Examination and Assessment Management System

**Product Name:** ExamAI – Intelligent Examination and Assessment Platform  
**Tagline:** Smarter Assessments. Better Learning Outcomes.

---

## 1. Abstract
ExamAI is an enterprise-grade, open-source web platform designed to digitize institutional examination administration, question bank curation, online test delivery, automated objective grading, explainable AI-assisted descriptive evaluation, and student performance analytics. Built with a React + Vite + Tailwind CSS frontend, a modular Python Flask REST API backend, and MongoDB (`examai_db`), the system integrates local Natural Language Processing (NLTK, spaCy, TF-IDF, Cosine Similarity) and supervised Machine Learning (Scikit-learn Random Forest Classifier persisted with Joblib) without relying on paid third-party LLM APIs. All AI outputs—including generated candidate questions and descriptive answer scores—are explicitly explainable and remain provisional until reviewed and approved by faculty.

## 2. Introduction
Traditional paper-based examinations and basic online quiz tools struggle with manual question authoring, inconsistent descriptive grading, lack of server-authoritative timing controls, and limited post-exam diagnostic feedback. ExamAI addresses these gaps through a unified, role-based platform serving Administrators, Faculty/Examiners, and Students.

## 3. Problem Statement
Educational institutions face high administrative overhead in scheduling exams, maintaining question banks, preventing answer-key exposure, ensuring reliable auto-save during network interruptions, and grading descriptive responses fairly and transparently.

## 4. Existing System
Existing systems either rely on manual paper grading or basic LMS quiz modules that only support objective MCQs, lack NLP-assisted question generation from study material, offer no explainable descriptive scoring signals, or depend on opaque, costly external LLM APIs.

## 5. Proposed System
ExamAI provides a self-contained, transparent, and secure client-server system featuring:
- Role-based access control (Admin, Faculty, Student) with HttpOnly JWT cookies and CSRF protection.
- Centralized academic hierarchy and 7-type question bank.
- Local NLP-based template question generation from TXT, PDF, and DOCX files.
- Supervised Random Forest difficulty prediction with a documented rule-based fallback.
- Server-authoritative examination timer, debounced auto-save, refresh recovery, and idempotent submission.
- Deterministic objective evaluation + explainable TF-IDF/concept-coverage descriptive scoring for faculty review.
- Recharts analytics, rule-based adaptive practice, ReportLab PDF scorecards, and OpenPyXL Excel exports.

## 6. Project Objectives
1. Digitize examination management and academic hierarchy administration.
2. Support secure online examinations with server-authoritative deadlines and answer recovery.
3. Maintain a centralized, versioned question bank across 7 question types.
4. Generate candidate questions from learning materials using local NLP.
5. Predict question difficulty using Random Forest ML (with transparent rule-based fallback).
6. Automatically evaluate objective questions and assist faculty with explainable descriptive scoring.
7. Provide adaptive practice, personalized recommendations, downloadable PDF/Excel/CSV reports, and audit logging.

## 7. Project Scope
The platform supports English-language NLP processing, local/Atlas MongoDB persistence, and three user roles (Admin, Faculty, Student) across 35 functional modules. It intentionally excludes invasive biometric/webcam surveillance and paid cloud AI APIs.

## 8. Functional Requirements
- **Authentication & RBAC:** Registration, login, JWT cookies + Bearer headers, token revocation, password strength validation, profile & password management.
- **Academic & User Management:** CRUD & archive for departments, academic years, semesters, courses, subjects, batches, enrollments, students (with CSV/XLSX bulk import), and faculty.
- **Question Bank & AI:** 7 question types, approval workflow, CSV import/export, NLP question generation, Random Forest difficulty prediction.
- **Examination Engine:** Immutable question snapshots, scheduling, batch/student assignment, instructions, server timer, debounced auto-save, idempotent submit, non-invasive activity events.
- **Evaluation, Results & Analytics:** Objective grading, AI descriptive scoring + flags, manual override, result publication, revaluation workflow, student/faculty/admin analytics, adaptive practice, PDF/Excel/CSV reports.

## 9. Non-Functional Requirements
- **Security:** Werkzeug password hashing, RBAC, ownership checks, rate limiting (Flask-Limiter), formula-injection sanitization in exports, protected answer keys.
- **Reliability:** Atomic MongoDB updates, idempotent submission, browser-refresh attempt recovery.
- **Maintainability:** Modular Flask blueprints/services, reusable React components, centralized Axios client.

## 10. Hardware Requirements
- **Development/Demo Machine:** Dual-core CPU (4+ cores recommended), 8 GB RAM (16 GB recommended), 10 GB free disk space.
- **Client Browser:** Modern desktop or mobile browser (Chrome, Edge, Firefox) with 1280×720+ or responsive mobile viewport.

## 11. Software Requirements
- **OS:** Windows 10/11 (or Linux/macOS)
- **Backend:** Python 3.11+ (verified on 3.13.7), Flask 3.1+, PyMongo, Scikit-learn, Pandas, NumPy, Joblib, NLTK, spaCy, pypdf, python-docx, ReportLab, OpenPyXL, Flasgger, Pytest, mongomock.
- **Frontend:** Node.js 18+ (verified on v22.18.0), React 18, Vite 5, Tailwind CSS 3, Axios, Recharts, Lucide React, React Hook Form, Vitest, React Testing Library.
- **Database:** MongoDB Community Edition or MongoDB Atlas Free Tier.

## 12. System Architecture
```mermaid
flowchart LR
    Client["React + Vite Frontend"] -->|HTTPS / REST JSON| API["Flask REST API + JWT/RBAC"]
    API --> Services["Application Services"]
    Services --> AI["Local AI/NLP Engine (NLTK, spaCy, Scikit-learn, Joblib)"]
    Services --> DB[("MongoDB (examai_db)")]
    Services --> Reports["ReportLab PDF / OpenPyXL Excel"]
```

## 13. Module Descriptions
The system implements all 35 modules: Public Website, Authentication & Authorization, Admin/Faculty/Student Dashboards, User Management, Department/Academic Year/Semester/Course/Subject/Batch/Enrollment Management, Question Bank, AI Question Generation, Difficulty Prediction, Examination Creation/Scheduling/Assignment, Online Exam Interface, Server Timer, Auto-Save, Submission, Objective Evaluation, AI Descriptive Evaluation, Manual Evaluation, Result Management, Performance Analytics, Adaptive Practice, Recommendations, Integrity Monitoring, Notifications, Feedback & Revaluation, Reports, AI Model Management, Audit Logs, and System Health.

## 14. Use Case Diagram
```mermaid
flowchart TD
    Admin((Administrator)) --> UC1["Manage Academic Structure & Users"]
    Admin --> UC2["Monitor Health, Audit Logs & AI Models"]
    Faculty((Faculty)) --> UC3["Manage Question Bank & NLP Generation"]
    Faculty --> UC4["Create, Schedule & Assign Examinations"]
    Faculty --> UC5["Review AI Scores & Publish Results"]
    Student((Student)) --> UC6["Attend Exam with Auto-Save & Timer"]
    Student --> UC7["View Results, Analytics & PDF Scorecard"]
    Student --> UC8["Adaptive Practice & Revaluation Requests"]
```

## 15. Data Flow Diagram Level 0
```mermaid
flowchart LR
    Admin["Administrator"] -->|Academic & User Data| System["ExamAI Platform"]
    Faculty["Faculty"] -->|Questions, Material, Grades| System
    Student["Student"] -->|Exam Answers, Feedback| System
    System -->|Reports, Health, Logs| Admin
    System -->|Generated Questions, AI Scores| Faculty
    System -->|Exams, Results, Analytics| Student
```

## 16. Data Flow Diagram Level 1
```mermaid
flowchart TD
    S["Student"] -->|1. Start Exam| P1["Attempt & Timer Engine"]
    P1 -->|Read Snapshots| D1[("examinations")]
    S -->|2. Save Answer| P2["Auto-Save Processor"]
    P2 -->|Atomic Upsert| D2[("student_answers")]
    S -->|3. Submit| P3["Evaluation Engine"]
    P3 -->|Objective + AI Descriptive| D3[("evaluations & results")]
    F["Faculty"] -->|4. Review & Publish| P3
    P3 -->|Published Scorecard| S
```

## 17. Activity Diagram (Student Examination)
```mermaid
flowchart TD
    A["Login & View Assigned Exams"] --> B["Read Instructions & Confirm"]
    B --> C["Start Attempt (Server Deadline Set)"]
    C --> D["Answer Questions (Debounced Auto-Save)"]
    D --> E{"Timer Expired or Manual Submit?"}
    E -->|No| D
    E -->|Yes| F["Lock Attempt & Run Objective + AI Evaluation"]
    F --> G["Faculty Review & Result Publication"]
```

## 18. Sequence Diagram (Auto-Save & Submission)
```mermaid
sequenceDiagram
    participant Student
    participant ReactUI
    participant FlaskAPI
    participant MongoDB
    Student->>ReactUI: Select Answer
    ReactUI->>FlaskAPI: PUT /attempts/:id/answers/:qId (debounced)
    FlaskAPI->>MongoDB: Check deadline & upsert student_answers
    MongoDB-->>FlaskAPI: Saved (revision N)
    FlaskAPI-->>ReactUI: 200 OK (Saved)
    Student->>ReactUI: Click Submit
    ReactUI->>FlaskAPI: POST /attempts/:id/submit
    FlaskAPI->>MongoDB: Lock attempt + store evaluations & result
    FlaskAPI-->>ReactUI: 200 OK (Submission Receipt)
```

## 19. Class Diagram (Core Domain)
```mermaid
classDiagram
    class User {
        +ObjectId id
        +String fullName
        +String email
        +String role
        +Boolean isActive
    }
    class Question {
        +ObjectId id
        +String questionType
        +String difficulty
        +Float marks
        +String reviewStatus
    }
    class Examination {
        +ObjectId id
        +String code
        +Int duration
        +List questionSnapshots
        +String status
    }
    class ExamAttempt {
        +ObjectId id
        +DateTime startedAt
        +DateTime deadline
        +String status
    }
    class Evaluation {
        +Float objectiveMarks
        +Float aiSuggestedMarks
        +Float facultyApprovedMarks
        +String evaluationStatus
    }
    User "1" --> "*" ExamAttempt
    Examination "1" --> "*" ExamAttempt
    ExamAttempt "1" --> "*" Evaluation
```

## 20. MongoDB Database Schema (`examai_db`)
Collections implemented with indexes in `backend/scripts/create_indexes.py`:
`users`, `students`, `faculty`, `departments`, `academic_years`, `semesters`, `courses`, `subjects`, `batches`, `enrollments`, `questions`, `question_generation_jobs`, `examinations`, `exam_assignments`, `exam_attempts`, `student_answers`, `evaluations`, `results`, `practice_sessions`, `recommendations`, `examination_events`, `feedback`, `notifications`, `model_registry`, `dataset_metadata`, `audit_logs`, `system_settings`, `revoked_tokens` (with TTL index on `expiresAt`).

## 21. Examination Lifecycle
```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Scheduled
    Draft --> Published
    Scheduled --> Published
    Published --> Ongoing
    Ongoing --> Closed
    Closed --> UnderEvaluation
    UnderEvaluation --> ResultsPublished
    ResultsPublished --> Archived
    Draft --> Cancelled
    Published --> Cancelled
```

## 22. NLP Question Generation Methodology
`backend/ai/question_generator.py` segments source text into sentences, computes TF-IDF term importance (`TfidfVectorizer`), extracts entities/noun phrases (spaCy `en_core_web_sm` or regex/NLTK fallback), and populates source-grounded templates (`single_mcq`, `fill_blank`, `short_answer`, `true_false`). Distractors are drawn strictly from other extracted concepts in the supplied text; if fewer than 3 distractors exist, the generator converts the item to `fill_blank`. All generated items remain `Draft` until faculty approval.

## 23. Descriptive Answer Evaluation Methodology
`backend/ai/answer_evaluator.py` normalizes Unicode, tokenizes, lemmatizes, preserves negations (`not`, `never`, `no`, `n't`), and computes three signals:
- **Lexical Similarity (40% default weight):** TF-IDF cosine similarity between student and reference/accepted answers.
- **Required Concept Coverage (40% default weight):** Proportion of rubric/reference concepts present in the student response.
- **Rubric Completeness (20% default weight):** Alignment with rubric criteria.
It also flags `negation_conflict`, `keyword_stuffing_risk`, and `low_relevance`, returning `reviewRequired: True` so faculty always review consequential grades.

## 24. TF-IDF Explanation
Term Frequency–Inverse Document Frequency (TF-IDF) weights each term $t$ in document $d$ across corpus $D$ as $\text{TF}(t,d) \times \log\left(\frac{N}{\text{DF}(t)}\right)$, emphasizing informative domain terms over common words.

## 25. Cosine Similarity Explanation
Given two TF-IDF vectors $\mathbf{A}$ and $\mathbf{B}$, cosine similarity computes $\frac{\mathbf{A} \cdot \mathbf{B}}{\|\mathbf{A}\| \|\mathbf{B}\|}$, measuring directional lexical overlap independent of answer length.

## 26. Random Forest Algorithm Explanation
Random Forest (`sklearn.ensemble.RandomForestClassifier`) trains an ensemble of decision trees on bootstrap samples of question features (`word_count`, `avg_word_length`, `question_type`, `num_options`, `marks`, `estimated_time`, `technical_keyword_count`, `sentence_count`) and predicts difficulty (`Easy`, `Medium`, `Hard`) via majority vote.

## 27. Dataset Description
`backend/datasets/difficulty_labeled_template.csv` defines the 8 numeric/encoded features and target `difficulty` class (`Easy`, `Medium`, `Hard`). No synthetic dataset is disguised as real academic data; when `datasets/difficulty_labeled.csv` is absent or has fewer than 15 labeled rows, the system transparently uses its rule-based difficulty fallback.

## 28. Model Training Workflow
Run `python -m ai.train_model` to validate the CSV, impute missing values (`SimpleImputer(strategy="median")`), perform a stratified train/test split, fit `RandomForestClassifier(n_estimators=100, class_weight="balanced")`, compute metrics, persist `difficulty_model.joblib` with SHA256 checksum, and update `models/registry.json`.

## 29. Actual Model Evaluation Results
- **Live Workspace Status:** No genuine institutional labeled dataset (`difficulty_labeled.csv`) is present in the workspace; therefore, the production registry (`backend/models/registry.json`) has `activeModel: null` and runs in `rule_based_fallback` mode.
- **Unit-Test Verification:** In `tests/test_ai_modules.py::test_difficulty_fallback_and_ml_training`, training on a 21-row temporary fixture verified `RandomForestClassifier` training, Joblib persistence, SHA256 checksum verification, and `load_difficulty_model()` returning `mode: "random_forest_ml"`.

## 30. Adaptive Assessment Methodology
`backend/ai/adaptive_assessment.py` starts practice sessions at `Medium` difficulty. Two consecutive correct answers step difficulty up (`Easy` -> `Medium` -> `Hard`); two consecutive incorrect answers step difficulty down; mixed outcomes maintain current difficulty. Formal graded examinations never dynamically alter difficulty.

## 31. API Documentation
Base URL: `/api/v1`. Interactive Swagger/OpenAPI documentation is served by Flasgger at `/apidocs` when the Flask backend is running.

## 32. Security Implementation
- Werkzeug PBKDF2 password hashing; password hashes never returned.
- JWT in HttpOnly cookies + CSRF protection + Bearer header support; token revocation via `revoked_tokens` TTL collection.
- Role-based decorators (`@role_required`) and resource ownership checks.
- Rate limiting via `Flask-Limiter`, restricted CORS, upload size limits (`MAX_CONTENT_LENGTH`), and spreadsheet formula-injection sanitization (`sanitize_spreadsheet_cell`).

## 33. Responsible AI Considerations
- AI-generated questions are strictly drafts requiring faculty review.
- AI descriptive grades are provisional (`reviewRequired: True`) and never auto-published without faculty finalization.
- Integrity monitoring records only non-invasive visibility/network events as review indicators—no webcam, facial recognition, or automated cheating penalties.

## 34. Testing Methodology
- **Backend:** `pytest` with `mongomock` isolated in-memory MongoDB (`backend/tests/`).
- **Frontend:** `vitest` + `@testing-library/react` + `jsdom` (`frontend/tests/`), plus `vite build` production bundle verification.

## 35. Actual Test Results
Executed after final code edits:
- **Backend Pytest (`backend\venv\Scripts\python.exe -m pytest -v`):** **12 passed, 0 failed** in 4.12s (`test_ai_modules.py`: 5 passed; `test_auth_and_rbac.py`: 5 passed; `test_exam_engine_and_evaluation.py`: 2 passed).
- **Frontend Vitest (`npm run test`):** **2 passed, 0 failed** in 5.20s (`tests/App.test.jsx`).
- **Frontend Production Build (`npm run build`):** Succeeded in 11.30s (`dist/index.html`, CSS, and JS bundles generated).

## 36. Screenshots Checklist
- [ ] Public Landing Page & Login Page
- [ ] Admin Dashboard, Academic Management & AI Model Status
- [ ] Faculty Question Bank & NLP Question Generator
- [ ] Faculty Evaluation Workspace (AI Breakdown + Override)
- [ ] Student Examination Interface (Timer, Palette, Auto-Save)
- [ ] Student Performance Analytics (Recharts) & PDF Scorecard

## 37. Advantages
Zero paid API costs, full data privacy, explainable AI signals, resilient exam recovery, and clean modular architecture.

## 38. Limitations
- NLP processing currently supports English only.
- Scanned image PDFs without embedded text (OCR) are not supported.
- Random Forest difficulty prediction requires genuine faculty-labeled training data before ML mode activates.

## 39. Future Enhancements
- Multilingual NLP support, optional OCR for scanned PDFs, item-response-theory (IRT) analytics, and institutional SSO integration.

## 40. Conclusion
ExamAI successfully demonstrates a complete, secure, and responsible AI-powered online examination and assessment management system ready for academic demonstration and evaluation.

## 41. References
- Flask Documentation: https://flask.palletsprojects.com/
- Scikit-learn Documentation: https://scikit-learn.org/
- NLTK & spaCy Documentation: https://www.nltk.org/, https://spacy.io/
- React & Vite Documentation: https://react.dev/, https://vitejs.dev/
- MongoDB Documentation: https://www.mongodb.com/docs/

## 42. Installation Guide
See [README.md](../README.md) for complete Windows PowerShell setup, MongoDB initialization, seeding, and execution commands.

## 43. Student User Manual
1. Sign in at `/login` (or register at `/register` if enabled).
2. Open **Examinations** to view assigned tests, read instructions, confirm rules, and start.
3. Answer questions (auto-saved automatically), use the Question Palette to navigate or mark for review, and click **Submit Exam**.
4. View published **Results**, download **PDF Scorecards**, inspect **Performance** charts, run **Adaptive Practice**, and submit **Feedback/Revaluation** requests.

## 44. Faculty User Manual
1. Sign in to the Faculty Portal.
2. Add questions in **Question Bank** or generate candidate questions from study material in **AI Question Generator**, then review and approve.
3. Create an examination in **Examinations**, publish it, and assign it to batches or enrolled students.
4. Open **Evaluations** to review AI-suggested descriptive marks, adjust/approve scores, finalize attempts, and publish results.

## 45. Admin User Manual
1. Sign in with the seeded Admin account.
2. Configure **Departments**, **Academic Years**, **Semesters**, **Courses**, **Subjects**, **Batches**, and **Enrollments**.
3. Create or bulk-import **Students** and **Faculty** accounts.
4. Monitor **AI Models**, **Audit Logs**, and **System Health**.

---

## Viva Preparation: 30 Project-Specific Questions & Answers

1. **Why did you choose a modular Flask monolith instead of microservices?**  
   A modular Flask monolith minimizes deployment complexity, avoids distributed transaction overhead, and keeps examination, evaluation, and AI workflows fast and maintainable.
2. **How does ExamAI generate questions without paid LLM APIs?**  
   It uses local NLP (sentence segmentation, TF-IDF keyword scoring, spaCy/regex entity extraction, and templates) to build source-grounded candidate questions.
3. **Why do AI-generated questions remain Drafts?**  
   To guarantee academic accuracy and prevent unreviewed machine-generated content from appearing in graded examinations.
4. **How does descriptive answer evaluation work?**  
   It combines TF-IDF cosine similarity (lexical similarity), required concept coverage, and rubric completeness into a provisional score with an explanation and flags.
5. **Why is TF-IDF cosine similarity called lexical similarity rather than semantic similarity?**  
   Because TF-IDF measures exact/lemmatized term overlap rather than deep neural embeddings; accurate terminology avoids overstating AI capabilities.
6. **How does the system detect keyword stuffing in descriptive answers?**  
   By checking token repetition ratios and unique-to-total token ratios, flagging answers that repeat keywords excessively.
7. **How are negation conflicts handled?**  
   Negation words (`not`, `never`, `no`, `n't`) are preserved during preprocessing; if negation presence differs between student and reference answers, a `negation_conflict` flag is raised and the suggested score is capped for faculty review.
8. **Why is human review mandatory for AI-graded descriptive answers?**  
   Consequential academic grades must remain accountable to faculty judgment, especially for paraphrased or nuanced answers.
9. **What algorithm predicts question difficulty and what features does it use?**  
   Scikit-learn `RandomForestClassifier` using 8 features: word count, average word length, question type, option count, marks, estimated time, technical keyword count, and sentence count.
10. **What happens if no labeled training dataset is available for the ML model?**  
    ExamAI transparently falls back to a rule-based heuristic and marks the ML model as unavailable rather than fabricating training data.
11. **How is the trained ML model stored and verified?**  
    Persisted locally with Joblib (`difficulty_model.joblib`) alongside `registry.json` containing a SHA256 checksum verified at startup.
12. **How is the examination timer protected against client-side tampering?**  
    The backend computes and stores `deadline` in UTC; every `GET /attempts/:id/time` and `PUT /answers/:qId` validates against server UTC time.
13. **What happens if a student refreshes the browser during an exam?**  
    `POST /examinations/:id/start` or `GET /attempts/:id` resumes the active `in_progress` attempt, restoring saved answers and the original server deadline.
14. **How does answer auto-save prevent stale overwrites?**  
    Debounced `PUT` requests include a monotonically increasing `revision` number; the backend ignores older revisions.
15. **How is duplicate examination submission prevented?**  
    `POST /attempts/:id/submit` is idempotent: if `status` is already `submitted`, it returns the existing submission receipt without re-evaluating or duplicating records.
16. **How are answer keys protected during an active examination?**  
    `_sanitize_snapshot_for_student` strips `correctAnswer`, `acceptedAnswers`, `referenceAnswer`, `rubric`, and `explanation` before returning questions to students.
17. **Why do examinations store `questionSnapshots`?**  
    So later edits to the question bank never retroactively alter an already-published examination's questions or marks.
18. **How are multiple-choice and numerical questions graded?**  
    Single/True-False use exact normalized match; Multiple-choice supports configurable partial credit; Numerical parses floats within configured `numericTolerance`.
19. **How is negative marking applied?**  
    Only when explicitly enabled on the examination, and never applied to unanswered questions.
20. **How does adaptive practice differ from formal examinations?**  
    Adaptive practice adjusts difficulty (`Easy`/`Medium`/`Hard`) based on the last two responses for learning; formal exams use fixed faculty-approved snapshots.
21. **How are personalized learning recommendations generated?**  
    Using explainable rules over topic-wise accuracy from published results, displaying the exact accuracy reason alongside each recommendation.
22. **How is examination integrity monitored without invading privacy?**  
    By logging only page visibility and network disconnect/reconnect events as review indicators—no webcam, biometrics, or automatic penalties.
23. **How is authentication secured?**  
    Passwords are hashed with Werkzeug; JWTs are issued with HttpOnly cookies + CSRF tokens (plus Bearer support) and revoked via a MongoDB TTL `revoked_tokens` collection.
24. **How is RBAC enforced?**  
    Every protected endpoint uses `@role_required(...)` and verifies `isActive` plus resource ownership (e.g., students can only access their own attempts and published results).
25. **How does ExamAI prevent CSV/Excel formula injection?**  
    `sanitize_spreadsheet_cell` prefixes user-controlled values starting with `=`, `+`, `-`, `@`, `\t`, or `\r` with a single quote `'`.
26. **What reporting libraries are used?**  
    ReportLab generates branded PDF scorecards; OpenPyXL generates `.xlsx` examination result workbooks; Python `csv` generates CSV exports.
27. **How are MongoDB queries optimized?**  
    Unique and compound indexes are created via `scripts/create_indexes.py`, and list endpoints use server-side pagination.
28. **How were backend tests run without a live MongoDB server?**  
    Using `pytest` with `mongomock`, exercising real Flask routes, JWT auth, RBAC, AI modules, and the full exam lifecycle.
29. **What happens if MongoDB is unavailable at runtime?**  
    `/api/v1/health` reports `status: "degraded"` with `database.connected: false`, and endpoints return structured JSON error responses without leaking stack traces.
30. **What are the main limitations and future improvements?**  
    English-only NLP and no OCR for scanned PDFs currently; future work includes multilingual NLP, OCR support, and institutional SSO.
