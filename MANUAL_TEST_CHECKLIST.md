# Manual & Responsive Browser Test Checklist – ExamAI

Execute these manual checks in a browser after starting MongoDB, Flask (`http://localhost:5000`), and Vite (`http://localhost:5173`).

## 1. Public Website & Auth
- [ ] Visit `/` at 360px, 768px, 1440px: verify header, hero, capabilities, Tech Overview, FAQ, and footer render without horizontal overflow.
- [ ] Register a student at `/register` and log in at `/login`.
- [ ] Verify invalid password shows error toast/banner.

## 2. Admin Portal
- [ ] Log in as Admin (`admin@examai.edu`).
- [ ] Verify `/admin/dashboard` loads real counts and AI model status.
- [ ] Create a Department, Course, Semester, Subject, and Batch.
- [ ] Import students via CSV/XLSX on `/admin/students`.
- [ ] Check `/admin/ai-models`, `/admin/audit-logs`, and `/admin/system-health`.

## 3. Faculty Portal
- [ ] Log in as Faculty (`ananya.faculty@examai.edu`).
- [ ] On `/faculty/question-bank`, test Difficulty/Type filters, Create Question + AI Difficulty Suggestion, Duplicate, and Archive.
- [ ] On `/faculty/ai-question-generator`, paste material or upload `.txt`/`.pdf`/`.docx`, generate candidates, and approve to bank.
- [ ] Create, publish, and assign an examination on `/faculty/examinations`.
- [ ] Evaluate a submitted attempt on `/faculty/evaluations/:attemptId`, override marks, finalize, and publish results.

## 4. Student Portal & Examination Engine
- [ ] Log in as Student (`student1@examai.edu`).
- [ ] Open `/student/examinations`, read instructions, confirm checkbox, and start exam.
- [ ] Verify countdown timer, Question Palette status colors, Save & Next, Mark for Review, and Clear Answer.
- [ ] Refresh browser mid-exam and confirm saved answers and original server deadline are restored.
- [ ] Submit exam, view published result, download PDF scorecard, check `/student/performance` Recharts graphs, and run `/student/practice`.
