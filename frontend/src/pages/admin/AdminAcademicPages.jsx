import React, { useEffect, useState, useCallback } from "react";
import { Plus, Pencil, Trash2 } from "lucide-react";
import api from "../../services/api";
import { useToast } from "../../context/ToastContext";
import PageHeader from "../../components/common/PageHeader";
import DataTable from "../../components/common/DataTable";
import StatusBadge from "../../components/common/StatusBadge";

const DEGREE_TYPES = ["B.E.", "B.Tech.", "B.Sc.", "B.C.A.", "M.E.", "M.Tech.", "M.Sc.", "M.C.A.", "M.B.A.", "Ph.D."];

function AcademicCrudPage({ title, subtitle, endpoint, columns, fields, searchEnabled = true }) {
  const { showToast } = useToast();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [formData, setFormData] = useState({});

  const load = useCallback(() => {
    setLoading(true);
    const q = searchEnabled && search ? `?search=${encodeURIComponent(search)}` : "";
    api.get(`${endpoint}${q}`)
      .then((res) => setItems(res.data.data || []))
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }, [endpoint, search, searchEnabled]);

  useEffect(() => { load(); }, [load]);

  const openCreate = () => {
    setEditingId(null);
    setFormData({});
    setShowForm(true);
  };

  const openEdit = (row) => {
    const next = { ...row };
    if (Array.isArray(next.topics)) {
      next.topics = next.topics.join(", ");
    }
    if (Array.isArray(next.facultyIds) && next.facultyIds.length > 0) {
      next.facultyId = next.facultyIds[0];
    }
    if (next.semesterNumber !== undefined && next.semesterNumber !== null) {
      next.semesterNumber = String(next.semesterNumber);
    }
    setEditingId(row.id);
    setFormData(next);
    setShowForm(true);
  };

  const handleDelete = async (row) => {
    if (!window.confirm(`Delete this ${title.toLowerCase()} record?`)) return;
    try {
      await api.delete(`${endpoint}/${row.id}`);
      showToast(`${title} record deleted`, "success");
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Cannot delete record", "error");
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const payload = { ...formData };
      if (payload.topics && typeof payload.topics === "string") {
        payload.topics = payload.topics.split(",").map((s) => s.trim()).filter(Boolean);
      }
      if (payload.facultyId) {
        payload.facultyIds = [payload.facultyId];
        delete payload.facultyId;
      }
      if (editingId) {
        await api.patch(`${endpoint}/${editingId}`, payload);
        showToast(`${title} record updated`, "success");
      } else {
        await api.post(endpoint, payload);
        showToast(`${title} record created`, "success");
      }
      setShowForm(false);
      setEditingId(null);
      setFormData({});
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Failed to save record", "error");
    }
  };

  const fullColumns = [
    ...columns,
    {
      key: "_crud_actions",
      label: "Actions",
      render: (r) => (
        <div className="flex items-center gap-2">
          <button onClick={() => openEdit(r)} title="Edit" className="p-1.5 rounded border border-[#DCE4E8] text-[#0F766E] hover:bg-[#F4F7F9]">
            <Pencil className="w-3.5 h-3.5" />
          </button>
          <button onClick={() => handleDelete(r)} title="Delete" className="p-1.5 rounded border border-[#DCE4E8] text-[#DC2626] hover:bg-[#F4F7F9]">
            <Trash2 className="w-3.5 h-3.5" />
          </button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <PageHeader
        title={title}
        subtitle={subtitle}
        actions={
          <button onClick={openCreate} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] shadow-sm">
            <Plus className="w-4 h-4" /> Add New
          </button>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit} className="ui-card p-5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {fields.map((f) => (
            <div key={f.name}>
              <label className="ui-label">{f.label}</label>
              {f.type === "select" ? (
                <select
                  required={f.required}
                  value={formData[f.name] || ""}
                  onChange={(e) => setFormData({ ...formData, [f.name]: e.target.value })}
                  className="ui-input"
                >
                  <option value="">Select {f.label}</option>
                  {(f.options || []).map((opt) => (
                    <option key={opt.value} value={opt.value}>{opt.label}</option>
                  ))}
                </select>
              ) : (
                <input
                  type={f.type || "text"}
                  required={f.required}
                  value={formData[f.name] || ""}
                  onChange={(e) => setFormData({ ...formData, [f.name]: e.target.value })}
                  placeholder={f.placeholder || ""}
                  className="ui-input"
                />
              )}
            </div>
          ))}
          <div className="sm:col-span-2 lg:col-span-3 flex justify-end gap-2 pt-2 border-t border-[#DCE4E8]">
            <button type="button" onClick={() => { setShowForm(false); setEditingId(null); }} className="px-4 py-2 rounded-lg border border-[#DCE4E8] text-sm font-semibold">Cancel</button>
            <button type="submit" className="px-4 py-2 rounded-lg bg-[#0891B2] text-white text-sm font-semibold hover:bg-[#0E7490]">
              {editingId ? "Update" : "Save"}
            </button>
          </div>
        </form>
      )}

      <DataTable
        columns={fullColumns}
        data={items}
        loading={loading}
        searchValue={searchEnabled ? search : undefined}
        onSearchChange={searchEnabled ? setSearch : undefined}
      />
    </div>
  );
}

