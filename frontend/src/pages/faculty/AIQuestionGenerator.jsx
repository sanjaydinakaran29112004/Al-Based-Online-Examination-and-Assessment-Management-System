import React, { useEffect, useState } from "react";
import { Sparkles, CheckCircle2, Trash2, Upload } from "lucide-react";
import api from "../../services/api";
import { useToast } from "../../context/ToastContext";
import PageHeader from "../../components/common/PageHeader";
import StatusBadge from "../../components/common/StatusBadge";

export default function AIQuestionGenerator() {
  const { showToast } = useToast();
  const [subjects, setSubjects] = useState([]);
  const [subjectId, setSubjectId] = useState("");
  const [topic, setTopic] = useState("General");
  const [questionType, setQuestionType] = useState("mixed");
  const [count, setCount] = useState(5);
  const [difficulty, setDifficulty] = useState("Medium");
  const [marks, setMarks] = useState(1);
  const [text, setText] = useState("");
  const [file, setFile] = useState(null);
  const [generating, setGenerating] = useState(false);
  const [candidates, setCandidates] = useState([]);

  useEffect(() => {
    api.get("/subjects?limit=100&assignedOnly=true")
      .then((subRes) => {
        const list = subRes.data.data || [];
        setSubjects(list);
        if (list.length) setSubjectId(list[0].id);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!subjectId) return;
    api.get(`/ai/questions/jobs?subjectId=${subjectId}`)
      .then((res) => {
        const jobs = res.data.data || [];
        if (jobs.length > 0 && Array.isArray(jobs[0].generatedQuestions) && jobs[0].generatedQuestions.length > 0) {
          setCandidates(jobs[0].generatedQuestions);
        } else {
          setCandidates([]);
        }
      })
      .catch(() => {});
  }, [subjectId]);

  const handleGenerate = async (e) => {
    e.preventDefault();
    setGenerating(true);
    try {
      let res;
      if (file) {
        const fd = new FormData();
        fd.append("file", file);
        fd.append("subjectId", subjectId);
        fd.append("topic", topic);
        fd.append("questionType", questionType);
        fd.append("count", count);
        fd.append("difficulty", difficulty);
        fd.append("marks", marks);
        res = await api.post("/ai/questions/generate", fd, { headers: { "Content-Type": "multipart/form-data" } });
      } else {
        res = await api.post("/ai/questions/generate", { subjectId, topic, questionType, count, difficulty, marks, text });
      }
      setCandidates(res.data.data?.questions || []);
      showToast(`Generated ${res.data.data?.questions?.length || 0} candidate questions`, "success");
    } catch (err) {
      showToast(err.response?.data?.message || "Generation failed", "error");
    } finally {
      setGenerating(false);
    }
  };

  const removeCandidate = (idx) => setCandidates((prev) => prev.filter((_, i) => i !== idx));

  const approveAll = async () => {
    if (!candidates.length) return;
    try {
      const payload = candidates.map((c) => ({ ...c, subjectId, reviewStatus: "Approved" }));
      await api.post("/ai/questions/approve", { questions: payload });
      showToast("Approved questions saved to Question Bank!", "success");
      setCandidates([]);
    } catch (err) {
      showToast(err.response?.data?.message || "Approval failed", "error");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Question Generator (NLP-Based)"
        subtitle="Uses local NLTK, spaCy, TF-IDF keyword extraction, and templates. Generated questions remain drafts until faculty approval."
      />

      <form onSubmit={handleGenerate} className="ui-card p-6 space-y-5">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="ui-label">Subject</label>
            <select required value={subjectId} onChange={(e) => setSubjectId(e.target.value)} className="ui-input">
              {subjects.length === 0 ? (
                <option value="">No subjects assigned to you</option>
              ) : (
                subjects.map((s) => <option key={s.id} value={s.id}>{s.code} — {s.name}</option>)
              )}
            </select>
          </div>
          <div>
            <label className="ui-label">Topic</label>
            <input required value={topic} onChange={(e) => setTopic(e.target.value)} className="ui-input" />
          </div>
          <div>
            <label className="ui-label">Question Type</label>
            <select value={questionType} onChange={(e) => setQuestionType(e.target.value)} className="ui-input">
              <option value="mixed">Mixed Types</option>
              <option value="single_mcq">Single-choice MCQ</option>
              <option value="fill_blank">Fill in the Blanks</option>
              <option value="short_answer">Short Answer</option>
              <option value="true_false">True or False</option>
            </select>
          </div>
          <div>
            <label className="ui-label">Number of Questions</label>
            <input type="number" min="1" max="20" value={count} onChange={(e) => setCount(e.target.value)} className="ui-input" />
          </div>
          <div>
            <label className="ui-label">Target Difficulty</label>
            <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="ui-input">
              <option value="Easy">Easy</option>
              <option value="Medium">Medium</option>
              <option value="Hard">Hard</option>
            </select>
          </div>
          <div>
            <label className="ui-label">Marks per Question</label>
            <input type="number" min="0.5" step="0.5" value={marks} onChange={(e) => setMarks(e.target.value)} className="ui-input" />
          </div>
        </div>

        <div className="p-4 rounded-xl border border-dashed border-[#DCE4E8] bg-[#F4F7F9]">
          <label className="flex items-center gap-2 text-xs font-semibold text-[#172B36] mb-2">
            <Upload className="w-4 h-4 text-[#0891B2]" /> Upload Learning Material (.txt, .pdf, .docx) — Optional
          </label>
          <input type="file" accept=".txt,.pdf,.docx" onChange={(e) => setFile(e.target.files[0] || null)} className="text-xs text-[#64748B]" />
        </div>

        <div>
          <label className="ui-label">Or Paste Learning Material Text</label>
          <textarea
            rows={5}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Paste textbook paragraphs, lecture notes, or topic descriptions..."
            className="ui-input"
          />
        </div>

        <button
          type="submit"
          disabled={generating}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#0891B2] text-white text-sm font-semibold hover:bg-[#0E7490] disabled:opacity-50 shadow-sm"
        >
          <Sparkles className="w-4 h-4" /> {generating ? "Generating Candidates..." : "Generate Candidate Questions"}
        </button>
      </form>

      {candidates.length > 0 && (
        <div className="ui-card p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-base font-bold text-[#172B36]">Review Generated Candidates ({candidates.length})</h2>
            <button onClick={approveAll} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#15803D] text-white text-sm font-semibold hover:bg-[#1E6B3E] shadow-sm">
              <CheckCircle2 className="w-4 h-4" /> Approve & Save All to Bank
            </button>
          </div>

          <div className="space-y-3">
            {candidates.map((c, idx) => (
              <div key={idx} className="p-4 rounded-xl border border-[#DCE4E8] bg-[#F4F7F9]/50 space-y-2 text-sm">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-mono px-2 py-0.5 rounded bg-white border border-[#DCE4E8]">{c.questionType}</span>
                    <StatusBadge status={c.difficulty} />
                    <StatusBadge status="Draft" />
                  </div>
                  <button onClick={() => removeCandidate(idx)} className="text-xs font-semibold text-[#DC2626] hover:underline inline-flex items-center gap-1">
                    <Trash2 className="w-3.5 h-3.5" /> Reject
                  </button>
                </div>
                <p className="font-semibold text-[#172B36]">{c.questionText}</p>
                {c.options?.length > 0 && <p className="text-xs text-[#64748B]">Options: {c.options.join(" | ")}</p>}
                {c.correctAnswer && <p className="text-xs font-medium text-[#15803D]">Candidate Answer: {c.correctAnswer}</p>}
                <p className="text-xs text-[#64748B]">Source Sentence: "{c.sourceSentence}"</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
