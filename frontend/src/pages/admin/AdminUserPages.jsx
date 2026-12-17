import React, { useEffect, useState, useCallback } from "react";
import { Plus, Upload, Pencil, Trash2 } from "lucide-react";
import api from "../../services/api";
import { useToast } from "../../context/ToastContext";
import PageHeader from "../../components/common/PageHeader";
import DataTable from "../../components/common/DataTable";
import { Modal } from "../../components/ui";

export function AdminStudents() {
  const { showToast } = useToast();
  const [students, setStudents] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [batches, setBatches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({
    fullName: "",
    email: "",
    password: "",
    registrationNumber: "",
    batchId: "",
    section: "A",
  });
  const [editing, setEditing] = useState(null);

  const load = useCallback(() => {
    setLoading(true);
    Promise.all([
      api.get("/admin/students?limit=100"),
      api.get("/departments?limit=100"),
      api.get("/batches?limit=100"),
    ])
      .then(([stuRes, deptRes, batchRes]) => {
        setStudents(stuRes.data.data || []);
        setDepartments(deptRes.data.data || []);
        setBatches(batchRes.data.data || []);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => { load(); }, [load]);

  const deptById = Object.fromEntries(departments.map((d) => [d.id, d]));
  const batchById = Object.fromEntries(batches.map((b) => [b.id, b]));

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await api.post("/admin/users", {
        ...form,
        batchId: form.batchId || null,
        role: "student",
      });
      showToast("Student account created", "success");
      setShowCreate(false);
      setForm({ fullName: "", email: "", password: "", registrationNumber: "", batchId: "", section: "A" });
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Failed to create student", "error");
    }
  };

  const handleUpdate = async (e) => {
    e.preventDefault();
    try {
      await api.patch(`/admin/users/${editing.userId}`, {
        fullName: editing.fullName,
        registrationNumber: editing.registrationNumber,
        batchId: editing.batchId || null,
        section: editing.section,
      });
      showToast("Student updated", "success");
      setEditing(null);
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Failed to update student", "error");
    }
  };

  const handleDelete = async (userId) => {
    if (!window.confirm("Delete or archive this student account?")) return;
    try {
      const res = await api.delete(`/admin/users/${userId}`);
      showToast(res.data.message || "Student removed", "success");
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Delete failed", "error");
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
        subtitle="Create, edit, import, activate/deactivate, and remove student accounts."
        actions={
          <>
            <label className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-[#DCE4E8] bg-white text-sm font-semibold text-[#172B36] cursor-pointer hover:bg-[#F4F7F9]">
              <Upload className="w-4 h-4" /> Bulk Import CSV/XLSX
              <input type="file" accept=".csv,.xlsx" onChange={handleImport} className="hidden" />
            </label>
            <button onClick={() => setShowCreate(!showCreate)} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] shadow-sm">
              <Plus className="w-4 h-4" /> Add Student
            </button>
          </>
        }
      />

      {showCreate && (
        <form onSubmit={handleCreate} className="ui-card p-5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div>
            <label className="ui-label">Full Name</label>
            <input required placeholder="Full Name" value={form.fullName} onChange={(e) => setForm({ ...form, fullName: e.target.value })} className="ui-input" />
          </div>
          <div>
            <label className="ui-label">Email</label>
            <input required type="email" placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="ui-input" />
          </div>
          <div>
            <label className="ui-label">Registration Number</label>
            <input placeholder="Registration Number" value={form.registrationNumber} onChange={(e) => setForm({ ...form, registrationNumber: e.target.value })} className="ui-input" />
          </div>
          <div>
            <label className="ui-label">Batch</label>
            <select
              required
              value={form.batchId}
              onChange={(e) => {
                const b = batchById[e.target.value];
                setForm({ ...form, batchId: e.target.value, section: b?.section || form.section });
              }}
              className="ui-input"
            >
              <option value="">Select Batch</option>
              {batches.map((b) => {
                const d = deptById[b.departmentId];
                return (
                  <option key={b.id} value={b.id}>
                    {b.name}{d ? ` — ${d.code}` : ""}{b.semesterNumber ? ` (Sem ${b.semesterNumber})` : ""}
                  </option>
                );
              })}
            </select>
          </div>
          <div>
            <label className="ui-label">Section</label>
            <input placeholder="A" value={form.section} onChange={(e) => setForm({ ...form, section: e.target.value })} className="ui-input" />
          </div>
          <div>
            <label className="ui-label">Password</label>
            <input required type="password" placeholder="Min 8 chars, upper, lower & digit" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="ui-input" />
          </div>
          <div className="sm:col-span-2 lg:col-span-3 flex justify-end gap-2 pt-2 border-t border-[#DCE4E8]">
            <button type="button" onClick={() => setShowCreate(false)} className="px-4 py-2 rounded-lg border border-[#DCE4E8] text-sm font-semibold">Cancel</button>
            <button type="submit" className="px-4 py-2 rounded-lg bg-[#0F766E] text-white text-sm font-semibold">Create</button>
          </div>
        </form>
      )}

      <DataTable
        loading={loading}
        data={students}
        columns={[
          { key: "registrationNumber", label: "Reg No", render: (r) => <span className="font-mono text-xs">{r.registrationNumber}</span> },
          { key: "fullName", label: "Name", render: (r) => <span className="font-semibold text-[#172B36]">{r.fullName}</span> },
          { key: "email", label: "Email" },
          { key: "batchId", label: "Batch", render: (r) => batchById[r.batchId]?.name || "—" },
          { key: "departmentId", label: "Department", render: (r) => deptById[r.departmentId]?.code || "—" },
          { key: "section", label: "Section", render: (r) => r.section || "A" },
          { key: "isActive", label: "Account", render: (r) => <span className={`text-xs font-semibold ${r.isActive ? "text-[#15803D]" : "text-[#DC2626]"}`}>{r.isActive ? "Active" : "Inactive"}</span> },
          {
            key: "actions",
            label: "Actions",
            render: (r) => (
              <div className="flex items-center gap-3">
                <button onClick={() => setEditing({ ...r })} title="Edit" className="text-[#0F766E] hover:underline inline-flex items-center gap-1 text-xs font-semibold">
                  <Pencil className="w-3.5 h-3.5" /> Edit
                </button>
                <button onClick={() => toggleStatus(r.userId, r.isActive)} className="text-xs font-semibold text-[#D97706] hover:underline">
                  {r.isActive ? "Deactivate" : "Activate"}
                </button>
                <button onClick={() => handleDelete(r.userId)} title="Delete" className="text-[#DC2626] hover:underline inline-flex items-center gap-1 text-xs font-semibold">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ),
          },
        ]}
      />

      <Modal open={!!editing} onClose={() => setEditing(null)} title="Edit Student">
        {editing && (
          <form onSubmit={handleUpdate} className="space-y-4">
            <div>
              <label className="ui-label">Full Name</label>
              <input required value={editing.fullName || ""} onChange={(e) => setEditing({ ...editing, fullName: e.target.value })} className="ui-input" />
            </div>
            <div>
              <label className="ui-label">Registration Number</label>
              <input value={editing.registrationNumber || ""} onChange={(e) => setEditing({ ...editing, registrationNumber: e.target.value })} className="ui-input" />
            </div>
            <div>
              <label className="ui-label">Batch</label>
              <select
                value={editing.batchId || ""}
                onChange={(e) => {
                  const b = batchById[e.target.value];
                  setEditing({ ...editing, batchId: e.target.value, section: b?.section || editing.section });
                }}
                className="ui-input"
              >
                <option value="">Select Batch</option>
                {batches.map((b) => {
                  const d = deptById[b.departmentId];
                  return (
                    <option key={b.id} value={b.id}>
                      {b.name}{d ? ` — ${d.code}` : ""}{b.semesterNumber ? ` (Sem ${b.semesterNumber})` : ""}
                    </option>
                  );
                })}
              </select>
            </div>
            <div>
              <label className="ui-label">Section</label>
              <input value={editing.section || "A"} onChange={(e) => setEditing({ ...editing, section: e.target.value })} className="ui-input" />
            </div>
            <div className="flex justify-end gap-2 pt-2 border-t border-[#DCE4E8]">
              <button type="button" onClick={() => setEditing(null)} className="px-4 py-2 rounded-md border border-[#DCE4E8] text-sm font-semibold">Cancel</button>
              <button type="submit" className="px-4 py-2 rounded-md bg-[#0F766E] text-white text-sm font-semibold">Save Changes</button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  );
}

export function AdminFaculty() {
  const { showToast } = useToast();
  const [faculty, setFaculty] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ fullName: "", email: "", password: "", employeeId: "" });
  const [editing, setEditing] = useState(null);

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

  const handleUpdate = async (e) => {
    e.preventDefault();
    try {
      await api.patch(`/admin/users/${editing.userId}`, {
        fullName: editing.fullName,
      });
      showToast("Faculty updated", "success");
      setEditing(null);
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Failed to update faculty", "error");
    }
  };

  const toggleStatus = async (userId, currentActive) => {
    await api.patch(`/admin/users/${userId}/status`, { isActive: !currentActive });
    showToast("Account status updated", "success");
    load();
  };

  const handleDelete = async (userId) => {
    if (!window.confirm("Delete or archive this faculty account?")) return;
    try {
      const res = await api.delete(`/admin/users/${userId}`);
      showToast(res.data.message || "Faculty removed", "success");
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Delete failed", "error");
    }
  };

  return (
    <div className="space-y-4">
      <PageHeader
        title="Faculty Management"
        subtitle="Create, edit, activate/deactivate, and remove faculty examiner accounts."
        actions={
          <button onClick={() => setShowCreate(!showCreate)} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] shadow-sm">
            <Plus className="w-4 h-4" /> Add Faculty
          </button>
        }
      />

      {showCreate && (
        <form onSubmit={handleCreate} className="ui-card p-5 grid grid-cols-1 sm:grid-cols-2 gap-4">
          <input required placeholder="Full Name" value={form.fullName} onChange={(e) => setForm({ ...form, fullName: e.target.value })} className="ui-input" />
          <input required type="email" placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="ui-input" />
          <input placeholder="Employee ID" value={form.employeeId} onChange={(e) => setForm({ ...form, employeeId: e.target.value })} className="ui-input" />
          <input required type="password" placeholder="Password (min 8 chars, upper, lower & digit)" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="ui-input" />
          <div className="sm:col-span-2 flex justify-end gap-2 pt-2 border-t border-[#DCE4E8]">
            <button type="button" onClick={() => setShowCreate(false)} className="px-4 py-2 rounded-lg border border-[#DCE4E8] text-sm font-semibold">Cancel</button>
            <button type="submit" className="px-4 py-2 rounded-lg bg-[#0F766E] text-white text-sm font-semibold">Create</button>
          </div>
        </form>
      )}

      <DataTable
        loading={loading}
        data={faculty}
        columns={[
          { key: "employeeId", label: "Employee ID", render: (r) => <span className="font-mono text-xs">{r.employeeId}</span> },
          { key: "fullName", label: "Name", render: (r) => <span className="font-semibold text-[#172B36]">{r.fullName}</span> },
          { key: "email", label: "Email" },
          { key: "isActive", label: "Status", render: (r) => <span className={`text-xs font-semibold ${r.isActive ? "text-[#15803D]" : "text-[#DC2626]"}`}>{r.isActive ? "Active" : "Inactive"}</span> },
          {
            key: "actions",
            label: "Actions",
            render: (r) => (
              <div className="flex items-center gap-3">
                <button onClick={() => setEditing({ ...r })} title="Edit" className="text-[#0F766E] hover:underline inline-flex items-center gap-1 text-xs font-semibold">
                  <Pencil className="w-3.5 h-3.5" /> Edit
                </button>
                <button onClick={() => toggleStatus(r.userId, r.isActive)} className="text-xs font-semibold text-[#D97706] hover:underline">
                  {r.isActive ? "Deactivate" : "Activate"}
                </button>
                <button onClick={() => handleDelete(r.userId)} title="Delete" className="text-[#DC2626] hover:underline inline-flex items-center gap-1 text-xs font-semibold">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ),
          },
        ]}
      />

      <Modal open={!!editing} onClose={() => setEditing(null)} title="Edit Faculty">
        {editing && (
          <form onSubmit={handleUpdate} className="space-y-4">
            <div>
              <label className="ui-label">Full Name</label>
              <input required value={editing.fullName || ""} onChange={(e) => setEditing({ ...editing, fullName: e.target.value })} className="ui-input" />
            </div>
            <div className="flex justify-end gap-2 pt-2 border-t border-[#DCE4E8]">
              <button type="button" onClick={() => setEditing(null)} className="px-4 py-2 rounded-md border border-[#DCE4E8] text-sm font-semibold">Cancel</button>
              <button type="submit" className="px-4 py-2 rounded-md bg-[#0F766E] text-white text-sm font-semibold">Save Changes</button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  );
}
