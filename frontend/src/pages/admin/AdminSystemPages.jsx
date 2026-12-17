import React, { useEffect, useState } from "react";
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";
import { Download } from "lucide-react";
import api from "../../services/api";
import { useToast } from "../../context/ToastContext";
import PageHeader from "../../components/common/PageHeader";
import DataTable from "../../components/common/DataTable";
import StatusBadge from "../../components/common/StatusBadge";

export function AdminExaminations() {
  const [exams, setExams] = useState([]);
  useEffect(() => { api.get("/examinations?limit=50").then((res) => setExams(res.data.data || [])).catch(() => {}); }, []);
  return (
    <div>
      <PageHeader title="All Examinations" subtitle="System-wide overview of all examinations." />
      <DataTable
        data={exams}
        columns={[
          { key: "code", label: "Code" },
          { key: "title", label: "Title", render: (r) => <span className="font-semibold">{r.title}</span> },
          { key: "examinationType", label: "Type" },
          { key: "totalMarks", label: "Marks" },
          { key: "status", label: "Status", render: (r) => <StatusBadge status={r.status} /> },
        ]}
      />
    </div>
  );
}

export function AdminResults() {
  const [exams, setExams] = useState([]);
  const [selected, setSelected] = useState("");
  const [results, setResults] = useState([]);
  useEffect(() => {
    api.get("/examinations?limit=50").then((res) => {
      const list = res.data.data || [];
      setExams(list);
      if (list.length) setSelected(list[0].id);
    }).catch(() => {});
  }, []);
  useEffect(() => {
    if (selected) api.get(`/faculty/examinations/${selected}/results`).then((res) => setResults(res.data.data || [])).catch(() => {});
  }, [selected]);

  return (
    <div className="space-y-4">
      <PageHeader title="System Results" subtitle="Inspect results across examinations." />
      <select value={selected} onChange={(e) => setSelected(e.target.value)} className="px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg bg-white">
        {exams.map((e) => <option key={e.id} value={e.id}>{e.title} ({e.code})</option>)}
      </select>
      <DataTable
        data={results}
        columns={[
          { key: "studentName", label: "Student" },
          { key: "obtainedMarks", label: "Marks", render: (r) => `${r.obtainedMarks} / ${r.totalMarks}` },
          { key: "percentage", label: "Percentage", render: (r) => `${r.percentage}%` },
          { key: "status", label: "Status", render: (r) => <StatusBadge status={r.status} /> },
        ]}
      />
    </div>
  );
}

