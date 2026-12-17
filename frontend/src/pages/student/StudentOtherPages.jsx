import React, { useEffect, useState } from "react";
import { Download, Sparkles } from "lucide-react";
import api from "../../services/api";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import PageHeader from "../../components/common/PageHeader";
import StatusBadge from "../../components/common/StatusBadge";

export function StudentRecommendations() {
  const [recs, setRecs] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/recommendations")
      .then((res) => setRecs(res.data.data || []))
      .catch(() => setRecs([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <PageHeader title="Personalized Learning Recommendations" subtitle="Explainable recommendations generated from your actual assessment history." />
      {loading ? (
        <div className="p-6 text-sm text-[#64748B]">Analyzing assessment history...</div>
      ) : recs.length === 0 ? (
        <div className="bg-white border border-[#E2E8F0] rounded-xl p-8 text-center text-sm text-[#64748B]">
          Insufficient published assessment data yet. Complete examinations to receive personalized recommendations.
        </div>
      ) : (
        <div className="space-y-4">
          {recs.map((r, i) => (
            <div key={i} className="bg-white border border-[#E2E8F0] rounded-xl p-5 shadow-sm flex items-start gap-4">
              <div className="p-2.5 rounded-lg bg-indigo-50 text-[#4F46E5]"><Sparkles className="w-5 h-5" /></div>
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-bold text-sm text-[#0F172A]">{r.topic}</span>
                  <span className="text-xs px-2 py-0.5 rounded-full bg-slate-100 text-[#64748B]">Accuracy: {r.accuracy}%</span>
                </div>
                <p className="mt-1 text-sm font-medium text-[#0F172A]">{r.recommendation}</p>
                <p className="mt-1 text-xs text-[#64748B]">Why: {r.reason}</p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function StudentReports() {
  const handleDownloadCsv = async () => {
    const res = await api.get("/reports/student/performance", { responseType: "blob" });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement("a");
    a.href = url;
    a.download = "student_performance_report.csv";
    a.click();
  };

  return (
    <div>
      <PageHeader title="Student Reports" subtitle="Download your academic performance reports." />
      <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm max-w-xl">
        <h2 className="text-base font-bold text-[#0F172A]">Performance Summary (CSV)</h2>
        <p className="mt-1 text-sm text-[#64748B]">Includes all your published examination scores, percentages, grades, and pass/fail status.</p>
        <button
          onClick={handleDownloadCsv}
          className="mt-4 inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-semibold hover:bg-blue-700"
        >
          <Download className="w-4 h-4" /> Download CSV Report
        </button>
      </div>
    </div>
  );
}

export function StudentFeedback() {
  const { showToast } = useToast();
  const [items, setItems] = useState([]);
  const [category, setCategory] = useState("revaluation");
  const [message, setMessage] = useState("");

  const load = () => {
    api.get("/feedback/my").then((res) => setItems(res.data.data || [])).catch(() => {});
  };
  useEffect(() => { load(); }, []);

  const submit = async (e) => {
    e.preventDefault();
    try {
      await api.post("/feedback", { category, message });
      showToast("Request submitted", "success");
      setMessage("");
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Failed to submit", "error");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Feedback & Revaluation Requests" subtitle="Submit revaluation requests, question issues, or examination feedback." />
      <form onSubmit={submit} className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm space-y-4 max-w-2xl">
        <div>
          <label className="block text-xs font-semibold mb-1">Request Category</label>
          <select value={category} onChange={(e) => setCategory(e.target.value)} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg">
            <option value="revaluation">Revaluation Request</option>
            <option value="result_clarification">Result Clarification</option>
            <option value="question_issue">Question Issue Report</option>
            <option value="technical_issue">Technical Issue</option>
            <option value="feedback">General Feedback</option>
          </select>
        </div>
        <div>
          <label className="block text-xs font-semibold mb-1">Description</label>
          <textarea rows={3} required value={message} onChange={(e) => setMessage(e.target.value)} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" placeholder="Describe your request..." />
        </div>
        <button type="submit" className="px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-semibold">Submit Request</button>
      </form>

      <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm space-y-3">
        <h2 className="text-base font-bold">My Requests</h2>
        {items.length === 0 ? <p className="text-sm text-[#64748B]">No requests submitted yet.</p> : items.map((it) => (
          <div key={it.id} className="p-4 rounded-lg border border-[#E2E8F0] text-sm space-y-1">
            <div className="flex justify-between"><span className="font-semibold capitalize">{it.category.replace("_", " ")}</span><StatusBadge status={it.status} /></div>
            <p className="text-[#64748B]">{it.message}</p>
            {it.facultyResponse && <p className="text-xs text-[#2563EB]"><strong>Faculty Response:</strong> {it.facultyResponse}</p>}
          </div>
        ))}
      </div>
    </div>
  );
}

export function StudentNotifications() {
  const [items, setItems] = useState([]);
  const load = () => api.get("/notifications").then((res) => setItems(res.data.data || [])).catch(() => {});
  useEffect(() => { load(); }, []);

  const markRead = async (id) => {
    await api.patch(`/notifications/${id}/read`);
    load();
  };

  return (
    <div>
      <PageHeader title="Notifications" subtitle="Examination alerts, result publications, and updates." />
      <div className="bg-white border border-[#E2E8F0] rounded-xl divide-y divide-[#E2E8F0] shadow-sm">
        {items.length === 0 ? <p className="p-6 text-sm text-[#64748B] text-center">No notifications.</p> : items.map((n) => (
          <div key={n.id} className={`p-4 flex items-center justify-between ${n.isRead ? "" : "bg-blue-50/40"}`}>
            <div>
              <p className="text-sm font-semibold text-[#0F172A]">{n.title}</p>
              <p className="text-xs text-[#64748B] mt-0.5">{n.message}</p>
            </div>
            {!n.isRead && (
              <button onClick={() => markRead(n.id)} className="text-xs font-semibold text-[#2563EB] hover:underline">Mark Read</button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const { showToast } = useToast();
  const [fullName, setFullName] = useState(user?.fullName || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");

  const updateProfile = async (e) => {
    e.preventDefault();
    try {
      await api.patch("/auth/profile", { fullName });
      await refreshUser();
      showToast("Profile updated", "success");
    } catch (err) {
      showToast(err.response?.data?.message || "Update failed", "error");
    }
  };

  const changePassword = async (e) => {
    e.preventDefault();
    try {
      await api.post("/auth/change-password", { currentPassword, newPassword });
      showToast("Password changed successfully", "success");
      setCurrentPassword("");
      setNewPassword("");
    } catch (err) {
      showToast(err.response?.data?.message || "Password change failed", "error");
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <PageHeader title="My Profile" subtitle="Manage your account details and password." />
      <form onSubmit={updateProfile} className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm space-y-4">
        <h2 className="text-base font-bold">Account Information</h2>
        <div>
          <label className="block text-xs font-semibold mb-1">Full Name</label>
          <input value={fullName} onChange={(e) => setFullName(e.target.value)} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
        </div>
        <div>
          <label className="block text-xs font-semibold mb-1">Email</label>
          <input value={user?.email || ""} disabled className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg bg-slate-50 text-[#64748B]" />
        </div>
        <button type="submit" className="px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-semibold">Save Profile</button>
      </form>

      <form onSubmit={changePassword} className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm space-y-4">
        <h2 className="text-base font-bold">Change Password</h2>
        <div>
          <label className="block text-xs font-semibold mb-1">Current Password</label>
          <input type="password" required value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
        </div>
        <div>
          <label className="block text-xs font-semibold mb-1">New Password</label>
          <input type="password" required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
        </div>
        <button type="submit" className="px-4 py-2 rounded-lg bg-[#0F172A] text-white text-sm font-semibold">Update Password</button>
      </form>
    </div>
  );
}
