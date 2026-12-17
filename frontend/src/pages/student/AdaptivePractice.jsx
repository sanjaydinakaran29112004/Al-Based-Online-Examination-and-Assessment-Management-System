import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { useToast } from "../../context/ToastContext";
import PageHeader from "../../components/common/PageHeader";
import StatusBadge from "../../components/common/StatusBadge";

export default function AdaptivePractice() {
  const { showToast } = useToast();
  const [subjects, setSubjects] = useState([]);
  const [selectedSubject, setSelectedSubject] = useState("");
  const [session, setSession] = useState(null);
  const [question, setQuestion] = useState(null);
  const [answer, setAnswer] = useState("");
  const [feedback, setFeedback] = useState(null);
  const [difficulty, setDifficulty] = useState("Medium");
  const [score, setScore] = useState({ correct: 0, total: 0 });

  useEffect(() => {
    api.get("/subjects?limit=50")
      .then((res) => setSubjects(res.data.data || []))
      .catch(() => {});
  }, []);

  const startPractice = async () => {
    try {
      const res = await api.post("/practice/start", { subjectId: selectedSubject || null });
      const d = res.data.data;
      setSession(d.sessionId);
      setQuestion(d.question);
      setDifficulty(d.currentDifficulty);
      setScore({ correct: 0, total: 0 });
      setFeedback(null);
      setAnswer("");
    } catch (err) {
      showToast(err.response?.data?.message || "Could not start practice session", "error");
    }
  };

  const submitAnswer = async () => {
    if (!answer) return;
    try {
      const res = await api.post(`/practice/${session}/answer`, {
        questionId: question.questionId,
        answer,
      });
      const d = res.data.data;
      setFeedback(d);
      setDifficulty(d.nextDifficulty);
      setScore(d.score);
    } catch (err) {
      showToast(err.response?.data?.message || "Failed to evaluate practice answer", "error");
    }
  };

  const nextQuestion = () => {
    if (!feedback?.nextQuestion) {
      completeSession();
      return;
    }
    setQuestion(feedback.nextQuestion);
    setFeedback(null);
    setAnswer("");
  };

  const completeSession = async () => {
    if (session) {
      await api.post(`/practice/${session}/complete`).catch(() => {});
    }
    showToast(`Practice completed! Score: ${score.correct}/${score.total}`, "success");
    setSession(null);
    setQuestion(null);
    setFeedback(null);
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <PageHeader
        title="Adaptive Practice Assessment"
        subtitle="Rule-based practice mode that adjusts question difficulty based on your recent responses."
      />

      {!session ? (
        <div className="ui-card p-6 space-y-4">
          <div>
            <label className="ui-label">Select Subject (Optional)</label>
            <select
              value={selectedSubject}
              onChange={(e) => setSelectedSubject(e.target.value)}
              className="ui-input"
            >
              <option value="">All Subjects</option>
              {subjects.map((s) => <option key={s.id} value={s.id}>{s.name} ({s.code})</option>)}
            </select>
          </div>
          <button
            onClick={startPractice}
            className="px-5 py-2.5 rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] shadow-sm"
          >
            Start Adaptive Practice
          </button>
        </div>
      ) : (
        <div className="ui-card p-6 sm:p-8 space-y-5">
          <div className="flex items-center justify-between border-b border-[#DCE4E8] pb-3.5">
            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold text-[#64748B]">Current Difficulty:</span>
              <StatusBadge status={difficulty} />
            </div>
            <span className="text-xs font-bold text-[#172B36]">Score: {score.correct} / {score.total}</span>
          </div>

          {question && (
            <div className="space-y-4">
              <p className="text-base font-medium text-[#172B36]">{question.questionText}</p>
              {(question.options || []).length > 0 ? (
                <div className="space-y-2.5">
                  {question.options.map((opt) => (
                    <label key={opt} className={`flex items-center gap-3 p-3.5 rounded-xl border cursor-pointer transition-colors ${answer === opt ? "border-[#0F766E] bg-[#0F766E]/5" : "border-[#DCE4E8] hover:bg-[#F4F7F9]"}`}>
                      <input type="radio" name="practice_opt" checked={answer === opt} onChange={() => setAnswer(opt)} disabled={!!feedback} className="text-[#0F766E]" />
                      <span className="text-sm">{opt}</span>
                    </label>
                  ))}
                </div>
              ) : (
                <input
                  type="text"
                  value={answer}
                  onChange={(e) => setAnswer(e.target.value)}
                  disabled={!!feedback}
                  placeholder="Enter your answer..."
                  className="ui-input"
                />
              )}
            </div>
          )}

          {feedback && (
            <div className={`p-4 rounded-xl border text-sm ${feedback.isCorrect ? "bg-green-50 border-green-200 text-green-900" : "bg-red-50 border-red-200 text-red-900"}`}>
              <p className="font-bold">{feedback.isCorrect ? "Correct!" : `Incorrect. Correct Answer: ${feedback.correctAnswer}`}</p>
              {feedback.explanation && <p className="mt-1 text-xs">{feedback.explanation}</p>}
              <p className="mt-1 text-xs font-medium">Next Difficulty: {feedback.nextDifficulty}</p>
            </div>
          )}

          <div className="flex justify-between pt-3 border-t border-[#DCE4E8]">
            <button onClick={completeSession} className="px-4 py-2 rounded-lg border border-[#DCE4E8] text-sm font-semibold">
              End Session
            </button>
            {!feedback ? (
              <button onClick={submitAnswer} disabled={!answer} className="px-5 py-2 rounded-lg bg-[#0F766E] text-white text-sm font-semibold disabled:opacity-50">
                Check Answer
              </button>
            ) : (
              <button onClick={nextQuestion} className="px-5 py-2 rounded-lg bg-[#0891B2] text-white text-sm font-semibold">
                {feedback.nextQuestion ? "Next Question" : "Finish Session"}
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
