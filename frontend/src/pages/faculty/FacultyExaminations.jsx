import React, { useEffect, useState, useCallback } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Plus, Send, Users, Award } from "lucide-react";
import api from "../../services/api";
import { useToast } from "../../context/ToastContext";
import PageHeader from "../../components/common/PageHeader";
import DataTable from "../../components/common/DataTable";
import StatusBadge from "../../components/common/StatusBadge";

export function FacultyExaminations() {
  const [exams, setExams] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");

  const load = useCallback(() => {
    setLoading(true);
    api.get(`/examinations?search=${encodeURIComponent(search)}`)
      .then((res) => setExams(res.data.data || []))
      .catch(() => setExams([]))
      .finally(() => setLoading(false));
  }, [search]);

  useEffect(() => { load(); }, [load]);

  const columns = [
    { key: "code", label: "Code", render: (r) => <span className="font-mono text-xs font-semibold text-[#0F766E]">{r.code}</span> },
    { key: "title", label: "Title", render: (r) => <span className="font-semibold text-[#172B36]">{r.title}</span> },
    { key: "examinationType", label: "Type" },
    { key: "duration", label: "Duration", render: (r) => `${r.duration}m` },
    { key: "totalMarks", label: "Marks" },
    { key: "status", label: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "actions",
      label: "Actions",
      render: (r) => (
        <Link to={`/faculty/examinations/${r.id}`} className="text-xs font-semibold text-[#0F766E] hover:underline">
          Manage
        </Link>
      ),
    },
  ];

  return (
    <div>
      <PageHeader
        title="Examinations"
        subtitle="Create, schedule, publish, and assign examinations."
        actions={
          <Link to="/faculty/examinations/create" className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] shadow-sm">
            <Plus className="w-4 h-4" /> Create Examination
          </Link>
        }
      />
      <DataTable columns={columns} data={exams} loading={loading} searchValue={search} onSearchChange={setSearch} />
    </div>
  );
}

