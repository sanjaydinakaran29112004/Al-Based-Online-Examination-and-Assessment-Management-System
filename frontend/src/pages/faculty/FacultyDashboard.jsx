import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FileText, ClipboardList, CheckSquare, Award, Sparkles } from "lucide-react";
import api from "../../services/api";
import StatCard from "../../components/common/StatCard";
import PageHeader from "../../components/common/PageHeader";
import StatusBadge from "../../components/common/StatusBadge";

export default function FacultyDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/dashboard/faculty")
      .then((res) => setData(res.data.data))
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, []);

  const stats = data?.stats || {};
  const recentExams = data?.recentExaminations || [];

  return (
    <div>
      <PageHeader
        title="Faculty Dashboard"
        subtitle="Manage question banks, generate NLP candidate questions, conduct examinations, and review evaluations."
        actions={
          <>
            <Link to="/faculty/ai-question-generator" className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#4F46E5] text-white text-sm font-semibold hover:bg-indigo-700">
              <Sparkles className="w-4 h-4" /> AI Question Generator
            </Link>
            <Link to="/faculty/examinations/create" className="px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-semibold hover:bg-blue-700">
              Create Examination
            </Link>
          </>
        }
      />

      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => <div key={i} className="h-28 bg-white rounded-xl border border-[#E2E8F0] animate-pulse" />)}
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard title="Approved Questions" value={stats.approvedQuestions} subtitle={`${stats.pendingQuestionReviews || 0} pending review`} icon={FileText} color="blue" />
          <StatCard title="Active Examinations" value={stats.activeExaminations} subtitle={`${stats.scheduledExaminations || 0} scheduled`} icon={ClipboardList} color="indigo" />
          <StatCard title="Pending Evaluations" value={stats.pendingEvaluations} subtitle={`${stats.submittedAttempts || 0} submitted attempts`} icon={CheckSquare} color="amber" />
          <StatCard title="Published Results" value={stats.publishedResults} subtitle="Results released" icon={Award} color="green" />
        </div>
      )}

      <div className="mt-8 bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-base font-bold text-[#0F172A]">Recent Examinations</h2>
          <Link to="/faculty/examinations" className="text-xs font-semibold text-[#2563EB] hover:underline">Manage All</Link>
        </div>
        {recentExams.length === 0 ? (
          <p className="text-sm text-[#64748B] py-6 text-center">No examinations created yet.</p>
        ) : (
          <div className="divide-y divide-[#E2E8F0]">
            {recentExams.map((ex) => (
              <div key={ex.id} className="py-3 flex items-center justify-between text-sm">
                <div>
                  <p className="font-semibold text-[#0F172A]">{ex.title} <span className="text-xs text-[#64748B]">({ex.code})</span></p>
                  <p className="text-xs text-[#64748B]">{ex.duration} mins • {ex.totalMarks} marks</p>
                </div>
                <div className="flex items-center gap-3">
                  <StatusBadge status={ex.status} />
                  <Link to={`/faculty/examinations/${ex.id}`} className="text-xs font-semibold text-[#2563EB] hover:underline">Open</Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
