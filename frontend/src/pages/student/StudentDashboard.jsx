import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ClipboardList, Award, Brain, Bell, ArrowRight, BarChart3 } from "lucide-react";
import api from "../../services/api";
import StatCard from "../../components/common/StatCard";
import PageHeader from "../../components/common/PageHeader";
import StatusBadge from "../../components/common/StatusBadge";

export default function StudentDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/dashboard/student")
      .then((res) => setData(res.data.data))
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, []);

  const stats = data?.stats || {};
  const recentResults = data?.recentResults || [];

  return (
    <div>
      <PageHeader
        title="Student Dashboard"
        subtitle="Overview of your assigned examinations, published results, and adaptive practice."
        actions={
          <>
            <Link to="/student/examinations" className="px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-medium hover:bg-blue-700">
              View Examinations
            </Link>
            <Link to="/student/practice" className="px-4 py-2 rounded-lg bg-white border border-[#E2E8F0] text-sm font-medium text-[#0F172A] hover:bg-slate-50">
              Start Adaptive Practice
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
          <StatCard title="Assigned Exams" value={stats.assignedExaminations} subtitle={`${stats.activeExaminations || 0} active now`} icon={ClipboardList} color="blue" />
          <StatCard title="Average Score" value={`${stats.averagePercentage || 0}%`} subtitle={`${stats.publishedResultsCount || 0} published results`} icon={Award} color="green" />
          <StatCard title="Practice Sessions" value={stats.practiceSessionsCount} subtitle="Adaptive difficulty" icon={Brain} color="indigo" />
          <StatCard title="Unread Alerts" value={stats.unreadNotifications} subtitle="Notifications" icon={Bell} color="amber" />
        </div>
      )}

      <div className="mt-8 grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold text-[#0F172A]">Recent Published Results</h2>
            <Link to="/student/results" className="text-xs font-semibold text-[#2563EB] hover:underline flex items-center gap-1">
              View All <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          {recentResults.length === 0 ? (
            <p className="text-sm text-[#64748B] py-6 text-center">No published results yet.</p>
          ) : (
            <div className="divide-y divide-[#E2E8F0]">
              {recentResults.map((r) => (
                <div key={r.id} className="py-3 flex items-center justify-between text-sm">
                  <div>
                    <p className="font-semibold text-[#0F172A]">Score: {r.obtainedMarks} / {r.totalMarks} ({r.percentage}%)</p>
                    <p className="text-xs text-[#64748B]">Grade: {r.grade}</p>
                  </div>
                  <div className="flex items-center gap-3">
                    <StatusBadge status={r.passStatus} />
                    <Link to={`/student/results/${r.id}`} className="text-xs font-semibold text-[#2563EB] hover:underline">
                      Details
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm space-y-3">
          <h2 className="text-base font-bold text-[#0F172A]">Quick Actions</h2>
          {[
            { label: "Attend Assigned Examinations", to: "/student/examinations", icon: ClipboardList },
            { label: "View Performance Analytics", to: "/student/performance", icon: BarChart3 },
            { label: "Personalized Recommendations", to: "/student/recommendations", icon: Brain },
            { label: "Download Reports", to: "/student/reports", icon: Award },
          ].map((a) => {
            const Icon = a.icon;
            return (
              <Link
                key={a.to}
                to={a.to}
                className="flex items-center justify-between p-3 rounded-lg border border-[#E2E8F0] hover:bg-slate-50 text-sm font-medium text-[#0F172A]"
              >
                <span className="flex items-center gap-2.5"><Icon className="w-4 h-4 text-[#2563EB]" />{a.label}</span>
                <ArrowRight className="w-4 h-4 text-[#64748B]" />
              </Link>
            );
          })}
        </div>
      </div>
    </div>
  );
}