export function CreateExamination() {
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [step, setStep] = useState(1);
  const [departments, setDepartments] = useState([]);
  const [academicYears, setAcademicYears] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [batches, setBatches] = useState([]);
  const [questions, setQuestions] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [selectedBatch, setSelectedBatch] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const [form, setForm] = useState({
    title: "", code: "", description: "", subjectId: "", departmentId: "", academicYearId: "",
    year: "Third Year", semesterNumber: "5", section: "A", difficulty: "Medium",
    examinationType: "Internal Assessment",
    duration: 30, passingMarks: 20, startTime: "", endTime: "",
    instructions: "Answer all questions carefully.",
    shuffleQuestions: true, shuffleOptions: true, negativeMarking: false, maximumAttempts: 1,
    autoSave: true, autoSubmit: true, allowQuestionNavigation: true,
    monitoringEnabled: true, resultReleasePolicy: "manual_publish",
    aiEvaluationEnabled: true, facultyReviewRequired: true,
  });

  useEffect(() => {
    Promise.all([
      api.get("/subjects?limit=100&assignedOnly=true"),
      api.get("/departments?limit=100"),
      api.get("/academic-years?limit=100"),
      api.get("/batches?limit=100"),
    ])
      .then(([subRes, deptRes, ayRes, batchRes]) => {
        const subList = subRes.data.data || [];
        const deptList = deptRes.data.data || [];
        const ayList = ayRes.data.data || [];
        const batchList = batchRes.data.data || [];
        setSubjects(subList);
        setDepartments(deptList);
        setAcademicYears(ayList);
        setBatches(batchList);
        if (subList.length) {
          const first = subList[0];
          const matchedBatch = batchList.find((b) => (b.subjectIds || []).includes(first.id) || b.departmentId === first.departmentId);
          const matchedAy = ayList.find((y) => y.id === matchedBatch?.academicYearId || y.departmentId === first.departmentId) || ayList[0];
          setForm((f) => ({
            ...f,
            subjectId: first.id,
            departmentId: first.departmentId || "",
            semesterNumber: first.semesterNumber ? String(first.semesterNumber) : (matchedBatch?.semesterNumber ? String(matchedBatch.semesterNumber) : ""),
            academicYearId: matchedAy?.id || "",
            section: matchedBatch?.section || "A",
          }));
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!form.subjectId) return;
    api.get(`/questions?subjectId=${form.subjectId}&reviewStatus=Approved&limit=100`)
      .then((res) => setQuestions(res.data.data || []))
      .catch(() => setQuestions([]));
  }, [form.subjectId]);

  const toggleQ = (id) => {
    setSelectedIds((prev) => prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]);
  };

  const selectedTotalMarks = questions
    .filter((q) => selectedIds.includes(q.id))
    .reduce((acc, q) => acc + Number(q.marks || 0), 0);

  const handleFinish = async (publishNow) => {
    setSubmitting(true);
    try {
      const res = await api.post("/examinations", {
        ...form,
        departmentId: form.departmentId || null,
        academicYearId: form.academicYearId || null,
        semesterNumber: form.semesterNumber ? Number(form.semesterNumber) : null,
        duration: Number(form.duration),
        passingMarks: Number(form.passingMarks),
        startTime: form.startTime ? new Date(form.startTime).toISOString() : null,
        endTime: form.endTime ? new Date(form.endTime).toISOString() : null,
        questionIds: selectedIds,
        configuration: {
          shuffleQuestions: form.shuffleQuestions,
          shuffleOptions: form.shuffleOptions,
          negativeMarking: form.negativeMarking,
          maximumAttempts: Number(form.maximumAttempts),
          autoSave: form.autoSave,
          autoSubmit: form.autoSubmit,
          allowQuestionNavigation: form.allowQuestionNavigation,
          monitoringEnabled: form.monitoringEnabled,
          resultReleasePolicy: form.resultReleasePolicy,
          aiEvaluationEnabled: form.aiEvaluationEnabled,
          facultyReviewRequired: form.facultyReviewRequired,
        },
      });
      const examId = res.data.data.id;
      if (publishNow) {
        await api.post(`/examinations/${examId}/publish`);
        if (selectedBatch || form.subjectId) {
          await api.post(`/examinations/${examId}/assign`, {
            batchIds: selectedBatch ? [selectedBatch] : [],
            subjectId: form.subjectId,
          }).catch(() => {});
        }
      }
      showToast(publishNow ? "Examination published & assigned!" : "Examination saved as Draft!", "success");
      navigate(`/faculty/examinations/${examId}`);
    } catch (err) {
      showToast(err.response?.data?.message || "Creation failed", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const steps = [
    { num: 1, label: "Basic Details" },
    { num: 2, label: "Configuration" },
    { num: 3, label: "Questions" },
    { num: 4, label: "Assignment" },
    { num: 5, label: "Review & Publish" },
  ];

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <PageHeader title="Create Examination" subtitle="5-step guided examination creation and scheduling wizard." />

      <div className="ui-card p-3 flex flex-wrap gap-2">
        {steps.map((s) => (
          <button
            key={s.num}
            type="button"
            onClick={() => setStep(s.num)}
            className={`px-3.5 py-2 rounded-md text-xs font-bold transition-colors ${
              step === s.num ? "bg-[#0F766E] text-white" : "text-[#64748B] hover:bg-[#F4F7F9]"
            }`}
          >
            {s.num}. {s.label}
          </button>
        ))}
      </div>

      <div className="ui-card p-6 space-y-5">
        {step === 1 && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div>
              <label className="ui-label">Examination Title</label>
              <input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="AI & ML - Internal Assessment I" className="ui-input" />
            </div>
            <div>
              <label className="ui-label">Examination Code</label>
              <input required value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="AIML-IA-001" className="ui-input" />
            </div>
            <div>
              <label className="ui-label">Assigned Subject</label>
              <select
                required
                value={form.subjectId}
                onChange={(e) => {
                  const sid = e.target.value;
                  const subj = subjects.find((s) => s.id === sid);
                  const matchedBatch = batches.find((b) => (b.subjectIds || []).includes(sid) || b.departmentId === subj?.departmentId);
                  const matchedAy = academicYears.find((y) => y.id === matchedBatch?.academicYearId || y.departmentId === subj?.departmentId) || academicYears[0];
                  setForm({
                    ...form,
                    subjectId: sid,
                    departmentId: subj?.departmentId || "",
                    semesterNumber: subj?.semesterNumber ? String(subj.semesterNumber) : (matchedBatch?.semesterNumber ? String(matchedBatch.semesterNumber) : ""),
                    academicYearId: matchedAy?.id || "",
                    section: matchedBatch?.section || "A",
                  });
                }}
                className="ui-input"
              >
                {subjects.length === 0 ? (
                  <option value="">No subjects assigned to you</option>
                ) : (
                  subjects.map((s) => <option key={s.id} value={s.id}>{s.name} ({s.code})</option>)
                )}
              </select>
            </div>
            <div>
              <label className="ui-label">Examination Type</label>
              <select value={form.examinationType} onChange={(e) => setForm({ ...form, examinationType: e.target.value })} className="ui-input">
                <option>Internal Assessment</option>
                <option>Unit Test</option>
                <option>Quiz</option>
                <option>Mid-Term Examination</option>
                <option>Semester Examination</option>
              </select>
            </div>
            <div>
              <label className="ui-label">Difficulty</label>
              <select value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })} className="ui-input">
                <option>Easy</option>
                <option>Medium</option>
                <option>Hard</option>
              </select>
            </div>
            <div className="sm:col-span-2">
              <label className="ui-label">Description</label>
              <input value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Assessment covering machine learning fundamentals, NLP and deep learning concepts." className="ui-input" />
            </div>
            <div className="sm:col-span-2 lg:col-span-3">
              <label className="ui-label">Instructions</label>
              <textarea rows={3} value={form.instructions} onChange={(e) => setForm({ ...form, instructions: e.target.value })} className="ui-input" />
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              <div>
                <label className="ui-label">Start Date & Time (Optional)</label>
                <input type="datetime-local" value={form.startTime} onChange={(e) => setForm({ ...form, startTime: e.target.value })} className="ui-input" />
              </div>
              <div>
                <label className="ui-label">End Date & Time (Optional)</label>
                <input type="datetime-local" value={form.endTime} onChange={(e) => setForm({ ...form, endTime: e.target.value })} className="ui-input" />
              </div>
              <div>
                <label className="ui-label">Duration (minutes)</label>
                <input type="number" min="1" value={form.duration} onChange={(e) => setForm({ ...form, duration: e.target.value })} className="ui-input" />
              </div>
              <div>
                <label className="ui-label">Passing Marks</label>
                <input type="number" min="0" step="0.5" value={form.passingMarks} onChange={(e) => setForm({ ...form, passingMarks: e.target.value })} className="ui-input" />
              </div>
              <div>
                <label className="ui-label">Maximum Attempts</label>
                <input type="number" min="1" max="5" value={form.maximumAttempts} onChange={(e) => setForm({ ...form, maximumAttempts: e.target.value })} className="ui-input" />
              </div>
              <div>
                <label className="ui-label">Result Publication</label>
                <select value={form.resultReleasePolicy} onChange={(e) => setForm({ ...form, resultReleasePolicy: e.target.value })} className="ui-input">
                  <option value="manual_publish">Manual</option>
                  <option value="immediate">Immediate</option>
                </select>
              </div>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-sm pt-2">
              <label className="flex items-center gap-2"><input type="checkbox" checked={form.shuffleQuestions} onChange={(e) => setForm({ ...form, shuffleQuestions: e.target.checked })} className="rounded text-[#0F766E]" /> Shuffle Questions</label>
              <label className="flex items-center gap-2"><input type="checkbox" checked={form.shuffleOptions} onChange={(e) => setForm({ ...form, shuffleOptions: e.target.checked })} className="rounded text-[#0F766E]" /> Shuffle Options</label>
              <label className="flex items-center gap-2"><input type="checkbox" checked={form.negativeMarking} onChange={(e) => setForm({ ...form, negativeMarking: e.target.checked })} className="rounded text-[#0F766E]" /> Negative Marking</label>
              <label className="flex items-center gap-2"><input type="checkbox" checked={form.autoSave} onChange={(e) => setForm({ ...form, autoSave: e.target.checked })} className="rounded text-[#0F766E]" /> Auto Save</label>
              <label className="flex items-center gap-2"><input type="checkbox" checked={form.autoSubmit} onChange={(e) => setForm({ ...form, autoSubmit: e.target.checked })} className="rounded text-[#0F766E]" /> Auto Submit</label>
              <label className="flex items-center gap-2"><input type="checkbox" checked={form.allowQuestionNavigation} onChange={(e) => setForm({ ...form, allowQuestionNavigation: e.target.checked })} className="rounded text-[#0F766E]" /> Allow Navigation</label>
              <label className="flex items-center gap-2"><input type="checkbox" checked={form.monitoringEnabled} onChange={(e) => setForm({ ...form, monitoringEnabled: e.target.checked })} className="rounded text-[#0F766E]" /> Exam Monitoring</label>
              <label className="flex items-center gap-2"><input type="checkbox" checked={form.aiEvaluationEnabled} onChange={(e) => setForm({ ...form, aiEvaluationEnabled: e.target.checked })} className="rounded text-[#0F766E]" /> AI Evaluation</label>
              <label className="flex items-center gap-2"><input type="checkbox" checked={form.facultyReviewRequired} onChange={(e) => setForm({ ...form, facultyReviewRequired: e.target.checked })} className="rounded text-[#0F766E]" /> Faculty Review Required</label>
            </div>
          </div>
        )}

        {step === 3 && (
          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="ui-label mb-0">Select Approved Questions ({selectedIds.length} selected • {selectedTotalMarks} marks)</label>
              <Link to="/faculty/ai-question-generator" className="text-xs font-semibold text-[#0891B2] hover:underline">
                Generate More with AI →
              </Link>
            </div>
            <div className="max-h-72 overflow-y-auto border border-[#DCE4E8] rounded-md divide-y divide-[#DCE4E8]">
              {questions.length === 0 ? (
                <div className="p-5 text-xs text-[#64748B] space-y-2">
                  <p className="font-semibold text-[#172B36]">No approved questions found for this subject.</p>
                  <p>
                    If you generated questions using the AI Question Generator, open{" "}
                    <Link to="/faculty/ai-question-generator" className="text-[#0F766E] font-semibold hover:underline">
                      AI Question Generator
                    </Link>{" "}
                    and click <strong>Approve &amp; Save All to Bank</strong> first.
                  </p>
                </div>
              ) : questions.map((q) => (
                <label key={q.id} className="flex items-start gap-3 p-3.5 hover:bg-[#F4F7F9]/60 cursor-pointer text-sm">
                  <input type="checkbox" checked={selectedIds.includes(q.id)} onChange={() => toggleQ(q.id)} className="mt-1 rounded text-[#0F766E]" />
                  <div className="flex-1">
                    <p className="font-medium text-[#172B36]">{q.questionText}</p>
                    <p className="text-xs text-[#64748B]">{q.questionType} • {q.difficulty} • {q.marks} marks</p>
                  </div>
                </label>
              ))}
            </div>
          </div>
        )}

        {step === 4 && (
          <div className="space-y-3">
            <label className="ui-label">Assign Batch / Enrolled Students</label>
            <select value={selectedBatch} onChange={(e) => setSelectedBatch(e.target.value)} className="ui-input">
              <option value="">All Students Enrolled in Selected Subject</option>
              {batches.map((b) => <option key={b.id} value={b.id}>{b.name} (Section {b.section})</option>)}
            </select>
            <p className="text-xs text-[#64748B]">You can also refine student assignments after creation.</p>
          </div>
        )}

        {step === 5 && (() => {
          const subjObj = subjects.find((s) => s.id === form.subjectId);
          const deptObj = departments.find((d) => d.id === form.departmentId);
          return (
            <div className="space-y-4 text-sm">
              <h3 className="font-bold text-[#0F766E]">Examination Preview</h3>
              <div className="p-5 rounded-lg bg-[#F4F7F9] border border-[#DCE4E8] space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="inline-block px-2 py-0.5 rounded bg-white border border-[#DCE4E8] text-xs font-semibold text-[#64748B] mr-2">Draft</span>
                    <span className="font-mono text-xs font-semibold text-[#0F766E]">{form.code || "—"}</span>
                    <h4 className="text-lg font-bold text-[#172B36] mt-1">{form.title || "Untitled Examination"}</h4>
                    <p className="text-xs text-[#64748B]">
                      {subjObj?.name || "Subject"} · {deptObj?.code || "Dept"} · Semester {form.semesterNumber || "—"}
                    </p>
                  </div>
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2 border-t border-[#DCE4E8]">
                  <div><p className="text-xs text-[#64748B]">Total Marks</p><p className="font-bold text-[#172B36]">{selectedTotalMarks}</p></div>
                  <div><p className="text-xs text-[#64748B]">Passing Marks</p><p className="font-bold text-[#172B36]">{form.passingMarks}</p></div>
                  <div><p className="text-xs text-[#64748B]">Questions</p><p className="font-bold text-[#172B36]">{selectedIds.length}</p></div>
                  <div><p className="text-xs text-[#64748B]">Duration</p><p className="font-bold text-[#172B36]">{form.duration} min</p></div>
                </div>
                <div className="flex flex-wrap gap-3 text-xs text-[#172B36] pt-2 border-t border-[#DCE4E8]">
                  {form.startTime && <span>Start: {new Date(form.startTime).toLocaleString()}</span>}
                  {form.endTime && <span>End: {new Date(form.endTime).toLocaleString()}</span>}
                  {form.aiEvaluationEnabled && <span className="px-2 py-0.5 rounded bg-white border border-[#DCE4E8]">AI-Assisted Evaluation</span>}
                  {form.facultyReviewRequired && <span className="px-2 py-0.5 rounded bg-white border border-[#DCE4E8]">Faculty Approval Required</span>}
                </div>
              </div>
            </div>
          );
        })()}

        <div className="flex justify-between pt-4 border-t border-[#DCE4E8]">
          <button
            type="button"
            onClick={() => (step > 1 ? setStep(step - 1) : navigate("/faculty/examinations"))}
            className="px-4 py-2 rounded-md border border-[#DCE4E8] text-sm font-semibold text-[#172B36]"
          >
            {step > 1 ? "Previous Step" : "Cancel"}
          </button>

          {step < 5 ? (
            <button
              type="button"
              onClick={() => setStep(step + 1)}
              className="px-5 py-2 rounded-md bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E]"
            >
              Next Step
            </button>
          ) : (
            <div className="flex gap-2.5">
              <button
                type="button"
                disabled={submitting}
                onClick={() => handleFinish(false)}
                className="px-4 py-2 rounded-md border border-[#DCE4E8] text-sm font-semibold text-[#172B36]"
              >
                Save as Draft
              </button>
              <button
                type="button"
                disabled={submitting || selectedIds.length === 0}
                onClick={() => handleFinish(true)}
                className="px-5 py-2 rounded-md bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] disabled:opacity-50"
              >
                {submitting ? "Publishing..." : "Publish & Assign"}
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export function FacultyExaminationDetail() {
  const { id } = useParams();
  const { showToast } = useToast();
  const [exam, setExam] = useState(null);
  const [batches, setBatches] = useState([]);
  const [selectedBatch, setSelectedBatch] = useState("");

  const load = useCallback(() => {
    api.get(`/examinations/${id}`).then((res) => setExam(res.data.data)).catch(() => {});
  }, [id]);

  useEffect(() => {
    load();
    api.get("/batches?limit=50").then((res) => {
      const list = res.data.data || [];
      setBatches(list);
      if (list.length) setSelectedBatch(list[0].id);
    }).catch(() => {});
  }, [load]);

  const handlePublish = async () => {
    try {
      await api.post(`/examinations/${id}/publish`);
      showToast("Examination published!", "success");
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Publish failed", "error");
    }
  };

  const handleAssign = async () => {
    try {
      const res = await api.post(`/examinations/${id}/assign`, { batchIds: selectedBatch ? [selectedBatch] : [], subjectId: exam?.subjectId });
      showToast(`Assigned to ${res.data.data.assignedCount} students`, "success");
    } catch (err) {
      showToast(err.response?.data?.message || "Assignment failed", "error");
    }
  };

  const handlePublishResults = async () => {
    try {
      const res = await api.post(`/examinations/${id}/results/publish`);
      showToast(`Published ${res.data.data.publishedCount} results`, "success");
      load();
    } catch (err) {
      const msg = err.response?.data?.message || "Result publication failed";
      showToast(msg.includes("No finalized results") ? "No student submissions/evaluations finalized yet. Complete Evaluations first before publishing results." : msg, "error");
    }
  };

  if (!exam) return <div className="p-8 text-sm text-[#64748B]">Loading examination...</div>;

  return (
    <div className="space-y-6">
      <PageHeader
        title={exam.title}
        subtitle={`Code: ${exam.code} • Duration: ${exam.duration} mins • Total Marks: ${exam.totalMarks}`}
        actions={
          <div className="flex flex-wrap gap-2">
            {exam.status === "Draft" && (
              <button onClick={handlePublish} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#0F766E] text-white text-sm font-semibold">
                <Send className="w-4 h-4" /> Publish Exam
              </button>
            )}
            <button onClick={handlePublishResults} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#0891B2] text-white text-sm font-semibold">
              <Award className="w-4 h-4" /> Publish Results
            </button>
          </div>
        }
      />

      <div className="ui-card p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-[#172B36]">Assign to Batch / Enrolled Students</h2>
          <StatusBadge status={exam.status} />
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <select value={selectedBatch} onChange={(e) => setSelectedBatch(e.target.value)} className="px-3.5 py-2 text-sm border border-[#DCE4E8] rounded-lg bg-white">
            <option value="">All Subject-Enrolled Students</option>
            {batches.map((b) => <option key={b.id} value={b.id}>{b.name} (Sec {b.section})</option>)}
          </select>
          <button onClick={handleAssign} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#172B36] text-white text-sm font-semibold">
            <Users className="w-4 h-4" /> Assign Students
          </button>
        </div>
      </div>

      <div className="ui-card p-6">
        <h2 className="text-base font-bold text-[#172B36] mb-3">Immutable Question Snapshots ({exam.questionSnapshots?.length || 0})</h2>
        <div className="space-y-3">
          {(exam.questionSnapshots || []).map((q, i) => (
            <div key={q.questionId} className="p-4 rounded-xl border border-[#DCE4E8] bg-[#F4F7F9]/50 text-sm">
              <p className="font-semibold text-[#172B36]">Q{i + 1}. {q.questionText}</p>
              <p className="text-xs text-[#64748B] mt-1">{q.questionType} • {q.topic} • {q.marks} marks</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
