import React, { useEffect, useState } from "react";
import { Download, Sparkles, Bell } from "lucide-react";
import api from "../../services/api";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import PageHeader from "../../components/common/PageHeader";
import StatusBadge from "../../components/common/StatusBadge";
import { EmptyState } from "../../components/ui";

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
        <EmptyState
          icon={Sparkles}
          title="Insufficient Assessment Data"
          description="Complete examinations and receive published results to unlock personalized learning recommendations."
        />
      ) : (
        <div className="space-y-4">
          {recs.map((r, i) => (
            <div key={i} className="ui-card p-5 flex items-start gap-4">
              <div className="p-2.5 rounded-xl bg-[#0F766E]/10 text-[#0F766E] shrink-0"><Sparkles className="w-5 h-5" /></div>
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-bold text-sm text-[#172B36]">{r.topic}</span>
                  <span className="text-xs font-semibold px-2 py-0.5 rounded-md bg-[#0891B2]/15 text-[#0891B2]">Accuracy: {r.accuracy}%</span>
                </div>
                <p className="mt-1 text-sm font-medium text-[#172B36]">{r.recommendation}</p>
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
      <div className="ui-card p-6 max-w-xl">
        <h2 className="text-base font-bold text-[#172B36]">Performance Summary (CSV)</h2>
        <p className="mt-1 text-sm text-[#64748B]">Includes all your published examination scores, percentages, grades, and pass/fail status.</p>
        <button
          onClick={handleDownloadCsv}
          className="mt-4 inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] shadow-sm"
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
      <form onSubmit={submit} className="ui-card p-6 space-y-4 max-w-2xl">
        <div>
          <label className="ui-label">Request Category</label>
          <select value={category} onChange={(e) => setCategory(e.target.value)} className="ui-input">
            <option value="revaluation">Revaluation Request</option>
            <option value="result_clarification">Result Clarification</option>
            <option value="question_issue">Question Issue Report</option>
            <option value="technical_issue">Technical Issue</option>
            <option value="feedback">General Feedback</option>
          </select>
        </div>
        <div>
          <label className="ui-label">Description</label>
          <textarea rows={3} required value={message} onChange={(e) => setMessage(e.target.value)} className="ui-input" placeholder="Describe your request..." />
        </div>
        <button type="submit" className="px-5 py-2 rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E]">Submit Request</button>
      </form>

      <div className="ui-card p-6 space-y-3">
        <h2 className="text-base font-bold text-[#172B36]">My Requests</h2>
        {items.length === 0 ? <p className="text-sm text-[#64748B]">No requests submitted yet.</p> : items.map((it) => (
          <div key={it.id} className="p-4 rounded-xl border border-[#DCE4E8] bg-[#F4F7F9]/50 text-sm space-y-1">
            <div className="flex justify-between items-center"><span className="font-semibold capitalize">{it.category.replace("_", " ")}</span><StatusBadge status={it.status} /></div>
            <p className="text-[#64748B]">{it.message}</p>
            {it.facultyResponse && <p className="text-xs text-[#0F766E] font-medium"><strong>Faculty Response:</strong> {it.facultyResponse}</p>}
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
      {items.length === 0 ? (
        <EmptyState icon={Bell} title="No Notifications" description="You're all caught up." />
      ) : (
        <div className="ui-card divide-y divide-[#DCE4E8] overflow-hidden">
          {items.map((n) => (
            <div key={n.id} className={`p-4 flex items-center justify-between gap-4 ${n.isRead ? "" : "bg-[#0891B2]/10"}`}>
              <div>
                <p className="text-sm font-semibold text-[#172B36]">{n.title}</p>
                <p className="text-xs text-[#64748B] mt-0.5">{n.message}</p>
              </div>
              {!n.isRead && (
                <button onClick={() => markRead(n.id)} className="text-xs font-semibold text-[#0F766E] hover:underline shrink-0">Mark Read</button>
              )}
            </div>
          ))}
        </div>
      )}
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
      <form onSubmit={updateProfile} className="ui-card p-6 space-y-4">
        <h2 className="text-base font-bold text-[#172B36]">Account Information</h2>
        <div>
          <label className="ui-label">Full Name</label>
          <input value={fullName} onChange={(e) => setFullName(e.target.value)} className="ui-input" />
        </div>
        <div>
          <label className="ui-label">Email</label>
          <input value={user?.email || ""} disabled className="ui-input bg-[#F4F7F9] text-[#64748B]" />
        </div>
        <button type="submit" className="px-5 py-2 rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E]">Save Profile</button>
      </form>

      <form onSubmit={changePassword} className="ui-card p-6 space-y-4">
        <h2 className="text-base font-bold text-[#172B36]">Change Password</h2>
        <div>
          <label className="ui-label">Current Password</label>
          <input type="password" required value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} className="ui-input" />
        </div>
        <div>
          <label className="ui-label">New Password</label>
          <input type="password" required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="ui-input" />
        </div>
        <button type="submit" className="px-5 py-2 rounded-lg bg-[#172B36] text-white text-sm font-semibold hover:bg-[#0D655E]">Update Password</button>
      </form>
    </div>
  );
}
