import React, { useEffect, useState, useCallback } from "react";
import { Plus } from "lucide-react";
import api from "../../services/api";
import { useToast } from "../../context/ToastContext";
import PageHeader from "../../components/common/PageHeader";
import DataTable from "../../components/common/DataTable";
import StatusBadge from "../../components/common/StatusBadge";

function AcademicCrudPage({ title, subtitle, endpoint, columns, fields, searchEnabled = true }) {
  const { showToast } = useToast();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [showForm, setShowForm] = useState(false);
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

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const payload = { ...formData };
      if (payload.topics && typeof payload.topics === "string") {
        payload.topics = payload.topics.split(",").map((s) => s.trim()).filter(Boolean);
      }
      await api.post(endpoint, payload);
      showToast(`${title} record created`, "success");
      setShowForm(false);
      setFormData({});
      load();
    } catch (err) {
      showToast(err.response?.data?.message || "Failed to create record", "error");
    }
  };

  return (
    <div className="space-y-4">
      <PageHeader
        title={title}
        subtitle={subtitle}
        actions={
          <button onClick={() => setShowForm(!showForm)} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-semibold">
            <Plus className="w-4 h-4" /> Add New
          </button>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit} className="bg-white border border-[#E2E8F0] rounded-xl p-5 shadow-sm grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {fields.map((f) => (
            <div key={f.name}>
              <label className="block text-xs font-semibold mb-1">{f.label}</label>
              <input
                type={f.type || "text"}
                required={f.required}
                value={formData[f.name] || ""}
                onChange={(e) => setFormData({ ...formData, [f.name]: e.target.value })}
                placeholder={f.placeholder || ""}
                className="w-full px-3 py-2 text-sm border border-[#E2E8F0] rounded-lg"
              />
            </div>
          ))}
          <div className="sm:col-span-2 lg:col-span-3 flex justify-end gap-2">
            <button type="button" onClick={() => setShowForm(false)} className="px-4 py-2 rounded-lg border border-[#E2E8F0] text-sm">Cancel</button>
            <button type="submit" className="px-4 py-2 rounded-lg bg-[#16A34A] text-white text-sm font-semibold">Save</button>
          </div>
        </form>
      )}

      <DataTable
        columns={columns}
        data={items}
        loading={loading}
        searchValue={searchEnabled ? search : undefined}
        onSearchChange={searchEnabled ? setSearch : undefined}
      />
    </div>
  );
}

export function AdminDepartments() {
  return (
    <AcademicCrudPage
      title="Departments"
      subtitle="Manage academic departments."
      endpoint="/departments"
      columns={[
        { key: "code", label: "Code" },
        { key: "name", label: "Department Name", render: (r) => <span className="font-semibold">{r.name}</span> },
        { key: "description", label: "Description" },
        { key: "isActive", label: "Status", render: (r) => <StatusBadge status={r.isActive ? "Approved" : "Archived"} /> },
      ]}
      fields={[
        { name: "name", label: "Department Name", required: true },
        { name: "code", label: "Code", required: true, placeholder: "CSE" },
        { name: "description", label: "Description" },
      ]}
    />
  );
}

export function AdminAcademicYears() {
  return (
    <AcademicCrudPage
      title="Academic Years"
      subtitle="Manage institutional academic years."
      endpoint="/academic-years"
      columns={[
        { key: "name", label: "Academic Year", render: (r) => <span className="font-semibold">{r.name}</span> },
        { key: "startDate", label: "Start Date" },
        { key: "endDate", label: "End Date" },
      ]}
      fields={[
        { name: "name", label: "Name (e.g. 2026-2027)", required: true },
        { name: "startDate", label: "Start Date", type: "date", required: true },
        { name: "endDate", label: "End Date", type: "date", required: true },
      ]}
    />
  );
}

export function AdminSemesters() {
  return (
    <AcademicCrudPage
      title="Semesters"
      subtitle="Manage semesters linked to academic years."
      endpoint="/semesters"
      columns={[
        { key: "name", label: "Semester Name", render: (r) => <span className="font-semibold">{r.name}</span> },
        { key: "number", label: "Number" },
        { key: "academicYearId", label: "Academic Year ID", render: (r) => <span className="font-mono text-xs">{r.academicYearId}</span> },
      ]}
      fields={[
        { name: "name", label: "Semester Name", required: true, placeholder: "Semester 1" },
        { name: "number", label: "Number", type: "number", required: true },
        { name: "academicYearId", label: "Academic Year ID", required: true },
      ]}
    />
  );
}

export function AdminCourses() {
  return (
    <AcademicCrudPage
      title="Courses"
      subtitle="Manage degree and diploma courses."
      endpoint="/courses"
      columns={[
        { key: "code", label: "Code" },
        { key: "name", label: "Course Name", render: (r) => <span className="font-semibold">{r.name}</span> },
        { key: "duration", label: "Duration" },
      ]}
      fields={[
        { name: "name", label: "Course Name", required: true },
        { name: "code", label: "Code", required: true },
        { name: "departmentId", label: "Department ID", required: true },
        { name: "duration", label: "Duration", placeholder: "4 Years" },
      ]}
    />
  );
}

export function AdminSubjects() {
  return (
    <AcademicCrudPage
      title="Subjects"
      subtitle="Manage subjects, credits, and curriculum topics."
      endpoint="/subjects"
      columns={[
        { key: "code", label: "Code" },
        { key: "name", label: "Subject Name", render: (r) => <span className="font-semibold">{r.name}</span> },
        { key: "credits", label: "Credits" },
        { key: "topics", label: "Topics", render: (r) => (r.topics || []).join(", ") },
      ]}
      fields={[
        { name: "name", label: "Subject Name", required: true },
        { name: "code", label: "Subject Code", required: true },
        { name: "courseId", label: "Course ID", required: true },
        { name: "credits", label: "Credits", type: "number" },
        { name: "topics", label: "Topics (comma-separated)" },
      ]}
    />
  );
}

export function AdminBatches() {
  return (
    <AcademicCrudPage
      title="Classes & Batches"
      subtitle="Manage student batches and sections."
      endpoint="/batches"
      columns={[
        { key: "name", label: "Batch Name", render: (r) => <span className="font-semibold">{r.name}</span> },
        { key: "section", label: "Section" },
        { key: "courseId", label: "Course ID", render: (r) => <span className="font-mono text-xs">{r.courseId}</span> },
      ]}
      fields={[
        { name: "name", label: "Batch Name", required: true },
        { name: "departmentId", label: "Department ID", required: true },
        { name: "courseId", label: "Course ID", required: true },
        { name: "section", label: "Section", placeholder: "A" },
      ]}
    />
  );
}

export function AdminEnrollments() {
  return (
    <AcademicCrudPage
      title="Student Enrollments"
      subtitle="Enroll students into subjects and batches."
      endpoint="/enrollments"
      searchEnabled={false}
      columns={[
        { key: "studentId", label: "Student User ID", render: (r) => <span className="font-mono text-xs">{r.studentId}</span> },
        { key: "subjectId", label: "Subject ID", render: (r) => <span className="font-mono text-xs">{r.subjectId}</span> },
        { key: "status", label: "Status" },
      ]}
      fields={[
        { name: "studentId", label: "Student User ID", required: true },
        { name: "subjectId", label: "Subject ID", required: true },
        { name: "batchId", label: "Batch ID" },
      ]}
    />
  );
}
