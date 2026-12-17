import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ClipboardList, Award, Brain, Bell, ArrowRight, BarChart3, Calendar,
  CheckCircle2, TrendingUp,
} from "lucide-react";
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";
import api from "../../services/api";
import StatCard from "../../components/common/StatCard";
import PageHeader from "../../components/common/PageHeader";
import StatusBadge from "../../components/common/StatusBadge";
import ChartTooltip from "../../components/common/ChartTooltip";
import { ErrorState } from "../../components/ui";

export default function StudentDashboard() {
  const [data, setData] = useState(null);
  const [exams, setExams] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = () => {
    setLoading(true);
    setError("");
    Promise.all([
      api.get("/dashboard/student"),
      api.get("/student/examinations").catch(() => ({ data: { data: [] } })),
    ])
      .then(([dashRes, exRes]) => {
        setData(dashRes.data.data);
        setExams(exRes.data.data || []);
      })
      .catch((err) => {
        setError(err.response?.data?.message || "Unable to load student dashboard data. Please refresh or sign in again.");
      })
      .finally(() => {
        setLoading(false);
      });
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  const stats = data?.stats || {};
  const recentResults = data?.recentResults || [];
  const scoreTrend = data?.charts?.scoreTrend || [];

  return (
    <div className="space-y-7">
      <PageHeader
        title="Personal Learning Workspace"
        subtitle="Track upcoming examinations, assessment progress, and recent results."
        actions={
          <>
            <Link to="/student/examinations" className="px-4 py-2 rounded-md bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E]">
              All Examinations
            </Link>
            <Link to="/student/practice" className="px-4 py-2 rounded-md bg-white border border-[#DCE4E8] text-sm font-semibold text-[#172B36] hover:bg-[#F4F7F9]">
              Adaptive Practice
            </Link>
          </>
        }
      />

      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {[1, 2, 3, 4, 5, 6].map((i) => <div key={i} className="h-28 bg-white rounded-lg border border-[#DCE4E8] animate-pulse" />)}
        </div>
      ) : error ? (
        <ErrorState title="Unable to load student dashboard" message={error} onRetry={loadDashboard} />
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          <StatCard title="Assigned Exams" value={stats.assignedExaminations ?? 0} subtitle={`${stats.activeExaminations || 0} active now`} icon={ClipboardList} color="teal" badge={stats.activeExaminations > 0 ? "Active" : undefined} to="/student/examinations" />
          <StatCard title="Completed Attempts" value={stats.completedAttempts ?? 0} subtitle="Submitted assessments" icon={CheckCircle2} color="cyan" to="/student/examinations" />
          <StatCard title="Average Score" value={`${stats.averagePercentage ?? 0}%`} subtitle={`${stats.publishedResultsCount || 0} evaluated results`} icon={Award} color="green" progress={Number(stats.averagePercentage ?? 0)} to="/student/results" />
          <StatCard title="Highest Score" value={`${stats.highestPercentage ?? 0}%`} subtitle="Best examination score" icon={TrendingUp} color="teal" progress={Number(stats.highestPercentage ?? 0)} to="/student/performance" />
          <StatCard title="Practice Sessions" value={stats.practiceSessionsCount ?? 0} subtitle="Adaptive difficulty" icon={Brain} color="slate" to="/student/practice" />
          <StatCard title="Unread Alerts" value={stats.unreadNotifications ?? 0} subtitle="Notifications" icon={Bell} color="amber" to="/student/notifications" />
        </div>
      )}

      {/* Score Trend Chart + Timeline */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-6 ui-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold text-[#172B36] flex items-center gap-2">
              <BarChart3 className="w-4 h-4 text-[#0F766E]" /> Score Progression (%)
            </h2>
            <Link to="/student/performance" className="text-xs font-semibold text-[#0F766E] hover:underline">Detailed Analytics</Link>
          </div>
          {scoreTrend.length === 0 ? (
            <p className="text-sm text-[#64748B] py-10 text-center">Complete an examination to view your score progression.</p>
          ) : (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={scoreTrend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#DCE4E8" />
                  <XAxis dataKey="exam" tick={{ fontSize: 11, fill: "#64748B" }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: "#64748B" }} />
                  <Tooltip content={<ChartTooltip suffix="%" />} />
                  <Area type="monotone" dataKey="percentage" name="Score %" stroke="#0F766E" fill="#0891B2" fillOpacity={0.35} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="lg:col-span-6 ui-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold text-[#172B36] flex items-center gap-2">
              <Calendar className="w-4 h-4 text-[#0891B2]" /> Examination Timeline
            </h2>
            <Link to="/student/examinations" className="text-xs font-semibold text-[#0F766E] hover:underline">View All</Link>
          </div>
          {exams.length === 0 ? (
            <p className="text-sm text-[#64748B] py-6 text-center">No assigned examinations.</p>
          ) : (
            <div className="space-y-3 border-l-2 border-[#DCE4E8] pl-4 ml-1">
              {exams.slice(0, 4).map((item) => {
                const ex = item.examination;
                return (
                  <div key={ex.id} className="relative pb-2">
                    <span className="w-2.5 h-2.5 rounded-full bg-[#0F766E] absolute -left-[21px] top-1.5" />
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-sm font-semibold text-[#172B36] truncate">{ex.title}</p>
                      <StatusBadge status={ex.status} />
                    </div>
                    <p className="text-xs text-[#64748B] mt-0.5">{ex.duration} mins • {ex.totalMarks} marks</p>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Recent Results & Quick Actions */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8 ui-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold text-[#172B36]">Recent Results</h2>
            <Link to="/student/results" className="text-xs font-semibold text-[#0F766E] hover:underline">All Scorecards</Link>
          </div>
          {recentResults.length === 0 ? (
            <p className="text-sm text-[#64748B] py-6 text-center">No evaluated results yet.</p>
          ) : (
            <div className="divide-y divide-[#DCE4E8]">
              {recentResults.map((r) => (
                <div key={r.id} className="py-3 flex items-center justify-between text-sm">
                  <div>
                    <p className="font-semibold text-[#172B36]">{r.obtainedMarks} / {r.totalMarks} ({r.percentage}%)</p>
                    <p className="text-xs text-[#64748B]">Grade: {r.grade}</p>
                  </div>
                  <div className="flex items-center gap-2.5">
                    <StatusBadge status={r.status} />
                    <StatusBadge status={r.passStatus} />
                    <Link to={`/student/results/${r.id}`} className="text-xs font-semibold text-[#0F766E] hover:underline">Open</Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-4 ui-card p-6 space-y-2.5">
          <h2 className="text-base font-bold text-[#172B36] mb-3">Quick Actions</h2>
          {[
            { label: "Performance Analytics", to: "/student/performance", icon: BarChart3 },
            { label: "Recommendations", to: "/student/recommendations", icon: Brain },
            { label: "Download Reports", to: "/student/reports", icon: Award },
          ].map((q) => (
            <Link
              key={q.to}
              to={q.to}
              className="flex items-center justify-between p-3 rounded-md border border-[#DCE4E8] hover:bg-[#F4F7F9] text-sm font-medium text-[#172B36]"
            >
              <span className="flex items-center gap-2">
                <q.icon className="w-4 h-4 text-[#0F766E]" />
                {q.label}
              </span>
              <ArrowRight className="w-4 h-4 text-[#64748B]" />
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
