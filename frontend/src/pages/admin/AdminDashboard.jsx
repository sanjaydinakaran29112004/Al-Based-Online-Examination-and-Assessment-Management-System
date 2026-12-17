import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Users, Building2, ClipboardList, Activity, Cpu, ArrowRight,
  FileText, CheckSquare, Award, BarChart3, Layers, GraduationCap,
  PieChart as PieIcon, Target,
} from "lucide-react";
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid,
  PieChart, Pie, Cell, Legend,
} from "recharts";
import api from "../../services/api";
import StatCard from "../../components/common/StatCard";
import PageHeader from "../../components/common/PageHeader";
import ChartTooltip from "../../components/common/ChartTooltip";

const CHART_COLORS = ["#0F766E", "#0891B2", "#334155", "#D97706", "#15803D"];
const DIFFICULTY_COLORS = {
  Easy: "#15803D",
  Medium: "#D97706",
  Hard: "#DC2626",
};

export default function AdminDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/dashboard/admin")
      .then((res) => setData(res.data.data))
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, []);

  const s = data?.stats || {};
  const charts = data?.charts || {};
  const logs = data?.recentActivities || [];
  const deptDist = charts.departmentDistribution || [];
  const deptPerf = charts.departmentPerformance || [];
  const examStatus = charts.examinationStatus || [];
  const questionTypes = charts.questionTypes || [];
  const questionDifficulty = charts.questionDifficulty || [];
  const scoreDist = charts.scoreDistribution || [];

  const approvalRate = s.totalQuestions
    ? Math.round((s.approvedQuestions / s.totalQuestions) * 100)
    : 0;

  return (
    <div className="space-y-7">
      <PageHeader
        title="Operational Governance Dashboard"
        subtitle="Real-time institutional metrics, examination lifecycle analytics, and audit activity."
        actions={
          <div className="flex items-center gap-2.5">
            <Link to="/admin/analytics" className="h-10 px-4 rounded-lg border border-[#DCE4E8] bg-white text-sm font-semibold text-[#172B36] hover:bg-[#F4F7F9] inline-flex items-center">
              Full Analytics
            </Link>
            <Link to="/admin/examinations" className="h-10 px-4 rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] inline-flex items-center">
              Examinations
            </Link>
          </div>
        }
      />

      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <div key={i} className="h-32 bg-white rounded-lg border border-[#DCE4E8] animate-pulse" />
          ))}
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
            <StatCard
              title="Total Students"
              value={s.totalStudents ?? 0}
              subtitle={`${s.totalFaculty || 0} faculty members`}
              icon={Users}
              color="teal"
              badge="Active"
              to="/admin/students"
            />
            <StatCard
              title="Academic Departments"
              value={s.totalDepartments ?? 0}
              subtitle={`${s.totalSubjects || 0} active subjects`}
              icon={Building2}
              color="cyan"
              to="/admin/departments"
            />
            <StatCard
              title="Question Bank"
              value={s.approvedQuestions ?? 0}
              subtitle={`${s.totalQuestions || 0} total (${approvalRate}% approved)`}
              icon={FileText}
              color="teal"
              progress={approvalRate}
              to="/admin/analytics"
            />
            <StatCard
              title="Examinations"
              value={s.totalExaminations ?? 0}
              subtitle={`${s.activeExaminations || 0} active • ${s.upcomingExaminations || 0} scheduled`}
              icon={ClipboardList}
              color="slate"
              badge={s.activeExaminations > 0 ? `${s.activeExaminations} Live` : undefined}
              to="/admin/examinations"
            />
            <StatCard
              title="Pending Evaluations"
              value={s.pendingEvaluations ?? 0}
              subtitle={`${s.totalAttempts || 0} submitted attempts`}
              icon={CheckSquare}
              color="amber"
              badge={s.pendingEvaluations > 0 ? "Review Needed" : "Clear"}
              to="/admin/results"
            />
            <StatCard
              title="Institutional Pass Rate"
              value={`${s.passRate ?? 0}%`}
              subtitle={`Avg score: ${s.averagePercentage ?? 0}% • ${s.publishedResults || 0} published`}
              icon={Award}
              color="green"
              progress={Number(s.passRate ?? 0)}
              to="/admin/results"
            />
          </div>

          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white border border-[#DCE4E8] rounded-lg px-4 py-3 flex items-center justify-between">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">Active Batches</p>
                <p className="text-lg font-bold text-[#172B36] mt-0.5">{s.totalBatches ?? 0}</p>
              </div>
              <Layers className="w-4 h-4 text-[#0891B2]" />
            </div>
            <div className="bg-white border border-[#DCE4E8] rounded-lg px-4 py-3 flex items-center justify-between">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">Enrollments</p>
                <p className="text-lg font-bold text-[#172B36] mt-0.5">{s.totalEnrollments ?? 0}</p>
              </div>
              <GraduationCap className="w-4 h-4 text-[#0F766E]" />
            </div>
            <div className="bg-white border border-[#DCE4E8] rounded-lg px-4 py-3 flex items-center justify-between">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">Completed Exams</p>
                <p className="text-lg font-bold text-[#172B36] mt-0.5">{s.completedExaminations ?? 0}</p>
              </div>
              <CheckSquare className="w-4 h-4 text-[#15803D]" />
            </div>
            <div className="bg-white border border-[#DCE4E8] rounded-lg px-4 py-3 flex items-center justify-between">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">Total Attempts</p>
                <p className="text-lg font-bold text-[#172B36] mt-0.5">{s.totalAttempts ?? 0}</p>
              </div>
              <Target className="w-4 h-4 text-[#0891B2]" />
            </div>
          </div>
        </>
      )}

      {/* Primary Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 ui-card p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-bold text-[#172B36] flex items-center gap-2">
                <BarChart3 className="w-4 h-4 text-[#0F766E]" /> Department Enrollment & Subjects
              </h2>
              <p className="text-xs text-[#64748B]">Students, active subjects, and exams per department</p>
            </div>
          </div>
          {deptDist.length === 0 ? (
            <p className="text-sm text-[#64748B] py-12 text-center">No department records yet.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={deptDist}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#DCE4E8" vertical={false} />
                  <XAxis dataKey="department" tick={{ fontSize: 12, fill: "#64748B" }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#64748B" }} />
                  <Tooltip content={<ChartTooltip />} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Bar dataKey="students" name="Students" fill="#0F766E" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="subjects" name="Subjects" fill="#0891B2" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="examinations" name="Exams" fill="#334155" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="lg:col-span-4 ui-card p-6">
          <div className="mb-4">
            <h2 className="text-base font-bold text-[#172B36]">Department Performance (%)</h2>
            <p className="text-xs text-[#64748B]">Average score and pass rate by department</p>
          </div>
          {deptPerf.length === 0 ? (
            <p className="text-sm text-[#64748B] py-12 text-center">No department results available yet.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={deptPerf}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#DCE4E8" vertical={false} />
                  <XAxis dataKey="department" tick={{ fontSize: 12, fill: "#64748B" }} />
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

        <div className="lg:col-span-3 ui-card p-6">
          <div className="mb-4">
            <h2 className="text-base font-bold text-[#172B36] flex items-center gap-2">
              <PieIcon className="w-4 h-4 text-[#0F766E]" /> Exam Lifecycle
            </h2>
            <p className="text-xs text-[#64748B]">Examinations by current status</p>
          </div>
          {examStatus.length === 0 ? (
            <p className="text-sm text-[#64748B] py-12 text-center">No examinations created yet.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={examStatus}
                    dataKey="count"
                    nameKey="status"
                    cx="50%"
                    cy="44%"
                    innerRadius={44}
                    outerRadius={72}
                    paddingAngle={3}
                  >
                    {examStatus.map((entry, idx) => (
                      <Cell key={entry.status} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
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

      {/* Secondary Analytics Row */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-4 ui-card p-6">
          <div className="mb-4">
            <h2 className="text-base font-bold text-[#172B36]">Score Distribution Bands</h2>
            <p className="text-xs text-[#64748B]">Student results grouped by percentage tier</p>
          </div>
          {scoreDist.every((b) => b.count === 0) ? (
            <p className="text-sm text-[#64748B] py-12 text-center">No published results to plot yet.</p>
          ) : (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={scoreDist}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#DCE4E8" vertical={false} />
                  <XAxis dataKey="band" tick={{ fontSize: 12, fill: "#64748B" }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#64748B" }} />
                  <Tooltip content={<ChartTooltip />} />
                  <Bar dataKey="count" name="Students" fill="#0891B2" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="lg:col-span-5 ui-card p-6">
          <div className="mb-4">
            <h2 className="text-base font-bold text-[#172B36]">Question Bank by Format</h2>
            <p className="text-xs text-[#64748B]">Distribution of active questions across formats</p>
          </div>
          {questionTypes.length === 0 ? (
            <p className="text-sm text-[#64748B] py-12 text-center">No questions in bank yet.</p>
          ) : (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={questionTypes} layout="vertical" margin={{ left: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#DCE4E8" horizontal={false} />
                  <XAxis type="number" allowDecimals={false} tick={{ fontSize: 12, fill: "#64748B" }} />
                  <YAxis type="category" dataKey="type" width={95} tick={{ fontSize: 11, fill: "#172B36" }} />
                  <Tooltip content={<ChartTooltip />} />
                  <Bar dataKey="count" name="Questions" fill="#0F766E" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="lg:col-span-3 ui-card p-6">
          <div className="mb-4">
            <h2 className="text-base font-bold text-[#172B36]">Question Difficulty Mix</h2>
            <p className="text-xs text-[#64748B]">Easy, Medium, and Hard coverage</p>
          </div>
          {questionDifficulty.length === 0 ? (
            <p className="text-sm text-[#64748B] py-12 text-center">No difficulty data yet.</p>
          ) : (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={questionDifficulty}
                    dataKey="count"
                    nameKey="difficulty"
                    cx="50%"
                    cy="44%"
                    innerRadius={38}
                    outerRadius={66}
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

      {/* Audit Activity + Actions */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8 ui-card p-6">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <Activity className="w-4 h-4 text-[#0F766E]" />
              <h2 className="text-base font-bold text-[#172B36]">Recent Audit Activity</h2>
            </div>
            <Link to="/admin/audit-logs" className="text-xs font-semibold text-[#0F766E] hover:underline">Full Audit Log</Link>
          </div>
          {logs.length === 0 ? (
            <p className="text-sm text-[#64748B] py-4">No recent audit logs recorded.</p>
          ) : (
            <div className="divide-y divide-[#DCE4E8] text-sm">
              {logs.map((l) => (
                <div key={l.id} className="py-3 flex items-center justify-between gap-4">
                  <div>
                    <span className="font-mono text-xs font-semibold text-[#0F766E]">{l.action}</span>
                    <span className="ml-2 text-xs text-[#64748B]">({l.resourceType})</span>
                  </div>
                  <span className="text-xs text-[#64748B] shrink-0">{new Date(l.createdAt).toLocaleString()}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-4 ui-card p-6 space-y-2.5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-base font-bold text-[#172B36]">Administrative Actions</h2>
            <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#64748B]">
              <Cpu className="w-3.5 h-3.5 text-[#0F766E]" />
              {s.aiModelStatus?.available ? "ML Active" : "Rule Fallback"}
            </span>
          </div>
          {[
            { label: "Manage Students", to: "/admin/students" },
            { label: "Manage Faculty", to: "/admin/faculty" },
            { label: "Department Management", to: "/admin/departments" },
            { label: "Classes & Batches", to: "/admin/batches" },
            { label: "Export Reports", to: "/admin/reports" },
          ].map((a) => (
            <Link
              key={a.to}
              to={a.to}
              className="flex items-center justify-between p-3 rounded-md border border-[#DCE4E8] hover:bg-[#F4F7F9] text-sm font-medium text-[#172B36]"
            >
              <span>{a.label}</span>
              <ArrowRight className="w-4 h-4 text-[#64748B]" />
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
