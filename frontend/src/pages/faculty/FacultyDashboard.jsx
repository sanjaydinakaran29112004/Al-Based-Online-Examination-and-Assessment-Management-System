import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  FileText, ClipboardList, CheckSquare, Award, Sparkles, ArrowRight,
  BookOpen, TrendingUp, BarChart3, PieChart as PieIcon,
} from "lucide-react";
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid,
  PieChart, Pie, Cell, Legend,
} from "recharts";
import api from "../../services/api";
import StatCard from "../../components/common/StatCard";
import PageHeader from "../../components/common/PageHeader";
import StatusBadge from "../../components/common/StatusBadge";
import ChartTooltip from "../../components/common/ChartTooltip";

const DIFFICULTY_COLORS = {
  Easy: "#15803D",
  Medium: "#D97706",
  Hard: "#DC2626",
};
const CHART_COLORS = ["#0F766E", "#0891B2", "#334155", "#D97706"];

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
  const charts = data?.charts || {};
  const examPerf = charts.examPerformance || [];
  const questionTypes = charts.questionTypes || [];
  const questionDifficulty = charts.questionDifficulty || [];

  const qApprovalRate = stats.totalQuestions
    ? Math.round((stats.approvedQuestions / stats.totalQuestions) * 100)
    : 0;

  return (
    <div className="space-y-7">
      <PageHeader
        title="Academic Examiner Workspace"
        subtitle="Author question banks, generate NLP candidate questions, schedule exams, and finalize evaluations."
        actions={
          <>
            <Link to="/faculty/ai-question-generator" className="h-10 inline-flex items-center gap-2 px-4 rounded-lg bg-[#0891B2] text-white text-sm font-semibold hover:bg-[#0E7490]">
              <Sparkles className="w-4 h-4" /> AI Question Generator
            </Link>
            <Link to="/faculty/examinations/create" className="h-10 inline-flex items-center px-4 rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E]">
              Create Examination
            </Link>
          </>
        }
      />

      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <div key={i} className="h-32 bg-white rounded-lg border border-[#DCE4E8] animate-pulse" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          <StatCard
            title="Assigned Subjects"
            value={stats.assignedSubjects ?? 0}
            subtitle={`${stats.totalExaminations || 0} total examinations`}
            icon={BookOpen}
            color="forest"
            to="/faculty/students"
          />
          <StatCard
            title="Approved Questions"
            value={stats.approvedQuestions ?? 0}
            subtitle={`${stats.totalQuestions || 0} total • ${stats.pendingQuestionReviews || 0} pending review`}
            icon={FileText}
            color="sage"
            progress={qApprovalRate}
            to="/faculty/question-bank"
          />
          <StatCard
            title="Active Examinations"
            value={stats.activeExaminations ?? 0}
            subtitle={`${stats.scheduledExaminations || 0} scheduled`}
            icon={ClipboardList}
            color="terracotta"
            badge={stats.activeExaminations > 0 ? "Live" : undefined}
            to="/faculty/examinations"
          />
          <StatCard
            title="Pending Evaluations"
            value={stats.pendingEvaluations ?? 0}
            subtitle={`${stats.submittedAttempts || 0} submitted • ${stats.completedEvaluations || 0} evaluated`}
            icon={CheckSquare}
            color="amber"
            badge={stats.pendingEvaluations > 0 ? "Action Needed" : "Up to Date"}
            to="/faculty/evaluations"
          />
          <StatCard
            title="Published Results"
            value={stats.publishedResults ?? 0}
            subtitle="Released to students"
            icon={Award}
            color="green"
            to="/faculty/results"
          />
          <StatCard
            title="Class Average Score"
            value={`${stats.averageScore ?? 0}%`}
            subtitle={`Pass rate: ${stats.passRate ?? 0}% across evaluated attempts`}
            icon={TrendingUp}
            color="forest"
            progress={Number(stats.averageScore ?? 0)}
            to="/faculty/analytics"
          />
        </div>
      )}

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 ui-card p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-bold text-[#172B36] flex items-center gap-2">
                <BarChart3 className="w-4 h-4 text-[#0F766E]" /> Examination Score & Pass Rate
              </h2>
              <p className="text-xs text-[#64748B]">Average score and pass percentage per exam</p>
            </div>
            <Link to="/faculty/analytics" className="text-xs font-semibold text-[#0F766E] hover:underline">Analytics</Link>
          </div>
          {examPerf.length === 0 ? (
            <p className="text-sm text-[#64748B] py-12 text-center">No examination results recorded yet.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={examPerf}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#DCE4E8" vertical={false} />
                  <XAxis dataKey="code" tick={{ fontSize: 11, fill: "#64748B" }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: "#64748B" }} />
                  <Tooltip content={<ChartTooltip suffix="%" />} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Bar dataKey="averagePercentage" name="Avg Score" fill="#0F766E" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="passRate" name="Pass Rate" fill="#0891B2" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="lg:col-span-4 ui-card p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-bold text-[#172B36]">Question Bank by Format</h2>
              <p className="text-xs text-[#64748B]">Question distribution across your subjects</p>
            </div>
            <Link to="/faculty/question-bank" className="text-xs font-semibold text-[#0F766E] hover:underline">Question Bank</Link>
          </div>
          {questionTypes.length === 0 ? (
            <p className="text-sm text-[#64748B] py-12 text-center">No questions authored yet.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={questionTypes} layout="vertical" margin={{ left: 16 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#DCE4E8" horizontal={false} />
                  <XAxis type="number" allowDecimals={false} tick={{ fontSize: 12, fill: "#64748B" }} />
                  <YAxis type="category" dataKey="type" width={92} tick={{ fontSize: 11, fill: "#172B36" }} />
                  <Tooltip content={<ChartTooltip />} />
                  <Bar dataKey="count" name="Questions" fill="#0891B2" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="lg:col-span-3 ui-card p-6">
          <div className="mb-4">
            <h2 className="text-base font-bold text-[#172B36] flex items-center gap-2">
              <PieIcon className="w-4 h-4 text-[#0F766E]" /> Difficulty Mix
            </h2>
            <p className="text-xs text-[#64748B]">Easy, Medium, and Hard questions</p>
          </div>
          {questionDifficulty.length === 0 ? (
            <p className="text-sm text-[#64748B] py-12 text-center">No question difficulty data yet.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={questionDifficulty}
                    dataKey="count"
                    nameKey="difficulty"
                    cx="50%"
                    cy="44%"
                    innerRadius={42}
                    outerRadius={68}
                    paddingAngle={3}
                  >
                    {questionDifficulty.map((entry, idx) => (
                      <Cell
                        key={entry.difficulty}
                        fill={DIFFICULTY_COLORS[entry.difficulty] || CHART_COLORS[idx % CHART_COLORS.length]}
                      />
                    ))}
                  </Pie>
                  <Tooltip content={<ChartTooltip />} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {/* Schedule + Shortcuts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8 ui-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold text-[#172B36]">Examination Schedule & Status</h2>
            <Link to="/faculty/examinations" className="text-xs font-semibold text-[#0F766E] hover:underline">Manage All</Link>
          </div>
          {recentExams.length === 0 ? (
            <p className="text-sm text-[#64748B] py-8 text-center">No examinations created yet.</p>
          ) : (
            <div className="divide-y divide-[#DCE4E8]">
              {recentExams.map((ex) => (
                <div key={ex.id} className="py-3.5 flex items-center justify-between text-sm">
                  <div>
                    <p className="font-semibold text-[#172B36]">{ex.title} <span className="text-xs font-mono text-[#64748B]">({ex.code})</span></p>
                    <p className="text-xs text-[#64748B]">{ex.duration} mins • {ex.totalMarks} marks</p>
                  </div>
                  <div className="flex items-center gap-3">
                    <StatusBadge status={ex.status} />
                    <Link to={`/faculty/examinations/${ex.id}`} className="text-xs font-semibold text-[#0F766E] hover:underline">Open</Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-4 ui-card p-6 space-y-2.5">
          <h2 className="text-base font-bold text-[#172B36] mb-3">Examiner Shortcuts</h2>
          {[
            { label: "Review Pending Evaluations", to: "/faculty/evaluations" },
            { label: "Manage Question Bank", to: "/faculty/question-bank" },
            { label: "View Student Performance", to: "/faculty/analytics" },
            { label: "Export Excel Reports", to: "/faculty/reports" },
          ].map((s) => (
            <Link
              key={s.to}
              to={s.to}
              className="flex items-center justify-between p-3 rounded-md border border-[#DCE4E8] hover:bg-[#F4F7F9] text-sm font-medium text-[#172B36]"
            >
              <span>{s.label}</span>
              <ArrowRight className="w-4 h-4 text-[#64748B]" />
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
