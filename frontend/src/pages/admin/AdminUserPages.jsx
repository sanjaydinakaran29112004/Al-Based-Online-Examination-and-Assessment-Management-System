import React, { useEffect, useState, useCallback } from "react";
import { Plus, Upload } from "lucide-react";
import api from "../../services/api";
import { useToast } from "../../context/ToastContext";
import PageHeader from "../../components/common/PageHeader";
import DataTable from "../../components/common/DataTable";

export function AdminStudents() {
  const { showToast } = useToast();
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ fullName: "", email: "", password: "", registrationNumber: "" });

  const load = useCallback(() => {
    setLoading(true);
    api.get("/admin/students?limit=100").then((res) => setStudents(res.data.data || [])).catch(() => {}).finally(() => setLoading(false));
  }, []);

  useEffect(() => { load(); }, [load]);

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await api.post("/admin/users", { ...form, role: "student" });
      showToast("Student account created", "success");
      setShowCreate(false);
      setForm({ fullName: "", email: "", password: "", registrationNumber: "" });
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Failed to create student", "error");
    }
  };

  const handleImport = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    try {
      const res = await api.post("/admin/students/import", fd, { headers: { "Content-Type": "multipart/form-data" } });
      showToast(`Imported ${res.data.data.created} students`, "success");
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Import failed", "error");
    }
  };

  const toggleStatus = async (userId, currentActive) => {
    await api.patch(`/admin/users/${userId}/status`, { isActive: !currentActive });
    showToast("Account status updated", "success");
    load();
  };

  return (
    <div className="space-y-4">
      <PageHeader
        title="Student Management"
        subtitle="Create, import, and manage student accounts."
        actions={
          <>
            <label className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-[#E2E8F0] bg-white text-sm font-medium cursor-pointer">
              <Upload className="w-4 h-4" /> Bulk Import CSV/XLSX
              <input type="file" accept=".csv,.xlsx" onChange={handleImport} className="hidden" />
            </label>
            <button onClick={() => setShowCreate(!showCreate)} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-semibold">
              <Plus className="w-4 h-4" /> Add Student
            </button>
          </>
        }
      />

      {showCreate && (
        <form onSubmit={handleCreate} className="bg-white border border-[#E2E8F0] rounded-xl p-5 shadow-sm grid grid-cols-1 sm:grid-cols-2 gap-4">
          <input required placeholder="Full Name" value={form.fullName} onChange={(e) => setForm({ ...form, fullName: e.target.value })} className="px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
          <input required type="email" placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
          <input placeholder="Registration Number" value={form.registrationNumber} onChange={(e) => setForm({ ...form, registrationNumber: e.target.value })} className="px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
          <input required type="password" placeholder="Password (min 8 chars)" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
          <div className="sm:col-span-2 flex justify-end gap-2">
            <button type="button" onClick={() => setShowCreate(false)} className="px-4 py-2 rounded-lg border border-[#E2E8F0] text-sm">Cancel</button>
            <button type="submit" className="px-4 py-2 rounded-lg bg-[#16A34A] text-white text-sm font-semibold">Create</button>
          </div>
        </form>
      )}

      <DataTable
        loading={loading}
        data={students}
        columns={[
          { key: "registrationNumber", label: "Reg No" },
          { key: "fullName", label: "Name", render: (r) => <span className="font-semibold">{r.fullName}</span> },
          { key: "email", label: "Email" },
          { key: "isActive", label: "Account", render: (r) => <span className={`text-xs font-semibold ${r.isActive ? "text-[#16A34A]" : "text-[#DC2626]"}`}>{r.isActive ? "Active" : "Inactive"}</span> },
          {
            key: "actions",
            label: "Action",
            render: (r) => (
              <button onClick={() => toggleStatus(r.userId, r.isActive)} className="text-xs font-semibold text-[#2563EB] hover:underline">
                {r.isActive ? "Deactivate" : "Activate"}
              </button>
            ),
          },
        ]}
      />
    </div>
  );
}

export function AdminFaculty() {
  const { showToast } = useToast();
  const [faculty, setFaculty] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ fullName: "", email: "", password: "", employeeId: "" });

  const load = useCallback(() => {
    setLoading(true);
    api.get("/admin/faculty?limit=100").then((res) => setFaculty(res.data.data || [])).catch(() => {}).finally(() => setLoading(false));
  }, []);

  useEffect(() => { load(); }, [load]);

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await api.post("/admin/users", { ...form, role: "faculty" });
      showToast("Faculty account created", "success");
      setShowCreate(false);
      setForm({ fullName: "", email: "", password: "", employeeId: "" });
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Failed to create faculty", "error");
    }
  };

  return (
    <div className="space-y-4">
      <PageHeader
        title="Faculty Management"
        subtitle="Create and manage faculty examiner accounts."
        actions={
          <button onClick={() => setShowCreate(!showCreate)} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-semibold">
            <Plus className="w-4 h-4" /> Add Faculty
          </button>
        }
      />

      {showCreate && (
        <form onSubmit={handleCreate} className="bg-white border border-[#E2E8F0] rounded-xl p-5 shadow-sm grid grid-cols-1 sm:grid-cols-2 gap-4">
          <input required placeholder="Full Name" value={form.fullName} onChange={(e) => setForm({ ...form, fullName: e.target.value })} className="px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
          <input required type="email" placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
          <input placeholder="Employee ID" value={form.employeeId} onChange={(e) => setForm({ ...form, employeeId: e.target.value })} className="px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
          <input required type="password" placeholder="Password (min 8 chars)" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg" />
          <div className="sm:col-span-2 flex justify-end gap-2">
            <button type="button" onClick={() => setShowCreate(false)} className="px-4 py-2 rounded-lg border border-[#E2E8F0] text-sm">Cancel</button>
            <button type="submit" className="px-4 py-2 rounded-lg bg-[#16A34A] text-white text-sm font-semibold">Create</button>
          </div>
        </form>
      )}

      <DataTable
        loading={loading}
        data={faculty}
        columns={[
          { key: "employeeId", label: "Employee ID" },
          { key: "fullName", label: "Name", render: (r) => <span className="font-semibold">{r.fullName}</span> },
          { key: "email", label: "Email" },
          { key: "isActive", label: "Status", render: (r) => <span className={`text-xs font-semibold ${r.isActive ? "text-[#16A34A]" : "text-[#DC2626]"}`}>{r.isActive ? "Active" : "Inactive"}</span> },
        ]}
      />
    </div>
  );
}
