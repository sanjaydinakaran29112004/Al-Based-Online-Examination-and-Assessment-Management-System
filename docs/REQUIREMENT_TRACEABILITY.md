# Requirement Traceability Matrix – ExamAI

**Verification Date:** 2026-12-15  
**Statuses:** `PASS`, `FAIL`, `PARTIAL`, `MISSING`, `BLOCKED`, `NOT TESTED`

| Req ID | Module / Requirement | Implementation File(s) | Route / Endpoint | Collection | Test / Evidence | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **REQ-01** | Public Website (Landing, Features, How It Works, About, Privacy, Terms, FAQ) | `LandingPage.jsx`, `PublicInfoPages.jsx`, `PublicLayout.jsx` | `/`, `/features`, `/how-it-works`, `/about`, `/privacy`, `/terms` | — | Vitest `App.test.jsx` + `vite build` | **PASS** |
| **REQ-02** | Authentication & Authorization (JWT, Cookies/CSRF, RBAC, Revocation) | `auth_service.py`, `auth_routes.py`, `middleware/auth.py` | `/api/v1/auth/*` | `users`, `revoked_tokens` | Pytest `test_auth_and_rbac.py` (5/5 passed) | **PASS** |
| **REQ-03** | Admin, Faculty & Student Dashboards | `dashboard_routes.py`, `AdminDashboard.jsx`, `FacultyDashboard.jsx`, `StudentDashboard.jsx` | `/api/v1/dashboard/{admin,faculty,student}` | Multiple | Routes + UI build verified | **PASS** |
| **REQ-04** | User Management (Students, Faculty, Bulk Import) | `admin_user_routes.py`, `AdminUserPages.jsx` | `/api/v1/admin/{users,students,faculty}` | `users`, `students`, `faculty` | Pytest + UI build | **PASS** |
| **REQ-05** | Academic Management (Dept, AY, Sem, Course, Subject, Batch, Enrollment) | `academic_service.py`, `academic_routes.py`, `AdminAcademicPages.jsx` | `/api/v1/{departments,courses,subjects,batches,enrollments}` | `departments`, `courses`, `subjects`, `batches`, `enrollments` | Pytest + UI build | **PASS** |
| **REQ-06** | Question Bank (7 Types, Approval, Import/Export, Filters) | `question_service.py`, `question_routes.py`, `QuestionBank.jsx` | `/api/v1/questions/*` | `questions` | Pytest + UI build | **PASS** |
| **REQ-07** | AI Question Generation (NLP, TXT/PDF/DOCX, Draft Review) | `ai/preprocess.py`, `ai/question_generator.py`, `ai_routes.py` | `/api/v1/ai/questions/{generate,approve}` | `question_generation_jobs`, `questions` | Pytest `test_nlp_question_generation` | **PASS** |
| **REQ-08** | ML Question Difficulty Prediction (Genuine Dataset Training) | `ai/difficulty_predictor.py`, `ai/train_model.py`, `models/registry.json` | `/api/v1/ai/difficulty/predict` | `model_registry` | Unit-test training passes; genuine `difficulty_labeled.csv` absent | **BLOCKED** |
| **REQ-09** | Rule-Based Difficulty Fallback & Joblib Storage Architecture | `ai/difficulty_predictor.py`, `models/registry.json` | `/api/v1/ai/models` | — | Pytest `test_difficulty_fallback_and_ml_training` | **PASS** |
| **REQ-10** | Examination Creation, Snapshots, Scheduling & Assignment | `examination_service.py`, `examination_routes.py` | `/api/v1/examinations/*` | `examinations`, `exam_assignments` | Pytest `test_full_exam_evaluation_result_workflow` | **PASS** |
| **REQ-11** | Online Exam Interface, Server Timer, Auto-Save & Recovery | `attempt_service.py`, `attempt_routes.py`, `ExamInterface.jsx` | `/api/v1/attempts/*` | `exam_attempts`, `student_answers` | Pytest timer/recovery/submit tests | **PASS** |
| **REQ-12** | Objective Evaluation (MCQ, Multi-MCQ, T/F, Fill Blank, Numerical, Neg Marking) | `evaluation_service.py` | Internal + `/submit` | `evaluations` | Pytest `test_objective_evaluation_edge_cases` | **PASS** |
| **REQ-13** | AI Descriptive Evaluation (TF-IDF, Concept Coverage, Negation, Stuffing) | `ai/answer_evaluator.py`, `evaluation_service.py` | `/api/v1/ai/answers/evaluate` | `evaluations` | Pytest `test_descriptive_answer_evaluation_and_flags` | **PASS** |
| **REQ-14** | AI Grading Validation on Genuine Human-Graded Dataset | `ai/answer_evaluator.py` (`validate_scoring_against_human`) | `/api/v1/ai/answers/validate` | — | Validation formula passes; genuine human dataset absent | **BLOCKED** |
| **REQ-15** | Manual Evaluation Workspace & Faculty Ownership | `evaluation_routes.py`, `FacultyEvaluations.jsx` | `/api/v1/evaluations/*` | `evaluations`, `results` | Pytest + cross-faculty isolation test | **PASS** |
| **REQ-16** | Result Management (Publish, Revise, Student Isolation) | `result_routes.py`, `StudentResults.jsx` | `/api/v1/results/*` | `results` | Pytest | **PASS** |
| **REQ-17** | Performance Analytics & Recommendations | `analytics_routes.py`, `StudentPerformance.jsx` | `/api/v1/analytics/*`, `/recommendations` | `results`, `practice_sessions` | Implemented + UI build | **PASS** |
| **REQ-18** | Adaptive Practice Assessment | `ai/adaptive_assessment.py`, `practice_routes.py`, `AdaptivePractice.jsx` | `/api/v1/practice/*` | `practice_sessions` | Pytest `test_practice_workflow_and_revaluation_and_exports` | **PASS** |
| **REQ-19** | Integrity Monitoring, Notifications, Feedback & Revaluation | `attempt_routes.py`, `feedback_notification_routes.py` | `/events`, `/notifications/*`, `/feedback/*` | `examination_events`, `notifications`, `feedback` | Pytest revaluation + notifications | **PASS** |
| **REQ-20** | PDF, Excel & CSV Reports + Formula Injection Protection | `report_routes.py`, `utils/helpers.py` | `/api/v1/reports/*` | — | Pytest PDF, Excel, sanitization | **PASS** |
| **REQ-21** | Audit Logs, Settings & Health Monitoring | `audit_service.py`, `admin_system_routes.py`, `public_routes.py` | `/api/v1/admin/*`, `/api/v1/health` | `audit_logs`, `system_settings` | Pytest + Flask health probe | **PASS** |
| **REQ-22** | Live MongoDB (`mongod`) Connectivity & Seeding | `database.py`, `scripts/*.py` | — | All 28 collections | Seed script idempotency verified via `mongomock`; live `mongod` unavailable | **BLOCKED** |
| **REQ-23** | Live Browser Responsive Viewport Testing (360px–1920px) | All React pages | — | — | Not executed in interactive browser | **NOT TESTED** |
| **REQ-24** | Final-Year Academic Documentation & 30+ Viva Q&A | `docs/PROJECT_DOCUMENTATION.md`, `README.md` | — | — | Verified 45 sections + 30 Q&A | **PASS** |

### Completion Summary
- **Total Tracked Requirements:** 24
- **PASS:** 20 (83.3%)
- **BLOCKED (External DB / Genuine Datasets):** 3 (12.5%)
- **NOT TESTED (Interactive Browser Viewports):** 1 (4.2%)
- **FAIL / MISSING:** 0 (0.0%)
