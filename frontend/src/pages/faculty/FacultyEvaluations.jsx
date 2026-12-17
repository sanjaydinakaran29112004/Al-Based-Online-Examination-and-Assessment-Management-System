import React, { useEffect, useState, useCallback } from "react";
import { Link, useParams } from "react-router-dom";
import { CheckCircle2 } from "lucide-react";
import api from "../../services/api";
import { useToast } from "../../context/ToastContext";
import PageHeader from "../../components/common/PageHeader";
import DataTable from "../../components/common/DataTable";
import StatusBadge from "../../components/common/StatusBadge";

export function FacultyEvaluations() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/faculty/evaluations")
      .then((res) => setItems(res.data.data || []))
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }, []);

  const columns = [
    { key: "studentName", label: "Student", render: (r) => <span className="font-semibold text-[#172B36]">{r.studentName}</span> },
    { key: "examinationTitle", label: "Examination" },
    { key: "obtainedMarks", label: "Current Marks", render: (r) => `${r.obtainedMarks} / ${r.totalMarks}` },
    { key: "pendingReviewCount", label: "Pending AI Reviews" },
    { key: "resultStatus", label: "Status", render: (r) => <StatusBadge status={r.resultStatus} /> },
    {
      key: "actions",
      label: "Actions",
      render: (r) => (
        <Link to={`/faculty/evaluations/${r.attemptId}`} className="text-xs font-semibold text-[#0F766E] hover:underline">
          Evaluate
        </Link>
      ),
    },
  ];

  return (
    <div>
      <PageHeader title="Evaluations Workspace" subtitle="Review AI-assisted descriptive scores and finalize student attempt marks." />
      <DataTable columns={columns} data={items} loading={loading} emptyMessage="No submitted attempts found." />
    </div>
  );
}

export function AttemptEvaluationWorkspace() {
  const { attemptId } = useParams();
  const { showToast } = useToast();
  const [data, setData] = useState(null);
  const [marksMap, setMarksMap] = useState({});
  const [commentsMap, setCommentsMap] = useState({});

  const load = useCallback(() => {
    api.get(`/evaluations/attempts/${attemptId}`)
      .then((res) => {
        const d = res.data.data;
        setData(d);
        const mm = {};
        const cm = {};
        (d.questions || []).forEach((q) => {
          if (q.evaluation) {
            mm[q.evaluation.id] = q.evaluation.facultyApprovedMarks ?? q.evaluation.aiSuggestedMarks ?? 0;
            cm[q.evaluation.id] = q.evaluation.evaluationComments || "";
          }
        });
        setMarksMap(mm);
        setCommentsMap(cm);
      })
      .catch(() => {});
  }, [attemptId]);

  useEffect(() => { load(); }, [load]);

  const saveQuestionEval = async (evalId) => {
    try {
      await api.patch(`/evaluations/${evalId}`, {
        facultyApprovedMarks: Number(marksMap[evalId]),
        evaluationComments: commentsMap[evalId],
      });
      showToast("Marks saved", "success");
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Failed to save marks", "error");
    }
  };

  const finalizeAttempt = async () => {
    try {
      await api.post(`/evaluations/attempts/${attemptId}/finalize`);
      showToast("Attempt evaluation finalized!", "success");
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Finalization failed", "error");
    }
  };

  if (!data) return <div className="p-8 text-sm text-[#64748B]">Loading evaluation workspace...</div>;

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Evaluate: ${data.student?.fullName}`}
        subtitle={`${data.examination?.title} • Current Score: ${data.result?.obtainedMarks ?? 0} / ${data.examination?.totalMarks}`}
        actions={
          <button onClick={finalizeAttempt} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#0891B2] text-white text-sm font-semibold hover:bg-[#0E7490] shadow-sm">
            <CheckCircle2 className="w-4 h-4" /> Finalize Evaluation
          </button>
        }
      />

      <div className="space-y-4">
        {data.questions.map((q, idx) => {
          const ev = q.evaluation;
          return (
            <div key={q.questionId} className="ui-card p-6 space-y-3.5">
              <div className="flex items-start justify-between gap-4">
                <p className="font-semibold text-[#172B36]">Q{idx + 1}. {q.questionText}</p>
                <span className="text-xs font-bold text-[#0F766E] shrink-0">Max: {q.maximumMarks}</span>
              </div>

              <div className="p-3.5 rounded-xl bg-[#F4F7F9] border border-[#DCE4E8] text-sm">
                <p className="text-xs font-semibold text-[#64748B]">Student Answer:</p>
                <p className="mt-1 text-[#172B36]">{Array.isArray(q.studentAnswer) ? q.studentAnswer.join(", ") : (q.studentAnswer || "No answer")}</p>
              </div>

              {q.referenceAnswer && (
                <p className="text-xs text-[#64748B]"><strong>Reference Answer:</strong> {q.referenceAnswer}</p>
              )}

              {ev?.aiSuggestedMarks !== null && ev?.aiSuggestedMarks !== undefined && (
                <div className="p-3.5 rounded-xl bg-[#F4F7F9] border border-[#DCE4E8] text-xs text-[#172B36] space-y-1">
                  <p><strong className="text-[#0F766E]">AI Provisional Suggestion:</strong> {ev.aiSuggestedMarks} / {q.maximumMarks}</p>
                  <p className="text-[#64748B]">{ev.scoringBreakdown?.explanation}</p>
                  {ev.scoringBreakdown?.flags?.length > 0 && (
                    <p className="text-[#DC2626] font-semibold">Flags: {ev.scoringBreakdown.flags.join(", ")}</p>
                  )}
                </div>
              )}

              {ev && (
                <div className="pt-2 flex flex-wrap items-end gap-3">
                  <div>
                    <label className="ui-label">Faculty Approved Marks</label>
                    <input
                      type="number"
                      min="0"
                      max={q.maximumMarks}
                      step="0.5"
                      value={marksMap[ev.id] ?? 0}
                      onChange={(e) => setMarksMap({ ...marksMap, [ev.id]: e.target.value })}
                      className="w-28 px-3 py-2 text-sm border border-[#DCE4E8] rounded-lg"
                    />
                  </div>
                  <div className="flex-1 min-w-[200px]">
                    <label className="ui-label">Evaluation Comments</label>
                    <input
                      value={commentsMap[ev.id] || ""}
                      onChange={(e) => setCommentsMap({ ...commentsMap, [ev.id]: e.target.value })}
                      className="ui-input"
                    />
                  </div>
                  <button onClick={() => saveQuestionEval(ev.id)} className="px-4 py-2.5 rounded-lg bg-[#0F766E] text-white text-xs font-semibold hover:bg-[#0D655E]">
                    Save Marks
                  </button>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
