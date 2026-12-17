import React, { useEffect, useState } from "react";
import { Users, Building2, ClipboardList, Activity, Cpu } from "lucide-react";
import api from "../../services/api";
import StatCard from "../../components/common/StatCard";
import PageHeader from "../../components/common/PageHeader";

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
  const logs = data?.recentActivities || [];

  return (
    <div>
      <PageHeader title="Administrator Dashboard" subtitle="System-wide metrics, AI model availability, and recent administrative activity." />

      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => <div key={i} className="h-28 bg-white rounded-xl border border-[#E2E8F0] animate-pulse" />)}
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard title="Total Students" value={s.totalStudents} subtitle={`${s.totalFaculty || 0} faculty members`} icon={Users} color="blue" />
          <StatCard title="Academic Units" value={s.totalDepartments} subtitle={`${s.totalCourses || 0} courses • ${s.totalSubjects || 0} subjects`} icon={Building2} color="indigo" />
          <StatCard title="Examinations" value={s.totalExaminations} subtitle={`${s.activeExaminations || 0} active`} icon={ClipboardList} color="green" />
          <StatCard
            title="AI Difficulty Model"
            value={s.aiModelStatus?.available ? "ML Active" : "Rule Fallback"}
            subtitle={s.aiModelStatus?.mode}
            icon={Cpu}
            color={s.aiModelStatus?.available ? "green" : "amber"}
          />
        </div>
      )}

      <div className="mt-8 bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm">
        <div className="flex items-center gap-2 mb-4">
          <Activity className="w-4 h-4 text-[#2563EB]" />
          <h2 className="text-base font-bold text-[#0F172A]">Recent Audit Activity</h2>
        </div>
        {logs.length === 0 ? (
          <p className="text-sm text-[#64748B]">No recent audit logs recorded.</p>
        ) : (
          <div className="divide-y divide-[#E2E8F0] text-sm">
            {logs.map((l) => (
              <div key={l.id} className="py-2.5 flex items-center justify-between">
                <div>
                  <span className="font-mono text-xs font-semibold text-[#2563EB]">{l.action}</span>
                  <span className="ml-2 text-xs text-[#64748B]">({l.resourceType})</span>
                </div>
                <span className="text-xs text-[#64748B]">{new Date(l.createdAt).toLocaleString()}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