function useLookup(endpoint, mapLabel) {
  const [list, setList] = useState([]);
  useEffect(() => {
    api.get(`${endpoint}${endpoint.includes("?") ? "&" : "?"}limit=100`)
      .then((res) => setList(res.data.data || []))
      .catch(() => setList([]));
  }, [endpoint]);
  const options = list.map((item) => ({ value: item.id, label: mapLabel(item) }));
  const byId = Object.fromEntries(list.map((item) => [item.id, item]));
  return { list, options, byId };
}

function useDepartmentOptions() {
  return useLookup("/departments", (d) => `${d.code} — ${d.name}${d.degreeType ? ` (${d.degreeType})` : ""}`).options;
}

export function AdminDepartments() {
  const { showToast } = useToast();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [semestersEdited, setSemestersEdited] = useState(false);
  const [formData, setFormData] = useState({
    name: "",
    code: "",
    degreeType: "B.Tech.",
    durationYears: 4,
    totalSemesters: 8,
    description: "",
    isActive: true,
  });

  const load = useCallback(() => {
    setLoading(true);
    const q = search ? `?search=${encodeURIComponent(search)}` : "";
    api.get(`/departments${q}`)
      .then((res) => setItems(res.data.data || []))
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }, [search]);

  useEffect(() => { load(); }, [load]);

  const openCreate = () => {
    setEditingId(null);
    setSemestersEdited(false);
    setFormData({
      name: "",
      code: "",
      degreeType: "B.Tech.",
      durationYears: 4,
      totalSemesters: 8,
      description: "",
      isActive: true,
    });
    setShowForm(true);
  };

  const openEdit = (dept) => {
    const dur = dept.durationYears ?? 4;
    const sems = dept.totalSemesters ?? dur * 2;
    setEditingId(dept.id);
    setSemestersEdited(true);
    setFormData({
      name: dept.name || "",
      code: dept.code || "",
      degreeType: dept.degreeType || "B.Tech.",
      durationYears: dur,
      totalSemesters: sems,
      description: dept.description || "",
      isActive: dept.isActive !== false,
    });
    setShowForm(true);
  };

  const handleDurationChange = (val) => {
    const num = Number(val);
    const next = { ...formData, durationYears: val };
    if (!semestersEdited && !Number.isNaN(num) && num > 0) {
      next.totalSemesters = Math.round(num * 2);
    }
    setFormData(next);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        ...formData,
        durationYears: Number(formData.durationYears),
        totalSemesters: Number(formData.totalSemesters),
        isActive: Boolean(formData.isActive),
      };
      if (editingId) {
        await api.patch(`/departments/${editingId}`, payload);
        showToast("Department updated", "success");
      } else {
        await api.post("/departments", payload);
        showToast("Department created", "success");
      }
      setShowForm(false);
      setEditingId(null);
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Failed to save department", "error");
    }
  };

  const handleArchive = async (dept) => {
    try {
      await api.delete(`/departments/${dept.id}`);
      showToast("Department archived", "success");
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Cannot archive department", "error");
    }
  };

  return (
    <div className="space-y-4">
      <PageHeader
        title="Department Management"
        subtitle="Manage academic departments, degree types, course durations, and semester structure."
        actions={
          <button onClick={openCreate} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] shadow-sm">
            <Plus className="w-4 h-4" /> Add Department
          </button>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit} className="ui-card p-5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div>
            <label className="ui-label">Department Name</label>
            <input
              type="text"
              required
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              placeholder="Computer Science and Engineering"
              className="ui-input"
            />
          </div>
          <div>
            <label className="ui-label">Department Code</label>
            <input
              type="text"
              required
              value={formData.code}
              onChange={(e) => setFormData({ ...formData, code: e.target.value.toUpperCase() })}
              placeholder="CSE"
              className="ui-input"
            />
          </div>
          <div>
            <label className="ui-label">Degree Type</label>
            <select
              value={formData.degreeType}
              onChange={(e) => setFormData({ ...formData, degreeType: e.target.value })}
              className="ui-input"
            >
              {DEGREE_TYPES.map((deg) => (
                <option key={deg} value={deg}>{deg}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="ui-label">Course Duration (Years)</label>
            <input
              type="number"
              min="1"
              max="10"
              required
              value={formData.durationYears}
              onChange={(e) => handleDurationChange(e.target.value)}
              className="ui-input"
            />
          </div>
          <div>
            <label className="ui-label">Total Semesters</label>
            <input
              type="number"
              min="1"
              max="20"
              required
              value={formData.totalSemesters}
              onChange={(e) => {
                setSemestersEdited(true);
                setFormData({ ...formData, totalSemesters: e.target.value });
              }}
              className="ui-input"
            />
          </div>
          <div>
            <label className="ui-label">Status</label>
            <select
              value={formData.isActive ? "active" : "inactive"}
              onChange={(e) => setFormData({ ...formData, isActive: e.target.value === "active" })}
              className="ui-input"
            >
              <option value="active">Active</option>
              <option value="inactive">Inactive</option>
            </select>
          </div>
          <div className="sm:col-span-2 lg:col-span-3">
            <label className="ui-label">Description</label>
            <input
              type="text"
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              placeholder="Brief academic department overview"
              className="ui-input"
            />
          </div>
          <div className="sm:col-span-2 lg:col-span-3 flex justify-end gap-2 pt-2 border-t border-[#DCE4E8]">
            <button type="button" onClick={() => { setShowForm(false); setEditingId(null); }} className="px-4 py-2 rounded-lg border border-[#DCE4E8] text-sm font-semibold">Cancel</button>
            <button type="submit" className="px-4 py-2 rounded-lg bg-[#0891B2] text-white text-sm font-semibold hover:bg-[#0E7490]">
              {editingId ? "Update Department" : "Save Department"}
            </button>
          </div>
        </form>
      )}

      <DataTable
        columns={[
          { key: "code", label: "Code", render: (r) => <span className="font-mono text-xs font-semibold text-[#0F766E]">{r.code}</span> },
          {
            key: "name",
            label: "Department Name",
            render: (r) => (
              <div>
                <div className="font-semibold text-[#172B36]">{r.name}</div>
                {Array.isArray(r.programmes) && r.programmes.length > 0 && (
                  <div className="text-xs text-[#64748B] mt-0.5">
                    Programmes: {r.programmes.map((p) => p.name || p.code).join(", ")}
                  </div>
                )}
              </div>
            ),
          },
          { key: "degreeType", label: "Degree Type", render: (r) => r.degreeType || "B.Tech." },
          { key: "durationYears", label: "Duration", render: (r) => `${r.durationYears ?? 4} Years` },
          {
            key: "totalSemesters",
            label: "Semesters",
            render: (r) => {
              const total = r.totalSemesters ?? ((r.durationYears ?? 4) * 2);
              return <span>{total} <span className="text-xs text-[#64748B]">(Sem 1–{total})</span></span>;
            },
          },
          { key: "isActive", label: "Status", render: (r) => <StatusBadge status={r.isActive ? "Approved" : "Archived"} /> },
          {
            key: "actions",
            label: "Actions",
            render: (r) => (
              <div className="flex items-center gap-2">
                <button onClick={() => openEdit(r)} title="Edit" className="p-1.5 rounded border border-[#DCE4E8] text-[#0F766E] hover:bg-[#F4F7F9]">
                  <Pencil className="w-3.5 h-3.5" />
                </button>
                {r.isActive && (
                  <button onClick={() => handleArchive(r)} title="Delete" className="p-1.5 rounded border border-[#DCE4E8] text-[#DC2626] hover:bg-[#F4F7F9]">
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            ),
          },
        ]}
        data={items}
        loading={loading}
        searchValue={search}
        onSearchChange={setSearch}
      />
    </div>
  );
}

export function AdminAcademicYears() {
  const { showToast } = useToast();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [formData, setFormData] = useState({
    name: "",
    departmentId: "",
    batchName: "",
    batchIds: [],
    startDate: "",
    endDate: "",
    isActive: true,
  });

  const depts = useLookup("/departments", (d) => `${d.code} — ${d.name}`);
  const batches = useLookup("/batches", (b) => `${b.name}${b.section ? ` (Sec ${b.section})` : ""}`);

  const load = useCallback(() => {
    setLoading(true);
    const q = search ? `?search=${encodeURIComponent(search)}` : "";
    api.get(`/academic-years${q}`)
      .then((res) => setItems(res.data.data || []))
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }, [search]);

  useEffect(() => { load(); }, [load]);

  const openCreate = () => {
    setEditingId(null);
    setFormData({ name: "", departmentId: "", batchName: "", batchIds: [], startDate: "", endDate: "", isActive: true });
    setShowForm(true);
  };

  const openEdit = (ay) => {
    const linkedFromBatches = batches.list.filter((b) => b.academicYearId === ay.id).map((b) => b.id);
    const combinedBatchIds = Array.from(new Set([...(ay.batchIds || []), ...linkedFromBatches]));
    const firstBatchName = ay.batchName || (combinedBatchIds[0] ? batches.byId[combinedBatchIds[0]]?.name || "" : "");
    const extractYear = (val) => {
      const m = String(val || "").match(/(\d{4})/);
      return m ? m[1] : String(val || "");
    };
    setEditingId(ay.id);
    setFormData({
      name: ay.name || "",
      departmentId: ay.departmentId || "",
      batchName: firstBatchName,
      batchIds: combinedBatchIds,
      startDate: extractYear(ay.startDate),
      endDate: extractYear(ay.endDate),
      isActive: ay.isActive !== false,
    });
    setShowForm(true);
  };

  const toggleBatch = (batchId) => {
    setFormData((prev) => {
      const exists = prev.batchIds.includes(batchId);
      return {
        ...prev,
        batchIds: exists ? prev.batchIds.filter((id) => id !== batchId) : [...prev.batchIds, batchId],
      };
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const sy = String(formData.startDate || "").trim();
      const ey = String(formData.endDate || "").trim();
      const payload = {
        ...formData,
        name: `${sy}-${ey}`,
        startDate: sy,
        endDate: ey,
        departmentId: formData.departmentId || null,
        isActive: Boolean(formData.isActive),
      };
      if (editingId) {
        await api.patch(`/academic-years/${editingId}`, payload);
        showToast("Academic year updated", "success");
      } else {
        await api.post("/academic-years", payload);
        showToast("Academic year created", "success");
      }
      setShowForm(false);
      setEditingId(null);
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Failed to save academic year", "error");
    }
  };

  const visibleBatches = formData.departmentId
    ? batches.list.filter((b) => b.departmentId === formData.departmentId)
    : batches.list;

  return (
    <div className="space-y-4">
      <PageHeader
        title="Academic Years"
        subtitle="Manage institutional academic years and combine departments and batches."
        actions={
          <button onClick={openCreate} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] shadow-sm">
            <Plus className="w-4 h-4" /> Add New
          </button>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit} className="ui-card p-5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div>
            <label className="ui-label">Start Year</label>
            <input
              type="text"
              required
              value={formData.startDate}
              onChange={(e) => setFormData({ ...formData, startDate: e.target.value })}
              placeholder="2026"
              className="ui-input"
            />
          </div>
          <div>
            <label className="ui-label">End Year</label>
            <input
              type="text"
              required
              value={formData.endDate}
              onChange={(e) => setFormData({ ...formData, endDate: e.target.value })}
              placeholder="2027"
              className="ui-input"
            />
          </div>
          <div>
            <label className="ui-label">Department</label>
            <select
              value={formData.departmentId}
              onChange={(e) => setFormData({ ...formData, departmentId: e.target.value })}
              className="ui-input"
            >
              <option value="">All Departments</option>
              {depts.options.map((opt) => (
                <option key={opt.value} value={opt.value}>{opt.label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="ui-label">Status</label>
            <select
              value={formData.isActive ? "active" : "inactive"}
              onChange={(e) => setFormData({ ...formData, isActive: e.target.value === "active" })}
              className="ui-input"
            >
              <option value="active">Active</option>
              <option value="inactive">Inactive</option>
            </select>
          </div>
          <div>
            <label className="ui-label">Batch Name</label>
            <input
              type="text"
              list="academic-year-batches"
              value={formData.batchName}
              onChange={(e) => {
                const val = e.target.value;
                const matched = visibleBatches.find((b) => b.name.toLowerCase() === val.trim().toLowerCase());
                setFormData({
                  ...formData,
                  batchName: val,
                  batchIds: matched ? [matched.id] : [],
                });
              }}
              placeholder="e.g. CSE-2026-A"
              className="ui-input"
            />
            <datalist id="academic-year-batches">
              {visibleBatches.map((b) => (
                <option key={b.id} value={b.name} />
              ))}
            </datalist>
          </div>
          <div className="sm:col-span-2 lg:col-span-4 flex justify-end gap-2 pt-2 border-t border-[#DCE4E8]">
            <button type="button" onClick={() => { setShowForm(false); setEditingId(null); }} className="px-4 py-2 rounded-lg border border-[#DCE4E8] text-sm font-semibold">Cancel</button>
            <button type="submit" className="px-4 py-2 rounded-lg bg-[#0891B2] text-white text-sm font-semibold hover:bg-[#0E7490]">
              {editingId ? "Update" : "Save"}
            </button>
          </div>
        </form>
      )}

      <DataTable
        columns={[
          { key: "name", label: "Academic Year", render: (r) => <span className="font-semibold text-[#172B36]">{r.name}</span> },
          {
            key: "departmentId",
            label: "Department",
            render: (r) => {
              const d = depts.byId[r.departmentId];
              return d ? `${d.code} — ${d.name}` : <span className="text-[#64748B]">All Departments</span>;
            },
          },
          {
            key: "batches",
            label: "Batch Name",
            render: (r) => {
              if (r.batchName) return r.batchName;
              const linkedIds = Array.from(new Set([
                ...(r.batchIds || []),
                ...batches.list.filter((b) => b.academicYearId === r.id).map((b) => b.id),
              ]));
              if (linkedIds.length === 0) return <span className="text-xs text-[#64748B]">—</span>;
              return linkedIds.map((id) => batches.byId[id]?.name || id).join(", ");
            },
          },
          { key: "startDate", label: "Start Date" },
          { key: "endDate", label: "End Date" },
          { key: "isActive", label: "Status", render: (r) => <StatusBadge status={r.isActive !== false ? "Approved" : "Archived"} /> },
          {
            key: "actions",
            label: "Actions",
            render: (r) => (
              <div className="flex items-center gap-2">
                <button onClick={() => openEdit(r)} title="Edit" className="p-1.5 rounded border border-[#DCE4E8] text-[#0F766E] hover:bg-[#F4F7F9]">
                  <Pencil className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={async () => {
                    if (!window.confirm(`Delete academic year ${r.name}?`)) return;
                    try {
                      await api.delete(`/academic-years/${r.id}`);
                      showToast("Academic year deleted", "success");
                      load();
                    } catch (err) {
                      showToast(err.response?.data?.message || "Cannot delete academic year", "error");
                    }
                  }}
                  title="Delete"
                  className="p-1.5 rounded border border-[#DCE4E8] text-[#DC2626] hover:bg-[#F4F7F9]"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ),
          },
        ]}
        data={items}
        loading={loading}
        searchValue={search}
        onSearchChange={setSearch}
      />
    </div>
  );
}

export function AdminSubjects() {
  const depts = useLookup("/departments", (d) => `${d.code} — ${d.name}${d.degreeType ? ` (${d.degreeType})` : ""}`);
  const faculty = useLookup("/admin/faculty", (f) => `${f.fullName || "Faculty"} (${f.employeeId})`);
  const facultyOptions = faculty.list.map((f) => ({
    value: f.userId,
    label: `${f.fullName || "Faculty"} (${f.employeeId})`,
  }));
  const facultyByUserId = Object.fromEntries(faculty.list.map((f) => [f.userId, f]));
  const maxSems = Math.max(8, ...depts.list.map((d) => Number(d.totalSemesters || 8)));
  const semOptions = Array.from({ length: maxSems }, (_, i) => ({ value: String(i + 1), label: `Semester ${i + 1}` }));
  return (
    <AcademicCrudPage
      title="Subjects"
      subtitle="Manage subjects, credits, assigned faculty, and curriculum topics."
      endpoint="/subjects"
      columns={[
        { key: "code", label: "Code", render: (r) => <span className="font-mono text-xs font-semibold text-[#0F766E]">{r.code}</span> },
        { key: "name", label: "Subject Name", render: (r) => <span className="font-semibold text-[#172B36]">{r.name}</span> },
        { key: "departmentId", label: "Department", render: (r) => depts.byId[r.departmentId]?.code || r.departmentId },
        { key: "semesterNumber", label: "Semester", render: (r) => (r.semesterNumber ? `Sem ${r.semesterNumber}` : "—") },
        {
          key: "facultyIds",
          label: "Assigned Faculty",
          render: (r) => {
            const fids = r.facultyIds || [];
            if (fids.length === 0) return <span className="text-xs text-[#64748B]">Unassigned</span>;
            return fids.map((id) => facultyByUserId[id]?.fullName || id).join(", ");
          },
        },
        { key: "credits", label: "Credits" },
        { key: "topics", label: "Topics", render: (r) => (r.topics || []).join(", ") },
      ]}
      fields={[
        { name: "name", label: "Subject Name", required: true },
        { name: "code", label: "Subject Code", required: true },
        { name: "departmentId", label: "Department", type: "select", options: depts.options, required: true },
        { name: "semesterNumber", label: "Semester", type: "select", options: semOptions },
        { name: "facultyId", label: "Assign Faculty", type: "select", options: facultyOptions },
        { name: "credits", label: "Credits", type: "number" },
        { name: "topics", label: "Topics (comma-separated)" },
      ]}
    />
  );
}

export function AdminBatches() {
  const { showToast } = useToast();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [formData, setFormData] = useState({
    name: "",
    departmentId: "",
    academicYearId: "",
    semesterNumber: "",
    section: "A",
    subjectIds: [],
  });

  const depts = useLookup("/departments", (d) => `${d.code} — ${d.name}`);
  const years = useLookup("/academic-years", (y) => y.name);
  const subjects = useLookup("/subjects", (s) => `${s.code} — ${s.name}`);
  const faculty = useLookup("/admin/faculty", (f) => f.fullName || "Faculty");
  const facultyByUserId = Object.fromEntries(faculty.list.map((f) => [f.userId, f]));
  const maxSems = Math.max(8, ...depts.list.map((d) => Number(d.totalSemesters || 8)));
  const semOptions = Array.from({ length: maxSems }, (_, i) => ({ value: String(i + 1), label: `Semester ${i + 1}` }));

  const load = useCallback(() => {
    setLoading(true);
    const q = search ? `?search=${encodeURIComponent(search)}` : "";
    api.get(`/batches${q}`)
      .then((res) => setItems(res.data.data || []))
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }, [search]);

  useEffect(() => { load(); }, [load]);

  const openCreate = () => {
    setEditingId(null);
    setFormData({ name: "", departmentId: "", academicYearId: "", semesterNumber: "", section: "A", subjectIds: [] });
    setShowForm(true);
  };

  const openEdit = (b) => {
    setEditingId(b.id);
    setFormData({
      name: b.name || "",
      departmentId: b.departmentId || "",
      academicYearId: b.academicYearId || "",
      semesterNumber: b.semesterNumber ? String(b.semesterNumber) : "",
      section: b.section || "A",
      subjectIds: b.subjectIds || [],
    });
    setShowForm(true);
  };

  const toggleSubject = (sid) => {
    setFormData((prev) => ({
      ...prev,
      subjectIds: prev.subjectIds.includes(sid)
        ? prev.subjectIds.filter((id) => id !== sid)
        : [...prev.subjectIds, sid],
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        ...formData,
        academicYearId: formData.academicYearId || null,
        semesterNumber: formData.semesterNumber ? Number(formData.semesterNumber) : null,
      };
      if (editingId) {
        await api.patch(`/batches/${editingId}`, payload);
        showToast("Batch updated", "success");
      } else {
        await api.post("/batches", payload);
        showToast("Batch created", "success");
      }
      setShowForm(false);
      setEditingId(null);
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Failed to save batch", "error");
    }
  };

  const visibleSubjects = subjects.list.filter((s) => {
    if (formData.departmentId && s.departmentId !== formData.departmentId) return false;
    if (formData.semesterNumber && Number(s.semesterNumber) !== Number(formData.semesterNumber)) return false;
    return true;
  });

  return (
    <div className="space-y-4">
      <PageHeader
        title="Classes & Batches"
        subtitle="Manage student batches, sections, academic year links, and assigned subjects."
        actions={
          <button onClick={openCreate} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#0F766E] text-white text-sm font-semibold hover:bg-[#0D655E] shadow-sm">
            <Plus className="w-4 h-4" /> Add New
          </button>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit} className="ui-card p-5 grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="ui-label">Batch Name</label>
            <input
              type="text"
              required
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              placeholder="CSE-2026-A"
              className="ui-input"
            />
          </div>
          <div>
            <label className="ui-label">Semester (Filter Subjects)</label>
            <select
              value={formData.semesterNumber}
              onChange={(e) => setFormData({ ...formData, semesterNumber: e.target.value })}
              className="ui-input"
            >
              <option value="">All Semesters</option>
              {semOptions.map((opt) => (
                <option key={opt.value} value={opt.value}>{opt.label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="ui-label">Select Subject</label>
            <select
              value=""
              onChange={(e) => {
                const sid = e.target.value;
                if (sid && !formData.subjectIds.includes(sid)) {
                  const sub = subjects.byId[sid];
                  setFormData({
                    ...formData,
                    subjectIds: [...formData.subjectIds, sid],
                    departmentId: formData.departmentId || sub?.departmentId || "",
                    semesterNumber: formData.semesterNumber || (sub?.semesterNumber ? String(sub.semesterNumber) : ""),
                  });
                }
              }}
              className="ui-input"
            >
              <option value="">
                {visibleSubjects.length === 0 ? "No subjects for selected semester" : "Select Subject to Add"}
              </option>
              {visibleSubjects.map((s) => (
                <option key={s.id} value={s.id} disabled={formData.subjectIds.includes(s.id)}>
                  {s.code} — {s.name}{s.semesterNumber ? ` (Sem ${s.semesterNumber})` : ""}
                </option>
              ))}
            </select>
            {formData.subjectIds.length > 0 && (
              <div className="flex flex-wrap gap-1.5 mt-2">
                {formData.subjectIds.map((sid) => {
                  const sub = subjects.byId[sid];
                  return (
                    <button
                      type="button"
                      key={sid}
                      onClick={() => toggleSubject(sid)}
                      title="Click to remove"
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-[#0F766E] text-white text-xs font-medium hover:bg-[#0D655E]"
                    >
                      <span>{sub ? `${sub.code} — ${sub.name}` : sid}</span>
                      <span aria-hidden="true">×</span>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
          <div className="sm:col-span-3 flex justify-end gap-2 pt-2 border-t border-[#DCE4E8]">
            <button type="button" onClick={() => { setShowForm(false); setEditingId(null); }} className="px-4 py-2 rounded-lg border border-[#DCE4E8] text-sm font-semibold">Cancel</button>
            <button type="submit" className="px-4 py-2 rounded-lg bg-[#0891B2] text-white text-sm font-semibold hover:bg-[#0E7490]">
              {editingId ? "Update Batch" : "Save Batch"}
            </button>
          </div>
        </form>
      )}

      <DataTable
        columns={[
          { key: "name", label: "Batch Name", render: (r) => <span className="font-semibold text-[#172B36]">{r.name}</span> },
          { key: "section", label: "Section" },
          { key: "departmentId", label: "Department", render: (r) => depts.byId[r.departmentId]?.name || r.departmentId },
          { key: "semesterNumber", label: "Semester", render: (r) => (r.semesterNumber ? `Sem ${r.semesterNumber}` : "—") },
          { key: "academicYearId", label: "Academic Year", render: (r) => years.byId[r.academicYearId]?.name || "—" },
          {
            key: "subjectIds",
            label: "Assigned Subjects",
            render: (r) => {
              const sids = r.subjectIds || [];
              if (sids.length === 0) return <span className="text-xs text-[#64748B]">—</span>;
              return sids.map((id) => subjects.byId[id]?.code || id).join(", ");
            },
          },
          {
            key: "facultyNames",
            label: "Assigned Faculty",
            render: (r) => {
              const subjectFids = (r.subjectIds || []).flatMap((sid) => subjects.byId[sid]?.facultyIds || []);
              const fids = Array.from(new Set([...(r.facultyIds || []), ...subjectFids]));
              const names = fids.map((fid) => facultyByUserId[fid]?.fullName).filter(Boolean);
              if (names.length === 0) return <span className="text-xs text-[#64748B]">Unassigned</span>;
              return <span className="text-xs font-medium text-[#172B36]">{names.join(", ")}</span>;
            },
          },
          {
            key: "actions",
            label: "Actions",
            render: (r) => (
              <div className="flex items-center gap-2">
                <button onClick={() => openEdit(r)} title="Edit" className="p-1.5 rounded border border-[#DCE4E8] text-[#0F766E] hover:bg-[#F4F7F9]">
                  <Pencil className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={async () => {
                    if (!window.confirm(`Delete batch ${r.name}?`)) return;
                    try {
                      await api.delete(`/batches/${r.id}`);
                      showToast("Batch deleted", "success");
                      load();
                    } catch (err) {
                      showToast(err.response?.data?.message || "Cannot delete batch", "error");
                    }
                  }}
                  title="Delete"
                  className="p-1.5 rounded border border-[#DCE4E8] text-[#DC2626] hover:bg-[#F4F7F9]"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ),
          },
        ]}
        data={items}
        loading={loading}
        searchValue={search}
        onSearchChange={setSearch}
      />
    </div>
  );
}

export function AdminEnrollments() {
  const students = useLookup("/admin/students", (s) => `${s.fullName || "Student"} (${s.registrationNumber})`);
  const subjects = useLookup("/subjects", (s) => `${s.code} — ${s.name}`);
  const batches = useLookup("/batches", (b) => `${b.name}${b.section ? ` (Sec ${b.section})` : ""}`);
  const studentOptions = students.list.map((s) => ({
    value: s.userId,
    label: `${s.fullName || "Student"} (${s.registrationNumber})`,
  }));
  const studentByUserId = Object.fromEntries(students.list.map((s) => [s.userId, s]));

  return (
    <AcademicCrudPage
      title="Student Enrollments"
      subtitle="Enroll students into subjects and batches."
      endpoint="/enrollments"
      searchEnabled={false}
      columns={[
        {
          key: "studentId",
          label: "Student",
          render: (r) => {
            const st = studentByUserId[r.studentId];
            return st ? `${st.fullName} (${st.registrationNumber})` : <span className="font-mono text-xs">{r.studentId}</span>;
          },
        },
        { key: "subjectId", label: "Subject", render: (r) => subjects.byId[r.subjectId]?.name || r.subjectId },
        { key: "batchId", label: "Batch", render: (r) => batches.byId[r.batchId]?.name || "—" },
        { key: "status", label: "Status" },
      ]}
      fields={[
        { name: "studentId", label: "Student", type: "select", options: studentOptions, required: true },
        { name: "subjectId", label: "Subject", type: "select", options: subjects.options, required: true },
        { name: "batchId", label: "Batch", type: "select", options: batches.options },
      ]}
    />
  );
}
