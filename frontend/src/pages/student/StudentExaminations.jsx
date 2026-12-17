import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Clock, PlayCircle, ClipboardList } from "lucide-react";
import api from "../../services/api";
import PageHeader from "../../components/common/PageHeader";
import StatusBadge from "../../components/common/StatusBadge";
import { EmptyState } from "../../components/ui";

export default function StudentExaminations() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/student/examinations")
      .then((res) => setItems(res.data.data || []))
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <PageHeader title="Assigned Examinations" subtitle="View upcoming, active, and completed examinations assigned to you." />

      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {[1, 2].map((i) => <div key={i} className="h-44 bg-white rounded-xl border border-[#DCE4E8] animate-pulse" />)}
        </div>
      ) : items.length === 0 ? (
        <EmptyState
          icon={ClipboardList}
          title="No Assigned Examinations"
          description="Examinations assigned by your faculty will appear here."
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {items.map((item) => {
            const ex = item.examination;
            const canStart = (ex.status === "Published" || ex.status === "Ongoing") && (item.activeAttemptId || item.attemptsUsed < item.attemptLimit);
            return (
              <div key={ex.id} className="ui-card p-6 flex flex-col justify-between hover:border-slate-300 transition-colors">
                <div>
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <span className="text-xs font-mono font-semibold text-[#0F766E]">{ex.code}</span>
                      <h3 className="text-lg font-bold text-[#172B36] mt-0.5">{ex.title}</h3>
                    </div>
                    <StatusBadge status={ex.status} />
                  </div>
                  <p className="mt-2 text-sm text-[#64748B]">{ex.description || "Formal online assessment."}</p>
                  <div className="mt-4 flex flex-wrap gap-4 text-xs font-medium text-[#64748B]">
                    <span className="flex items-center gap-1"><Clock className="w-3.5 h-3.5 text-[#0891B2]" /> {ex.duration} mins</span>
                    <span>Questions: <strong className="text-[#172B36]">{ex.questionCount}</strong></span>
                    <span>Marks: <strong className="text-[#172B36]">{ex.totalMarks}</strong></span>
                    <span>Attempts: <strong className="text-[#172B36]">{item.attemptsUsed} / {item.attemptLimit}</strong></span>
                  </div>
                </div>

                <div className="mt-5 pt-4 border-t border-[#DCE4E8] flex justify-end">
                  {item.activeAttemptId ? (
                    <Link
                      to={`/student/attempts/${item.activeAttemptId}`}
                      className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#0891B2] text-white text-sm font-semibold hover:bg-[#0E7490]"
                    >
                      <PlayCircle className="w-4 h-4" /> Resume Examination
                    </Link>
                  ) : canStart ? (
                    <Link
                      to={`/student/examinations/${ex.id}/instructions`}
                      className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E]"
                    >
                      <PlayCircle className="w-4 h-4" /> Read Instructions & Start
                    </Link>
                  ) : (
                    <span className="text-xs font-medium text-[#64748B]">Attempt limit reached or exam closed</span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
