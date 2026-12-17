import React, { useEffect, useState, useCallback } from "react";
import { Plus, Check, Download, Sparkles, Upload, Copy, Archive } from "lucide-react";
import api from "../../services/api";
import { useToast } from "../../context/ToastContext";
import PageHeader from "../../components/common/PageHeader";
import DataTable from "../../components/common/DataTable";
import StatusBadge from "../../components/common/StatusBadge";

export default function QuestionBank() {
  const { showToast } = useToast();
  const [questions, setQuestions] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [difficultyFilter, setDifficultyFilter] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [page, setPage] = useState(1);
  const [meta, setMeta] = useState(null);
  const [showModal, setShowModal] = useState(false);

  const [form, setForm] = useState({
    subjectId: "", topic: "General", questionType: "single_mcq",
    questionText: "", optionsText: "Option A|Option B|Option C|Option D",
    correctAnswer: "", referenceAnswer: "", rubricText: "",
    difficulty: "Medium", marks: 1, reviewStatus: "Approved",
  });
  const [prediction, setPrediction] = useState(null);

  const loadQuestions = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({ page, search });
      if (difficultyFilter) params.set("difficulty", difficultyFilter);
      if (typeFilter) params.set("questionType", typeFilter);
      const res = await api.get(`/questions?${params.toString()}`);
      setQuestions(res.data.data || []);
      setMeta(res.data.meta);
    } catch {
      setQuestions([]);
    } finally {
      setLoading(false);
    }
  }, [page, search, difficultyFilter, typeFilter]);

  useEffect(() => {
    loadQuestions();
  }, [loadQuestions]);

  useEffect(() => {
    api.get("/subjects?limit=50").then((res) => {
      const list = res.data.data || [];
      setSubjects(list);
      if (list.length && !form.subjectId) setForm((f) => ({ ...f, subjectId: list[0].id }));
    }).catch(() => {});
  }, []);

  const handlePredictDifficulty = async () => {
    if (!form.questionText) return;
    try {
      const res = await api.post("/ai/difficulty/predict", {
        questionText: form.questionText,
        questionType: form.questionType,
        marks: form.marks,
        options: form.optionsText.split("|").filter(Boolean),
      });
      const d = res.data.data;
      setPrediction(d);
      setForm((f) => ({ ...f, difficulty: d.suggestedDifficulty }));
    } catch {
      showToast("Difficulty prediction unavailable", "error");
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      const options = ["single_mcq", "multiple_mcq"].includes(form.questionType)
        ? form.optionsText.split("|").map((s) => s.trim()).filter(Boolean)
        : form.questionType === "true_false" ? ["True", "False"] : [];
      const rubric = form.rubricText ? form.rubricText.split(",").map((s) => s.trim()).filter(Boolean) : [];
      await api.post("/questions", {
        ...form,
        options,
        rubric,
        marks: Number(form.marks),
      });
      showToast("Question added to bank", "success");
      setShowModal(false);
      loadQuestions();
    } catch (err) {
      showToast(err.response?.data?.message || "Failed to create question", "error");
    }
  };

  const handleApprove = async (id) => {
    await api.post(`/questions/${id}/approve`);
    showToast("Question approved", "success");
    loadQuestions();
  };

  const handleExport = async () => {
    const res = await api.get("/questions/export", { responseType: "blob" });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement("a");
    a.href = url;
    a.download = "examai_questions.csv";
    a.click();
  };

  const handleImport = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    if (form.subjectId) fd.append("subjectId", form.subjectId);
    try {
      const res = await api.post("/questions/import", fd, { headers: { "Content-Type": "multipart/form-data" } });
      showToast(`Imported ${res.data.data.created} questions`, "success");
      loadQuestions();
    } catch (err) {
      showToast(err.response?.data?.message || "Import failed", "error");
    }
  };

  const handleDuplicate = async (q) => {
    try {
      await api.post("/questions", {
        subjectId: q.subjectId,
        topic: q.topic,
        questionType: q.questionType,
        questionText: `${q.questionText} (Copy)`,
        options: q.options || [],
        correctAnswer: q.correctAnswer,
        referenceAnswer: q.referenceAnswer,
        rubric: q.rubric || [],
        difficulty: q.difficulty,
        marks: q.marks,
        reviewStatus: "Draft",
      });
      showToast("Question duplicated as Draft", "success");
      loadQuestions();
    } catch {
      showToast("Duplicate failed", "error");
    }
  };

  const handleArchive = async (id) => {
    await api.delete(`/questions/${id}`);
    showToast("Question archived", "success");
    loadQuestions();
  };

  const columns = [
    { key: "questionText", label: "Question", render: (r) => <span className="line-clamp-2 max-w-md">{r.questionText}</span> },
    { key: "topic", label: "Topic" },
    { key: "questionType", label: "Type", render: (r) => <span className="text-xs font-mono">{r.questionType}</span> },
    { key: "difficulty", label: "Difficulty", render: (r) => <StatusBadge status={r.difficulty} /> },
    { key: "marks", label: "Marks" },
    { key: "reviewStatus", label: "Status", render: (r) => <StatusBadge status={r.reviewStatus} /> },
    {
      key: "actions",
      label: "Actions",
      render: (r) => (
        <div className="flex items-center gap-2.5">
          {r.reviewStatus !== "Approved" && (
            <button onClick={() => handleApprove(r.id)} className="inline-flex items-center gap-1 text-xs font-semibold text-[#16A34A] hover:underline">
              <Check className="w-3.5 h-3.5" /> Approve
            </button>
          )}
          <button onClick={() => handleDuplicate(r)} title="Duplicate" className="text-xs text-[#2563EB] hover:underline inline-flex items-center gap-1">
            <Copy className="w-3.5 h-3.5" />
          </button>
          <button onClick={() => handleArchive(r.id)} title="Archive" className="text-xs text-[#DC2626] hover:underline inline-flex items-center gap-1">
            <Archive className="w-3.5 h-3.5" />
          </button>
        </div>
      ),
    },
  ];

  return (
    <div>
      <PageHeader
        title="Question Bank"
        subtitle="Manage approved and draft questions across all 7 supported question types."
        actions={
          <>
            <label className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-[#E2E8F0] bg-white text-sm font-medium cursor-pointer">
              <Upload className="w-4 h-4" /> Import CSV/XLSX
              <input type="file" accept=".csv,.xlsx" onChange={handleImport} className="hidden" />
            </label>
            <button onClick={handleExport} className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-[#E2E8F0] bg-white text-sm font-medium">
              <Download className="w-4 h-4" /> Export CSV
            </button>
            <button onClick={() => setShowModal(true)} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-semibold hover:bg-blue-700">
              <Plus className="w-4 h-4" /> Add Question
            </button>
          </>
        }
      />

      <div className="mb-4 flex flex-wrap gap-3">
        <select value={difficultyFilter} onChange={(e) => { setDifficultyFilter(e.target.value); setPage(1); }} className="px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg bg-white">
          <option value="">All Difficulties</option>
          <option value="Easy">Easy</option>
          <option value="Medium">Medium</option>
          <option value="Hard">Hard</option>
        </select>
        <select value={typeFilter} onChange={(e) => { setTypeFilter(e.target.value); setPage(1); }} className="px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg bg-white">
          <option value="">All Question Types</option>
          <option value="single_mcq">Single-choice MCQ</option>
          <option value="multiple_mcq">Multiple-choice MCQ</option>
          <option value="true_false">True or False</option>
          <option value="fill_blank">Fill in the Blanks</option>
          <option value="short_answer">Short Answer</option>
          <option value="descriptive">Descriptive Answer</option>
          <option value="numerical">Numerical Answer</option>
        </select>
      </div>

      <DataTable
        columns={columns}
        data={questions}
        loading={loading}
        searchValue={search}
        onSearchChange={(v) => { setSearch(v); setPage(1); }}
        searchPlaceholder="Search questions or topics..."
        pagination={meta}
        onPageChange={setPage}
      />

      {showModal && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4 overflow-y-auto">
          <form onSubmit={handleCreate} className="bg-white rounded-xl max-w-2xl w-full p-6 shadow-xl space-y-4 my-8">
            <h3 className="text-lg font-bold">Create New Question</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold mb-1">Subject</label>
                <select required value={form.subjectId} onChange={(e) => setForm({ ...form, subjectId: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg">
                  {subjects.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Question Type</label>
                <select value={form.questionType} onChange={(e) => setForm({ ...form, questionType: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg">
                  <option value="single_mcq">Single-choice MCQ</option>
                  <option value="multiple_mcq">Multiple-choice MCQ</option>
                  <option value="true_false">True or False</option>
                  <option value="fill_blank">Fill in the Blanks</option>
                  <option value="short_answer">Short Answer</option>
                  <option value="descriptive">Descriptive Answer</option>
                  <option value="numerical">Numerical Answer</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Topic</label>
                <input required value={form.topic} onChange={(e) => setForm({ ...form, topic: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Marks</label>
                <input type="number" min="0.5" step="0.5" value={form.marks} onChange={(e) => setForm({ ...form, marks: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold mb-1">Question Text</label>
              <textarea required rows={3} value={form.questionText} onChange={(e) => setForm({ ...form, questionText: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
            </div>

            {["single_mcq", "multiple_mcq"].includes(form.questionType) && (
              <div>
                <label className="block text-xs font-semibold mb-1">Options (separated by |)</label>
                <input value={form.optionsText} onChange={(e) => setForm({ ...form, optionsText: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
              </div>
            )}

            {["single_mcq", "multiple_mcq", "true_false", "fill_blank", "numerical"].includes(form.questionType) ? (
              <div>
                <label className="block text-xs font-semibold mb-1">Correct Answer</label>
                <input required value={form.correctAnswer} onChange={(e) => setForm({ ...form, correctAnswer: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
              </div>
            ) : (
              <>
                <div>
                  <label className="block text-xs font-semibold mb-1">Reference Answer</label>
                  <textarea rows={2} value={form.referenceAnswer} onChange={(e) => setForm({ ...form, referenceAnswer: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Rubric Key Concepts (comma-separated)</label>
                  <input value={form.rubricText} onChange={(e) => setForm({ ...form, rubricText: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
                </div>
              </>
            )}

            <div className="flex items-end gap-3">
              <div className="flex-1">
                <label className="block text-xs font-semibold mb-1">Difficulty</label>
                <select value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg">
                  <option value="Easy">Easy</option>
                  <option value="Medium">Medium</option>
                  <option value="Hard">Hard</option>
                </select>
              </div>
              <button type="button" onClick={handlePredictDifficulty} className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-indigo-50 text-[#4F46E5] text-xs font-semibold border border-indigo-200">
                <Sparkles className="w-3.5 h-3.5" /> Suggest Difficulty (AI)
              </button>
            </div>
            {prediction && (
              <p className="text-xs text-[#64748B]">
                Suggested: <strong>{prediction.suggestedDifficulty}</strong> ({prediction.mode}). {prediction.limitations}
              </p>
            )}

            <div className="flex justify-end gap-3 pt-2">
              <button type="button" onClick={() => setShowModal(false)} className="px-4 py-2 rounded-lg border border-[#E2E8F0] text-sm">Cancel</button>
              <button type="submit" className="px-5 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-semibold">Save Question</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