export function AdminAnalytics() {
  const [data, setData] = useState(null);
  useEffect(() => { api.get("/analytics/admin").then((res) => setData(res.data.data)).catch(() => {}); }, []);
  return (
    <div className="space-y-6">
      <PageHeader title="System Analytics" subtitle="Department-wise student participation and examination status breakdown." />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm">
          <h2 className="text-base font-bold mb-4">Students by Department</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.departmentParticipation || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="department" tick={{ fontSize: 11 }} />
                <YAxis />
                <Tooltip />
                <Bar dataKey="students" fill="#2563EB" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm">
          <h2 className="text-base font-bold mb-4">Examinations by Status</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.examinationStatusBreakdown || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="status" tick={{ fontSize: 11 }} />
                <YAxis />
                <Tooltip />
                <Bar dataKey="count" fill="#4F46E5" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}

export function AdminAIModels() {
  const { showToast } = useToast();
  const [info, setInfo] = useState(null);
  const load = () => api.get("/admin/models").then((res) => setInfo(res.data.data)).catch(() => {});
  useEffect(() => { load(); }, []);
  const status = info?.status || {};
  const metrics = info?.report?.metrics;
  const history = info?.report?.registry?.history || [];

  const activate = async (version) => {
    try {
      await api.post(`/admin/models/${version}/activate`);
      showToast(`Activated model ${version}`, "success");
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Activation failed", "error");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="AI Model Management" subtitle="Monitor local Joblib Random Forest difficulty model, training metrics, and fallback status." />
      <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm space-y-3 text-sm">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold">Question Difficulty Predictor</h2>
          <StatusBadge status={status.available ? "Approved" : "Pending Review"} />
        </div>
        <p><strong>Mode:</strong> {status.mode}</p>
        <p><strong>Version:</strong> {status.version || "None (Rule-based fallback active)"}</p>
        <p className="text-[#64748B]">{status.message}</p>
        <p className="text-xs text-[#64748B]">
          To train the Random Forest model locally, place genuine faculty-labeled data at <code>backend/datasets/difficulty_labeled.csv</code> and run <code>python -m ai.train_model</code>.
        </p>
      </div>

      {metrics && (
        <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm text-sm space-y-2">
          <h3 className="font-bold">Actual Model Evaluation Metrics</h3>
          <p>Accuracy: <strong>{metrics.accuracy}</strong> • Macro F1: <strong>{metrics.macroF1}</strong></p>
          <p>Precision: <strong>{metrics.macroPrecision}</strong> • Recall: <strong>{metrics.macroRecall}</strong></p>
        </div>
      )}

      {history.length > 0 && (
        <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm text-sm space-y-3">
          <h3 className="font-bold">Registered Model Versions</h3>
          {history.map((m) => (
            <div key={m.version} className="flex items-center justify-between p-3 rounded-lg border border-[#E2E8F0]">
              <div>
                <p className="font-semibold">{m.version}</p>
                <p className="text-xs text-[#64748B]">Trained: {m.trainedAt}</p>
              </div>
              <button onClick={() => activate(m.version)} className="px-3 py-1.5 rounded-lg bg-[#2563EB] text-white text-xs font-semibold">
                Activate
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function AdminReports() {
  const download = async (type) => {
    const res = await api.get(`/reports/admin/export?type=${type}`, { responseType: "blob" });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement("a");
    a.href = url;
    a.download = `admin_${type}_report.csv`;
    a.click();
  };

  return (
    <div>
      <PageHeader title="Administrative Reports" subtitle="Download system-wide CSV exports." />
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 max-w-2xl">
        <button onClick={() => download("students")} className="bg-white border border-[#E2E8F0] rounded-xl p-5 text-left hover:bg-slate-50 shadow-sm">
          <p className="font-bold text-[#0F172A] flex items-center gap-2"><Download className="w-4 h-4 text-[#2563EB]" /> Student Enrollment Report</p>
          <p className="text-xs text-[#64748B] mt-1">Export all registered students and account status.</p>
        </button>
        <button onClick={() => download("examinations")} className="bg-white border border-[#E2E8F0] rounded-xl p-5 text-left hover:bg-slate-50 shadow-sm">
          <p className="font-bold text-[#0F172A] flex items-center gap-2"><Download className="w-4 h-4 text-[#2563EB]" /> Examinations Report</p>
          <p className="text-xs text-[#64748B] mt-1">Export all examinations, types, marks, and status.</p>
        </button>
      </div>
    </div>
  );
}

export function AdminAuditLogs() {
  const [logs, setLogs] = useState([]);
  useEffect(() => { api.get("/admin/audit-logs").then((res) => setLogs(res.data.data || [])).catch(() => {}); }, []);
  return (
    <div>
      <PageHeader title="Audit Logs" subtitle="Immutable log of authentication, examination, evaluation, and administrative actions." />
      <DataTable
        data={logs}
        columns={[
          { key: "action", label: "Action", render: (r) => <span className="font-mono text-xs font-semibold">{r.action}</span> },
          { key: "resourceType", label: "Resource" },
          { key: "outcome", label: "Outcome" },
          { key: "createdAt", label: "Timestamp", render: (r) => new Date(r.createdAt).toLocaleString() },
        ]}
      />
    </div>
  );
}

export function AdminSystemHealth() {
  const [health, setHealth] = useState(null);
  useEffect(() => { api.get("/admin/health").then((res) => setHealth(res.data.data)).catch(() => {}); }, []);
  return (
    <div>
      <PageHeader title="System Health Monitoring" subtitle="Live backend, MongoDB, and AI model connectivity status." />
      <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm space-y-3 text-sm max-w-xl">
        <p><strong>MongoDB Status:</strong> {health?.database?.connected ? "Connected" : `Disconnected (${health?.database?.message || "checking..."})`}</p>
        <p><strong>AI Model Mode:</strong> {health?.aiModel?.mode || "rule_based_fallback"}</p>
        <p><strong>Environment:</strong> {health?.environment || "development"}</p>
      </div>
    </div>
  );
}

export function AdminSettings() {
  const { showToast } = useToast();
  const [institutionName, setInstitutionName] = useState("ExamAI Demo University");
  useEffect(() => {
    api.get("/admin/settings").then((res) => {
      const found = (res.data.data || []).find((s) => s.key === "institutionName");
      if (found) setInstitutionName(found.value);
    }).catch(() => {});
  }, []);

  const save = async (e) => {
    e.preventDefault();
    await api.patch("/admin/settings", { institutionName });
    showToast("Settings saved", "success");
  };

  return (
    <div>
      <PageHeader title="System Settings" subtitle="Configure platform-wide institution settings." />
      <form onSubmit={save} className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm max-w-lg space-y-4">
        <div>
          <label className="block text-xs font-semibold mb-1">Institution Name</label>
          <input value={institutionName} onChange={(e) => setInstitutionName(e.target.value)} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
        </div>
        <button type="submit" className="px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-semibold">Save Settings</button>
      </form>
    </div>
  );
}
