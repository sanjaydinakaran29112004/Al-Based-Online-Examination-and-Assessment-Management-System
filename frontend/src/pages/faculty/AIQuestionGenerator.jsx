import React, { useEffect, useState } from "react";
import { Sparkles, CheckCircle2, Trash2 } from "lucide-react";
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
    api.get("/subjects?limit=50").then((res) => {
      const list = res.data.data || [];
      setSubjects(list);
      if (list.length) setSubjectId(list[0].id);
    }).catch(() => {});
  }, []);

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

      <form onSubmit={handleGenerate} className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Subject</label>
            <select required value={subjectId} onChange={(e) => setSubjectId(e.target.value)} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg">
              {subjects.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Topic</label>
            <input required value={topic} onChange={(e) => setTopic(e.target.value)} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Question Type</label>
            <select value={questionType} onChange={(e) => setQuestionType(e.target.value)} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg">
              <option value="mixed">Mixed Types</option>
              <option value="single_mcq">Single-choice MCQ</option>
              <option value="fill_blank">Fill in the Blanks</option>
              <option value="short_answer">Short Answer</option>
              <option value="true_false">True or False</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Number of Questions</label>
            <input type="number" min="1" max="20" value={count} onChange={(e) => setCount(e.target.value)} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Target Difficulty</label>
            <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg">
              <option value="Easy">Easy</option>
              <option value="Medium">Medium</option>
              <option value="Hard">Hard</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Marks per Question</label>
            <input type="number" min="0.5" step="0.5" value={marks} onChange={(e) => setMarks(e.target.value)} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold mb-1">Upload Learning Material (.txt, .pdf, .docx) — Optional</label>
          <input type="file" accept=".txt,.pdf,.docx" onChange={(e) => setFile(e.target.files[0] || null)} className="text-sm" />
        </div>

        <div>
          <label className="block text-xs font-semibold mb-1">Or Paste Learning Material Text</label>
          <textarea
            rows={5}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Paste textbook paragraphs, lecture notes, or topic descriptions..."
            className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg"
          />
        </div>

        <button
          type="submit"
          disabled={generating}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#4F46E5] text-white text-sm font-semibold hover:bg-indigo-700 disabled:opacity-50"
        >
          <Sparkles className="w-4 h-4" /> {generating ? "Generating Candidates..." : "Generate Candidate Questions"}
        </button>
      </form>

      {candidates.length > 0 && (
        <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold">Review Generated Candidates ({candidates.length})</h2>
            <button onClick={approveAll} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#16A34A] text-white text-sm font-semibold hover:bg-green-700">
              <CheckCircle2 className="w-4 h-4" /> Approve & Save All to Bank
            </button>
          </div>

          <div className="space-y-3">
            {candidates.map((c, idx) => (
              <div key={idx} className="p-4 rounded-lg border border-[#E2E8F0] space-y-2 text-sm">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-mono px-2 py-0.5 rounded bg-slate-100">{c.questionType}</span>
                    <StatusBadge status={c.difficulty} />
                    <StatusBadge status="Draft" />
                  </div>
                  <button onClick={() => removeCandidate(idx)} className="text-xs text-[#DC2626] hover:underline inline-flex items-center gap-1">
                    <Trash2 className="w-3.5 h-3.5" /> Reject
                  </button>
                </div>
                <p className="font-semibold text-[#0F172A]">{c.questionText}</p>
                {c.options?.length > 0 && <p className="text-xs text-[#64748B]">Options: {c.options.join(" | ")}</p>}
                {c.correctAnswer && <p className="text-xs text-[#16A34A]">Candidate Answer: {c.correctAnswer}</p>}
                <p className="text-xs text-[#64748B]">Source Sentence: "{c.sourceSentence}"</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
