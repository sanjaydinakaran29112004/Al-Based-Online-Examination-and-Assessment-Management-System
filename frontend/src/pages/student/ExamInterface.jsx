import React, { useEffect, useState, useRef, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { Clock, Wifi, WifiOff, Flag, CheckCircle2, AlertTriangle } from "lucide-react";
import api from "../../services/api";
import { useToast } from "../../context/ToastContext";

export default function ExamInterface() {
  const { id: attemptId } = useParams();
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [examData, setExamData] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [visited, setVisited] = useState({});
  const [currentIdx, setCurrentIdx] = useState(0);
  const [remainingSec, setRemainingSec] = useState(null);
  const [saveStatus, setSaveStatus] = useState("saved");
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [showSubmitModal, setShowSubmitModal] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const saveTimeoutRef = useRef(null);
  const deadlineRef = useRef(null);

  const loadAttempt = useCallback(async () => {
    try {
      const res = await api.get(`/attempts/${attemptId}`);
      const d = res.data.data;
      if (d.attempt?.status === "submitted") {
        showToast("This examination attempt has already been submitted.", "info");
        navigate("/student/examinations");
        return;
      }
      setExamData(d.examination);
      setQuestions(d.questions || []);
      setAnswers(d.answers || {});
      deadlineRef.current = new Date(d.deadline).getTime();
      setRemainingSec(d.remainingSeconds);
      if (d.questions?.length) {
        setVisited({ [d.questions[0].questionId]: true });
      }
    } catch (err) {
      showToast(err.response?.data?.message || "Failed to load examination", "error");
      navigate("/student/examinations");
    }
  }, [attemptId, navigate, showToast]);

  useEffect(() => {
    loadAttempt();
  }, [loadAttempt]);

  const handleAutoSubmit = useCallback(async (reason = "deadline_expired") => {
    if (submitting) return;
    setSubmitting(true);
    try {
      await api.post(`/attempts/${attemptId}/submit`, { reason });
      showToast("Examination submitted successfully!", "success");
      navigate("/student/examinations");
    } catch (err) {
      showToast(err.response?.data?.message || "Submission error", "error");
      setSubmitting(false);
    }
  }, [attemptId, navigate, showToast, submitting]);

  // Server-authoritative countdown timer
  useEffect(() => {
    if (remainingSec === null) return;
    const interval = setInterval(() => {
      if (!deadlineRef.current) return;
      const diff = Math.max(0, Math.floor((deadlineRef.current - Date.now()) / 1000));
      setRemainingSec(diff);
      if (diff <= 0) {
        clearInterval(interval);
        handleAutoSubmit("deadline_expired");
      }
    }, 1000);
    return () => clearInterval(interval);
  }, [remainingSec !== null, handleAutoSubmit]);

  // Periodic server time sync every 30s
  useEffect(() => {
    const sync = setInterval(async () => {
      try {
        const res = await api.get(`/attempts/${attemptId}/time`);
        const d = res.data.data;
        deadlineRef.current = new Date(d.deadline).getTime();
        setRemainingSec(d.remainingSeconds);
      } catch {
        // ignore transient sync failure
      }
    }, 30000);
    return () => clearInterval(sync);
  }, [attemptId]);

  // Privacy-conscious integrity event logging
  useEffect(() => {
    const logEvent = (eventType) => {
      api.post(`/attempts/${attemptId}/events`, { eventType }).catch(() => {});
    };
    const onVis = () => {
      if (document.hidden) logEvent("visibility_change");
    };
    const onOffline = () => { setIsOnline(false); logEvent("network_offline"); };
    const onOnline = () => { setIsOnline(true); logEvent("network_online"); };

    document.addEventListener("visibilitychange", onVis);
    window.addEventListener("offline", onOffline);
    window.addEventListener("online", onOnline);
    return () => {
      document.removeEventListener("visibilitychange", onVis);
      window.removeEventListener("offline", onOffline);
      window.removeEventListener("online", onOnline);
    };
  }, [attemptId]);

  const persistAnswer = async (questionId, answerVal, markedForReview, revision) => {
    setSaveStatus("saving");
    try {
      await api.put(`/attempts/${attemptId}/answers/${questionId}`, {
        answer: answerVal,
        markedForReview,
        revision,
      });
      setSaveStatus("saved");
    } catch {
      setSaveStatus("failed");
    }
  };

  const updateAnswerState = (questionId, newAns, newMarked) => {
    setAnswers((prev) => {
      const cur = prev[questionId] || { answer: null, markedForReview: false, revision: 0 };
      const nextRev = (cur.revision || 0) + 1;
      const updated = {
        ...prev,
        [questionId]: {
          answer: newAns !== undefined ? newAns : cur.answer,
          markedForReview: newMarked !== undefined ? newMarked : cur.markedForReview,
          revision: nextRev,
        },
      };
      if (saveTimeoutRef.current) clearTimeout(saveTimeoutRef.current);
      saveTimeoutRef.current = setTimeout(() => {
        persistAnswer(questionId, updated[questionId].answer, updated[questionId].markedForReview, nextRev);
      }, 450);
      return updated;
    });
  };

  const goToQuestion = (idx) => {
    setCurrentIdx(idx);
    const q = questions[idx];
    if (q) setVisited((prev) => ({ ...prev, [q.questionId]: true }));
  };

  if (!examData || questions.length === 0) {
    return <div className="min-h-screen flex items-center justify-center text-sm text-[#64748B]">Loading examination interface...</div>;
  }

  const currentQ = questions[currentIdx];
  const currentAnsObj = answers[currentQ.questionId] || {};
  const mins = Math.floor((remainingSec || 0) / 60);
  const secs = (remainingSec || 0) % 60;
  const timeStr = `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;

  const answeredCount = questions.filter((q) => {
    const a = answers[q.questionId]?.answer;
    return a !== null && a !== undefined && a !== "" && (!Array.isArray(a) || a.length > 0);
  }).length;

  return (
    <div className="min-h-screen bg-[#F8FAFC] flex flex-col">
      {/* Top Bar */}
      <header className="sticky top-0 z-20 bg-white border-b border-[#E2E8F0] px-4 sm:px-6 h-16 flex items-center justify-between">
        <div>
          <h1 className="text-base font-bold text-[#0F172A] truncate">{examData.title}</h1>
          <p className="text-xs text-[#64748B]">{examData.code} • Total Marks: {examData.totalMarks}</p>
        </div>

        <div className="flex items-center gap-4">
          <div className="hidden sm:flex items-center gap-1.5 text-xs">
            {isOnline ? <Wifi className="w-4 h-4 text-[#16A34A]" /> : <WifiOff className="w-4 h-4 text-[#DC2626]" />}
            <span className={isOnline ? "text-[#16A34A]" : "text-[#DC2626]"}>{isOnline ? "Online" : "Offline"}</span>
          </div>

          <span className="text-xs font-medium text-[#64748B]">
            {saveStatus === "saving" ? "Saving..." : saveStatus === "failed" ? "Save failed (retrying)" : "All changes saved"}
          </span>

          <div className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg font-mono text-sm font-bold border ${
            remainingSec <= 300 ? "bg-red-50 text-[#DC2626] border-red-200" : "bg-slate-100 text-[#0F172A] border-[#E2E8F0]"
          }`}>
            <Clock className="w-4 h-4" />
            <span>{timeStr}</span>
          </div>

          <button
            onClick={() => setShowSubmitModal(true)}
            className="px-4 py-2 rounded-lg bg-[#16A34A] text-white text-sm font-semibold hover:bg-green-700"
          >
            Submit Exam
          </button>
        </div>
      </header>

      {remainingSec <= 300 && remainingSec > 0 && (
        <div className="bg-amber-50 border-b border-amber-200 px-6 py-2 text-xs font-medium text-amber-800 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4" /> Less than 5 minutes remaining. Your answers will be auto-submitted when the timer reaches 00:00.
        </div>
      )}

      {/* Workspace */}
      <div className="flex-1 max-w-7xl w-full mx-auto p-4 sm:p-6 grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Question Area */}
        <div className="lg:col-span-3 bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-4 border-b border-[#E2E8F0]">
              <span className="text-sm font-bold text-[#2563EB]">
                Question {currentIdx + 1} of {questions.length}
              </span>
              <span className="text-xs font-medium text-[#64748B]">
                {currentQ.topic} • {currentQ.marks} Mark(s)
              </span>
            </div>

            <p className="mt-5 text-base font-medium text-[#0F172A] leading-relaxed whitespace-pre-line">
              {currentQ.questionText}
            </p>

            {/* Answer Input by Question Type */}
            <div className="mt-6 space-y-3">
              {(currentQ.questionType === "single_mcq" || currentQ.questionType === "true_false") &&
                (currentQ.options || []).map((opt) => (
                  <label
                    key={opt}
                    className={`flex items-center gap-3 p-3.5 rounded-lg border cursor-pointer transition-colors ${
                      currentAnsObj.answer === opt
                        ? "border-[#2563EB] bg-blue-50/60"
                        : "border-[#E2E8F0] hover:bg-slate-50"
                    }`}
                  >
                    <input
                      type="radio"
                      name={`q_${currentQ.questionId}`}
                      checked={currentAnsObj.answer === opt}
                      onChange={() => updateAnswerState(currentQ.questionId, opt, undefined)}
                      className="text-[#2563EB]"
                    />
                    <span className="text-sm text-[#0F172A]">{opt}</span>
                  </label>
                ))}

              {currentQ.questionType === "multiple_mcq" &&
                (currentQ.options || []).map((opt) => {
                  const arr = Array.isArray(currentAnsObj.answer) ? currentAnsObj.answer : [];
                  const checked = arr.includes(opt);
                  return (
                    <label
                      key={opt}
                      className={`flex items-center gap-3 p-3.5 rounded-lg border cursor-pointer ${
                        checked ? "border-[#2563EB] bg-blue-50/60" : "border-[#E2E8F0] hover:bg-slate-50"
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => {
                          const next = checked ? arr.filter((x) => x !== opt) : [...arr, opt];
                          updateAnswerState(currentQ.questionId, next, undefined);
                        }}
                      />
                      <span className="text-sm text-[#0F172A]">{opt}</span>
                    </label>
                  );
                })}

              {(currentQ.questionType === "fill_blank" || currentQ.questionType === "numerical") && (
                <input
                  type={currentQ.questionType === "numerical" ? "number" : "text"}
                  value={currentAnsObj.answer || ""}
                  onChange={(e) => updateAnswerState(currentQ.questionId, e.target.value, undefined)}
                  placeholder="Enter your answer here..."
                  className="w-full px-4 py-2.5 text-sm border border-[#E2E8F0] rounded-lg focus:outline-none focus:ring-2 focus:ring-[#2563EB]/20"
                />
              )}

              {(currentQ.questionType === "short_answer" || currentQ.questionType === "descriptive") && (
                <textarea
                  rows={currentQ.questionType === "descriptive" ? 7 : 4}
                  value={currentAnsObj.answer || ""}
                  onChange={(e) => updateAnswerState(currentQ.questionId, e.target.value, undefined)}
                  placeholder="Write your answer clearly..."
                  className="w-full px-4 py-3 text-sm border border-[#E2E8F0] rounded-lg focus:outline-none focus:ring-2 focus:ring-[#2563EB]/20"
                />
              )}
            </div>
          </div>

          <div className="mt-8 pt-4 border-t border-[#E2E8F0] flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <button
                onClick={() => updateAnswerState(currentQ.questionId, null, undefined)}
                className="px-3 py-2 rounded-lg border border-[#E2E8F0] text-xs font-medium text-[#64748B] hover:bg-slate-50"
              >
                Clear Answer
              </button>
              <button
                onClick={() => updateAnswerState(currentQ.questionId, undefined, !currentAnsObj.markedForReview)}
                className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border text-xs font-medium ${
                  currentAnsObj.markedForReview
                    ? "bg-amber-50 border-amber-300 text-amber-800"
                    : "border-[#E2E8F0] text-[#64748B] hover:bg-slate-50"
                }`}
              >
                <Flag className="w-3.5 h-3.5" /> {currentAnsObj.markedForReview ? "Marked for Review" : "Mark for Review"}
              </button>
            </div>

            <div className="flex items-center gap-2">
              <button
                disabled={currentIdx === 0}
                onClick={() => goToQuestion(currentIdx - 1)}
                className="px-4 py-2 rounded-lg border border-[#E2E8F0] text-sm font-medium disabled:opacity-40 hover:bg-slate-50"
              >
                Previous
              </button>
              <button
                disabled={currentIdx === questions.length - 1}
                onClick={() => goToQuestion(currentIdx + 1)}
                className="px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-semibold disabled:opacity-40 hover:bg-blue-700"
              >
                Save & Next
              </button>
            </div>
          </div>
        </div>

        {/* Question Palette */}
        <div className="bg-white border border-[#E2E8F0] rounded-xl p-5 shadow-sm h-fit">
          <h2 className="text-sm font-bold text-[#0F172A] mb-3">Question Palette</h2>
          <p className="text-xs text-[#64748B] mb-4">
            Answered: <strong>{answeredCount}</strong> / {questions.length}
          </p>
          <div className="grid grid-cols-5 gap-2">
            {questions.map((q, idx) => {
              const a = answers[q.questionId];
              const hasAns = a?.answer !== null && a?.answer !== undefined && a?.answer !== "" && (!Array.isArray(a?.answer) || a.answer.length > 0);
              const marked = a?.markedForReview;
              const isVis = visited[q.questionId];

              let cls = "bg-slate-100 text-slate-700 border-slate-200";
              if (hasAns && marked) cls = "bg-indigo-600 text-white border-indigo-600";
              else if (marked) cls = "bg-amber-500 text-white border-amber-500";
              else if (hasAns) cls = "bg-[#16A34A] text-white border-[#16A34A]";
              else if (isVis) cls = "bg-red-50 text-red-700 border-red-200";

              return (
                <button
                  key={q.questionId}
                  onClick={() => goToQuestion(idx)}
                  className={`h-9 rounded-lg text-xs font-bold border ${cls} ${
                    idx === currentIdx ? "ring-2 ring-[#2563EB] ring-offset-1" : ""
                  }`}
                >
                  {idx + 1}
                </button>
              );
            })}
          </div>

          <div className="mt-5 pt-4 border-t border-[#E2E8F0] space-y-1.5 text-[11px] text-[#64748B]">
            <div className="flex items-center gap-2"><span className="w-3 h-3 rounded bg-[#16A34A]" /> Answered</div>
            <div className="flex items-center gap-2"><span className="w-3 h-3 rounded bg-amber-500" /> Marked for Review</div>
            <div className="flex items-center gap-2"><span className="w-3 h-3 rounded bg-red-100 border border-red-300" /> Not Answered</div>
            <div className="flex items-center gap-2"><span className="w-3 h-3 rounded bg-slate-100 border border-slate-300" /> Not Visited</div>
          </div>
        </div>
      </div>

      {/* Submit Confirmation Modal */}
      {showSubmitModal && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl max-w-md w-full p-6 shadow-xl">
            <div className="flex items-center gap-2.5 text-[#0F172A]">
              <CheckCircle2 className="w-5 h-5 text-[#16A34A]" />
              <h3 className="text-lg font-bold">Confirm Examination Submission</h3>
            </div>
            <p className="mt-2 text-sm text-[#64748B]">
              You have answered <strong>{answeredCount}</strong> out of <strong>{questions.length}</strong> questions.
              Once submitted, your answers will be locked.
            </p>
            <div className="mt-6 flex justify-end gap-3">
              <button
                onClick={() => setShowSubmitModal(false)}
                className="px-4 py-2 rounded-lg border border-[#E2E8F0] text-sm font-medium"
              >
                Continue Exam
              </button>
              <button
                disabled={submitting}
                onClick={() => handleAutoSubmit("manual_submission")}
                className="px-5 py-2 rounded-lg bg-[#16A34A] text-white text-sm font-semibold hover:bg-green-700 disabled:opacity-50"
              >
                {submitting ? "Submitting..." : "Confirm Submit"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
