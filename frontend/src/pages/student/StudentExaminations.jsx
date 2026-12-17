import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Clock, PlayCircle } from "lucide-react";
import api from "../../services/api";
import PageHeader from "../../components/common/PageHeader";
import StatusBadge from "../../components/common/StatusBadge";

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
        <div className="space-y-3">
          {[1, 2, 3].map((i) => <div key={i} className="h-24 bg-white rounded-xl border border-[#E2E8F0] animate-pulse" />)}
        </div>
      ) : items.length === 0 ? (
        <div className="bg-white border border-[#E2E8F0] rounded-xl p-10 text-center text-sm text-[#64748B]">
          No examinations are currently assigned to you.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {items.map((item) => {
            const ex = item.examination;
            const canStart = (ex.status === "Published" || ex.status === "Ongoing") && (item.activeAttemptId || item.attemptsUsed < item.attemptLimit);
            return (
              <div key={ex.id} className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm flex flex-col justify-between">
                <div>
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <span className="text-xs font-semibold text-[#2563EB]">{ex.code}</span>
                      <h3 className="text-lg font-bold text-[#0F172A] mt-0.5">{ex.title}</h3>
                    </div>
                    <StatusBadge status={ex.status} />
                  </div>
                  <p className="mt-2 text-sm text-[#64748B]">{ex.description || "Formal online assessment."}</p>
                  <div className="mt-4 flex flex-wrap gap-4 text-xs text-[#64748B]">
                    <span className="flex items-center gap-1"><Clock className="w-3.5 h-3.5" /> {ex.duration} mins</span>
                    <span>Questions: {ex.questionCount}</span>
                    <span>Total Marks: {ex.totalMarks}</span>
                    <span>Attempts: {item.attemptsUsed} / {item.attemptLimit}</span>
                  </div>
                </div>

                <div className="mt-5 pt-4 border-t border-[#E2E8F0] flex justify-end">
                  {item.activeAttemptId ? (
                    <Link
                      to={`/student/attempts/${item.activeAttemptId}`}
                      className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#16A34A] text-white text-sm font-semibold hover:bg-green-700"
                    >
                      <PlayCircle className="w-4 h-4" /> Resume Examination
                    </Link>
                  ) : canStart ? (
                    <Link
                      to={`/student/examinations/${ex.id}/instructions`}
                      className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-semibold hover:bg-blue-700"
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
