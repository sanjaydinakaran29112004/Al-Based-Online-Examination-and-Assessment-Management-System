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
  const [submitResult, setSubmitResult] = useState(null);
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
      if (saveTimeoutRef.current) {
        clearTimeout(saveTimeoutRef.current);
        saveTimeoutRef.current = null;
      }
      const q = questions[currentIdx];
      if (q) {
        const a = answers[q.questionId] || {};
        await persistAnswer(
          q.questionId,
          a.answer ?? null,
          Boolean(a.markedForReview),
          (a.revision || 0) + 1
        );
      }
      const subRes = await api.post(`/attempts/${attemptId}/submit`, { reason });
      const subData = subRes.data?.data || {};
      setShowSubmitModal(false);
      setSubmitResult(subData);
      setSubmitting(false);
      showToast("Examination submitted and evaluated!", "success");
    } catch (err) {
      showToast(err.response?.data?.message || "Submission error", "error");
      setSubmitting(false);
    }
  }, [attemptId, answers, currentIdx, navigate, questions, showToast, submitting]);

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
    return <div className="min-h-screen flex items-center justify-center bg-[#F4F7F9] text-sm text-[#64748B]">Loading examination interface...</div>;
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
  const progressPct = Math.round((answeredCount / questions.length) * 100);

  return (
    <div className="min-h-screen bg-[#F4F7F9] flex flex-col">
      <header className="sticky top-0 z-20 bg-white border-b border-[#DCE4E8] px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
        <div className="min-w-0">
          <h1 className="text-base font-bold text-[#172B36] truncate">{examData.title}</h1>
          <p className="text-xs text-[#64748B] truncate">{examData.code} • Total Marks: {examData.totalMarks}</p>
        </div>

        <div className="flex items-center gap-3 sm:gap-4 shrink-0">
          <div className="hidden md:flex items-center gap-1.5 text-xs font-medium">
            {isOnline ? <Wifi className="w-4 h-4 text-[#15803D]" /> : <WifiOff className="w-4 h-4 text-[#DC2626]" />}
            <span className={isOnline ? "text-[#15803D]" : "text-[#DC2626]"}>{isOnline ? "Online" : "Offline"}</span>
          </div>

          <span className="hidden sm:inline text-xs font-medium text-[#64748B]">
            {saveStatus === "saving" ? "Saving..." : saveStatus === "failed" ? "Save failed" : "Saved"}
          </span>

          <div className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md font-mono text-sm font-bold border ${
            remainingSec <= 300 ? "bg-[#DC2626]/10 text-[#DC2626] border-[#DC2626]/30" : "bg-[#F4F7F9] text-[#0F766E] border-[#DCE4E8]"
          }`}>
            <Clock className="w-4 h-4" />
            <span>{timeStr}</span>
          </div>

          <button
            onClick={() => setShowSubmitModal(true)}
            className="px-4 py-2 rounded-md bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E]"
          >
            Submit Exam
          </button>
        </div>
      </header>

      <div className="h-1 bg-[#DCE4E8] w-full">
        <div className="h-full bg-[#0F766E] transition-all duration-300" style={{ width: `${progressPct}%` }} />
      </div>

      {remainingSec <= 300 && remainingSec > 0 && (
        <div className="bg-[#D97706]/10 border-b border-[#D97706]/30 px-6 py-2 text-xs font-semibold text-[#D97706] flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" /> Less than 5 minutes remaining. Your saved answers will auto-submit at 00:00.
        </div>
      )}

      <div className="flex-1 max-w-7xl w-full mx-auto p-4 sm:p-6 grid grid-cols-1 lg:grid-cols-4 gap-6">
        <div className="lg:col-span-3 ui-card p-6 sm:p-8 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-4 border-b border-[#DCE4E8]">
              <span className="text-sm font-bold text-[#0F766E]">
                Question {currentIdx + 1} of {questions.length}
              </span>
              <span className="text-xs font-semibold px-2.5 py-1 rounded bg-[#F4F7F9] border border-[#DCE4E8] text-[#64748B]">
                {currentQ.topic} • {currentQ.marks} Mark(s)
              </span>
            </div>

            <p className="mt-6 text-base sm:text-lg font-medium text-[#172B36] leading-relaxed whitespace-pre-line">
              {currentQ.questionText}
            </p>

            <div className="mt-6 space-y-3">
              {(currentQ.questionType === "single_mcq" || currentQ.questionType === "true_false") &&
                (currentQ.options || []).map((opt) => (
                  <label
                    key={opt}
                    className={`flex items-center gap-3 p-4 rounded-md border cursor-pointer transition-colors ${
                      currentAnsObj.answer === opt
                        ? "border-[#0F766E] bg-[#0F766E]/5"
                        : "border-[#DCE4E8] hover:bg-[#F4F7F9]/60"
                    }`}
                  >
                    <input
                      type="radio"
                      name={`q_${currentQ.questionId}`}
                      checked={currentAnsObj.answer === opt}
                      onChange={() => updateAnswerState(currentQ.questionId, opt, undefined)}
                      className="text-[#0F766E] focus:ring-[#0F766E]"
                    />
                    <span className="text-sm text-[#172B36]">{opt}</span>
                  </label>
                ))}

              {currentQ.questionType === "multiple_mcq" &&
                (currentQ.options || []).map((opt) => {
                  const arr = Array.isArray(currentAnsObj.answer) ? currentAnsObj.answer : [];
                  const checked = arr.includes(opt);
                  return (
                    <label
                      key={opt}
                      className={`flex items-center gap-3 p-4 rounded-md border cursor-pointer transition-colors ${
                        checked ? "border-[#0F766E] bg-[#0F766E]/5" : "border-[#DCE4E8] hover:bg-[#F4F7F9]/60"
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => {
                          const next = checked ? arr.filter((x) => x !== opt) : [...arr, opt];
                          updateAnswerState(currentQ.questionId, next, undefined);
                        }}
                        className="rounded text-[#0F766E] focus:ring-[#0F766E]"
                      />
                      <span className="text-sm text-[#172B36]">{opt}</span>
                    </label>
                  );
                })}

              {(currentQ.questionType === "fill_blank" || currentQ.questionType === "numerical") && (
                <input
                  type={currentQ.questionType === "numerical" ? "number" : "text"}
                  value={currentAnsObj.answer || ""}
                  onChange={(e) => updateAnswerState(currentQ.questionId, e.target.value, undefined)}
                  placeholder="Enter your answer here..."
                  className="ui-input"
                />
              )}

              {(currentQ.questionType === "short_answer" || currentQ.questionType === "descriptive") && (
                <textarea
                  rows={currentQ.questionType === "descriptive" ? 7 : 4}
                  value={currentAnsObj.answer || ""}
                  onChange={(e) => updateAnswerState(currentQ.questionId, e.target.value, undefined)}
                  placeholder="Write your answer clearly..."
                  className="ui-input"
                />
              )}
            </div>
          </div>

          <div className="mt-8 pt-5 border-t border-[#DCE4E8] flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <button
                onClick={() => updateAnswerState(currentQ.questionId, null, undefined)}
                className="px-3.5 py-2 rounded-md border border-[#DCE4E8] text-xs font-semibold text-[#64748B] hover:bg-[#F4F7F9]"
              >
                Clear Answer
              </button>
              <button
                onClick={() => updateAnswerState(currentQ.questionId, undefined, !currentAnsObj.markedForReview)}
                className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-md border text-xs font-semibold ${
                  currentAnsObj.markedForReview
                    ? "bg-[#D97706]/10 border-[#D97706]/40 text-[#D97706]"
                    : "border-[#DCE4E8] text-[#64748B] hover:bg-[#F4F7F9]"
                }`}
              >
                <Flag className="w-3.5 h-3.5" /> {currentAnsObj.markedForReview ? "Marked for Review" : "Mark for Review"}
              </button>
            </div>

            <div className="flex items-center gap-2.5">
              <button
                disabled={currentIdx === 0}
                onClick={() => goToQuestion(currentIdx - 1)}
                className="px-4 py-2 rounded-md border border-[#DCE4E8] text-sm font-semibold text-[#172B36] disabled:opacity-40 hover:bg-[#F4F7F9]"
              >
                Previous
              </button>
              <button
                type="button"
                onClick={async () => {
                  await persistAnswer(
                    currentQ.questionId,
                    currentAnsObj.answer ?? null,
                    Boolean(currentAnsObj.markedForReview),
                    (currentAnsObj.revision || 0) + 1
                  );
                  if (currentIdx < questions.length - 1) {
                    goToQuestion(currentIdx + 1);
                  } else {
                    showToast("Answer saved", "success");
                  }
                }}
                className="px-5 py-2 rounded-md border border-[#0F766E] text-[#0F766E] bg-white text-sm font-semibold hover:bg-[#F4F7F9]"
              >
                {currentIdx === questions.length - 1 ? "Save Answer" : "Save & Next"}
              </button>
              {currentIdx === questions.length - 1 && (
                <button
                  type="button"
                  onClick={() => setShowSubmitModal(true)}
                  className="px-5 py-2 rounded-md bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E]"
                >
                  Submit Exam
                </button>
              )}
            </div>
          </div>
        </div>

        <div className="ui-card p-5 h-fit">
          <h2 className="text-sm font-bold text-[#172B36] mb-1">Question Navigation</h2>
          <p className="text-xs text-[#64748B] mb-4">
            Progress: <strong className="text-[#172B36]">{answeredCount}</strong> / {questions.length} ({progressPct}%)
          </p>
          <div className="grid grid-cols-5 gap-2">
            {questions.map((q, idx) => {
              const a = answers[q.questionId];
              const hasAns = a?.answer !== null && a?.answer !== undefined && a?.answer !== "" && (!Array.isArray(a?.answer) || a.answer.length > 0);
              const marked = a?.markedForReview;
              const isVis = visited[q.questionId];

              let cls = "bg-[#F4F7F9] text-[#64748B] border-[#DCE4E8]";
              if (hasAns && marked) cls = "bg-[#0891B2] text-white border-[#0891B2]";
              else if (marked) cls = "bg-[#D97706] text-white border-[#D97706]";
              else if (hasAns) cls = "bg-[#15803D] text-white border-[#15803D]";
              else if (isVis) cls = "bg-[#DC2626]/10 text-[#DC2626] border-[#DC2626]/30";

              return (
                <button
                  key={q.questionId}
                  onClick={() => goToQuestion(idx)}
                  className={`h-9 rounded-md text-xs font-bold border transition-all ${cls} ${
                    idx === currentIdx ? "ring-2 ring-[#0F766E] ring-offset-1" : ""
                  }`}
                >
                  {idx + 1}
                </button>
              );
            })}
          </div>

          <div className="mt-5 pt-4 border-t border-[#DCE4E8] space-y-2 text-[11px] font-medium text-[#64748B]">
            <div className="flex items-center gap-2"><span className="w-3 h-3 rounded bg-[#15803D]" /> Answered</div>
            <div className="flex items-center gap-2"><span className="w-3 h-3 rounded bg-[#D97706]" /> Marked for Review</div>
            <div className="flex items-center gap-2"><span className="w-3 h-3 rounded bg-[#DC2626]/20 border border-[#DC2626]/40" /> Not Answered</div>
            <div className="flex items-center gap-2"><span className="w-3 h-3 rounded bg-[#F4F7F9] border border-[#DCE4E8]" /> Not Visited</div>
          </div>
        </div>
      </div>

      {showSubmitModal && (
        <div className="fixed inset-0 z-50 bg-[#0D655E]/45 backdrop-blur-[1px] flex items-center justify-center p-4">
          <div className="bg-white border border-[#DCE4E8] rounded-lg max-w-md w-full p-6">
            <div className="flex items-center gap-2.5 text-[#172B36]">
              <CheckCircle2 className="w-5 h-5 text-[#15803D]" />
              <h3 className="text-lg font-bold">Confirm Examination Submission</h3>
            </div>
            <p className="mt-2 text-sm text-[#64748B]">
              You have answered <strong className="text-[#172B36]">{answeredCount}</strong> out of{" "}
              <strong className="text-[#172B36]">{questions.length}</strong> questions. Once submitted, your answers are locked.
            </p>
            <div className="mt-6 flex justify-end gap-3">
              <button
                onClick={() => setShowSubmitModal(false)}
                className="px-4 py-2 rounded-md border border-[#DCE4E8] text-sm font-semibold text-[#172B36]"
              >
                Continue Exam
              </button>
              <button
                disabled={submitting}
                onClick={() => handleAutoSubmit("manual_submission")}
                className="px-5 py-2 rounded-md bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] disabled:opacity-50"
              >
                {submitting ? "Submitting..." : "Confirm Submit"}
              </button>
            </div>
          </div>
        </div>
      )}

      {submitResult && (
        <div className="fixed inset-0 z-50 bg-[#0D655E]/50 backdrop-blur-[2px] flex items-center justify-center p-4">
          <div className="bg-white border border-[#DCE4E8] rounded-lg max-w-md w-full p-6 shadow-xl">
            <div className="flex items-center gap-2.5 text-[#0F766E]">
              <CheckCircle2 className="w-6 h-6 text-[#15803D]" />
              <h3 className="text-lg font-bold text-[#172B36]">Examination Score Summary</h3>
            </div>
            <p className="mt-1 text-xs text-[#64748B]">
              {examData.title} ({examData.code})
            </p>

            <div className="mt-4 p-4 rounded-lg bg-[#F4F7F9] border border-[#DCE4E8] grid grid-cols-2 gap-3 text-sm">
              <div>
                <p className="text-[11px] uppercase tracking-wider font-semibold text-[#64748B]">Score</p>
                <p className="text-lg font-bold text-[#0F766E]">
                  {submitResult.obtainedMarks ?? 0} / {submitResult.totalMarks ?? examData.totalMarks}
                </p>
              </div>
              <div>
                <p className="text-[11px] uppercase tracking-wider font-semibold text-[#64748B]">Percentage</p>
                <p className="text-lg font-bold text-[#172B36]">{submitResult.percentage ?? 0}%</p>
              </div>
              <div>
                <p className="text-[11px] uppercase tracking-wider font-semibold text-[#64748B]">Grade</p>
                <p className="font-semibold text-[#172B36]">{submitResult.grade || "—"}</p>
              </div>
              <div>
                <p className="text-[11px] uppercase tracking-wider font-semibold text-[#64748B]">Status</p>
                <p className="font-semibold text-[#172B36]">{submitResult.resultStatus || "Evaluated"}</p>
              </div>
            </div>

            <div className="mt-6 flex justify-end gap-3">
              <button
                type="button"
                onClick={() => navigate("/student/results")}
                className="px-4 py-2 rounded-md border border-[#DCE4E8] text-sm font-semibold text-[#172B36] hover:bg-[#F4F7F9]"
              >
                View Results
              </button>
              <button
                type="button"
                onClick={() => navigate("/student/dashboard")}
                className="px-5 py-2 rounded-md bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E]"
              >
                Return to Dashboard
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
