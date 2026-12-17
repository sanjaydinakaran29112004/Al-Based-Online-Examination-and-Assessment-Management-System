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
    { key: "code", label: "Code", render: (r) => <span className="font-mono text-xs font-semibold">{r.code}</span> },
    { key: "title", label: "Title", render: (r) => <span className="font-semibold">{r.title}</span> },
    { key: "examinationType", label: "Type" },
    { key: "duration", label: "Duration", render: (r) => `${r.duration}m` },
    { key: "totalMarks", label: "Marks" },
    { key: "status", label: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "actions",
      label: "Actions",
      render: (r) => (
        <Link to={`/faculty/examinations/${r.id}`} className="text-xs font-semibold text-[#2563EB] hover:underline">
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
          <Link to="/faculty/examinations/create" className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-semibold hover:bg-blue-700">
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
  const [subjects, setSubjects] = useState([]);
  const [questions, setQuestions] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [form, setForm] = useState({
    title: "", code: "", subjectId: "", examinationType: "Internal Assessment",
    duration: 30, passingMarks: 4, instructions: "Answer all questions carefully.",
    shuffleQuestions: false, shuffleOptions: false, negativeMarking: false,
  });

  useEffect(() => {
    api.get("/subjects?limit=50").then((res) => {
      const list = res.data.data || [];
      setSubjects(list);
      if (list.length) setForm((f) => ({ ...f, subjectId: list[0].id }));
    }).catch(() => {});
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

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const res = await api.post("/examinations", {
        ...form,
        duration: Number(form.duration),
        passingMarks: Number(form.passingMarks),
        questionIds: selectedIds,
        configuration: {
          shuffleQuestions: form.shuffleQuestions,
          shuffleOptions: form.shuffleOptions,
          negativeMarking: form.negativeMarking,
        },
      });
      showToast("Examination created!", "success");
      navigate(`/faculty/examinations/${res.data.data.id}`);
    } catch (err) {
      showToast(err.response?.data?.message || "Creation failed", "error");
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <PageHeader title="Create Examination" subtitle="Configure examination details and select approved questions." />
      <form onSubmit={handleSubmit} className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Examination Title</label>
            <input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="Mid-Term Assessment" className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Examination Code</label>
            <input required value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="CS701-MT-01" className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Subject</label>
            <select required value={form.subjectId} onChange={(e) => setForm({ ...form, subjectId: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg">
              {subjects.map((s) => <option key={s.id} value={s.id}>{s.name} ({s.code})</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Type</label>
            <select value={form.examinationType} onChange={(e) => setForm({ ...form, examinationType: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg">
              <option>Internal Assessment</option>
              <option>Unit Test</option>
              <option>Quiz</option>
              <option>Mid-Term Examination</option>
              <option>Semester Examination</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Duration (minutes)</label>
            <input type="number" min="1" value={form.duration} onChange={(e) => setForm({ ...form, duration: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Passing Marks</label>
            <input type="number" min="0" step="0.5" value={form.passingMarks} onChange={(e) => setForm({ ...form, passingMarks: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
          </div>
        </div>

        <div className="flex flex-wrap gap-6 text-sm pt-2">
          <label className="flex items-center gap-2"><input type="checkbox" checked={form.shuffleQuestions} onChange={(e) => setForm({ ...form, shuffleQuestions: e.target.checked })} /> Shuffle Questions</label>
          <label className="flex items-center gap-2"><input type="checkbox" checked={form.shuffleOptions} onChange={(e) => setForm({ ...form, shuffleOptions: e.target.checked })} /> Shuffle Options</label>
          <label className="flex items-center gap-2"><input type="checkbox" checked={form.negativeMarking} onChange={(e) => setForm({ ...form, negativeMarking: e.target.checked })} /> Negative Marking</label>
        </div>

        <div>
          <label className="block text-xs font-semibold mb-2">Select Approved Questions ({selectedIds.length} selected)</label>
          <div className="max-h-64 overflow-y-auto border border-[#E2E8F0] rounded-lg divide-y divide-[#E2E8F0]">
            {questions.length === 0 ? <p className="p-4 text-xs text-[#64748B]">No approved questions for this subject.</p> : questions.map((q) => (
              <label key={q.id} className="flex items-start gap-3 p-3 hover:bg-slate-50 cursor-pointer text-sm">
                <input type="checkbox" checked={selectedIds.includes(q.id)} onChange={() => toggleQ(q.id)} className="mt-1" />
                <div className="flex-1">
                  <p className="font-medium text-[#0F172A]">{q.questionText}</p>
                  <p className="text-xs text-[#64748B]">{q.questionType} • {q.difficulty} • {q.marks} marks</p>
                </div>
              </label>
            ))}
          </div>
        </div>

        <div className="flex justify-end gap-3">
          <button type="button" onClick={() => navigate("/faculty/examinations")} className="px-4 py-2 rounded-lg border border-[#E2E8F0] text-sm">Cancel</button>
          <button type="submit" className="px-5 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-semibold">Create Examination</button>
        </div>
      </form>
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
      showToast(err.response?.data?.message || "Result publication failed", "error");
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
              <button onClick={handlePublish} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-semibold">
                <Send className="w-4 h-4" /> Publish Exam
              </button>
            )}
            <button onClick={handlePublishResults} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#16A34A] text-white text-sm font-semibold">
              <Award className="w-4 h-4" /> Publish Results
            </button>
          </div>
        }
      />

      <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold">Assign to Batch / Enrolled Students</h2>
          <StatusBadge status={exam.status} />
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <select value={selectedBatch} onChange={(e) => setSelectedBatch(e.target.value)} className="px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg">
            <option value="">All Subject-Enrolled Students</option>
            {batches.map((b) => <option key={b.id} value={b.id}>{b.name} (Sec {b.section})</option>)}
          </select>
          <button onClick={handleAssign} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#0F172A] text-white text-sm font-semibold">
            <Users className="w-4 h-4" /> Assign Students
          </button>
        </div>
      </div>

      <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm">
        <h2 className="text-base font-bold mb-3">Immutable Question Snapshots ({exam.questionSnapshots?.length || 0})</h2>
        <div className="space-y-3">
          {(exam.questionSnapshots || []).map((q, i) => (
            <div key={q.questionId} className="p-3 rounded-lg border border-[#E2E8F0] text-sm">
              <p className="font-semibold">Q{i + 1}. {q.questionText}</p>
              <p className="text-xs text-[#64748B] mt-1">{q.questionType} • {q.topic} • {q.marks} marks</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
