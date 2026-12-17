import React, { useEffect, useState } from "react";
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";
import { Download } from "lucide-react";
import api from "../../services/api";
import { useToast } from "../../context/ToastContext";
import PageHeader from "../../components/common/PageHeader";
import DataTable from "../../components/common/DataTable";
import StatusBadge from "../../components/common/StatusBadge";
import StatCard from "../../components/common/StatCard";

export function FacultySubjects() {
  const [items, setItems] = useState([]);
  const [deptMap, setDeptMap] = useState({});
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    Promise.all([
      api.get("/subjects?limit=100"),
      api.get("/departments?limit=100"),
    ])
      .then(([subRes, deptRes]) => {
        setItems(subRes.data.data || []);
        const map = Object.fromEntries((deptRes.data.data || []).map((d) => [d.id, d]));
        setDeptMap(map);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);
  const filtered = items.filter((r) => {
    if (!search.trim()) return true;
    const q = search.toLowerCase();
    return (r.name || "").toLowerCase().includes(q) || (r.code || "").toLowerCase().includes(q);
  });
  return (
    <div>
      <PageHeader title="Subjects" subtitle="All curriculum subjects, departments, semesters, and topics." />
      <DataTable
        loading={loading}
        data={filtered}
        searchValue={search}
        onSearchChange={setSearch}
        columns={[
          { key: "code", label: "Code", render: (r) => <span className="font-mono text-xs font-semibold text-[#0F766E]">{r.code}</span> },
          { key: "name", label: "Subject Name", render: (r) => <span className="font-semibold text-[#172B36]">{r.name}</span> },
          { key: "departmentId", label: "Department", render: (r) => deptMap[r.departmentId]?.code || "—" },
          { key: "semesterNumber", label: "Semester", render: (r) => (r.semesterNumber ? `Sem ${r.semesterNumber}` : "—") },
          { key: "credits", label: "Credits" },
          { key: "topics", label: "Topics", render: (r) => (r.topics || []).join(", ") || "—" },
        ]}
      />
    </div>
  );
}

export function FacultyStudents() {
  const [items, setItems] = useState([]);
  const [deptMap, setDeptMap] = useState({});
  const [ayMap, setAyMap] = useState({});
  const [subMap, setSubMap] = useState({});
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    Promise.all([
      api.get("/admin/students?limit=100&assignedOnly=true"),
      api.get("/departments?limit=100"),
      api.get("/academic-years?limit=100"),
      api.get("/subjects?limit=100&assignedOnly=true"),
    ])
      .then(([stuRes, deptRes, ayRes, subRes]) => {
        setItems(stuRes.data.data || []);
        setDeptMap(Object.fromEntries((deptRes.data.data || []).map((d) => [d.id, d])));
        setAyMap(Object.fromEntries((ayRes.data.data || []).map((y) => [y.id, y])));
        setSubMap(Object.fromEntries((subRes.data.data || []).map((s) => [s.id, s])));
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);
  const deptChartData = Object.entries(
    items.reduce((acc, r) => {
      const code = deptMap[r.departmentId]?.code || "Other";
      acc[code] = (acc[code] || 0) + 1;
      return acc;
    }, {})
  ).map(([department, students]) => ({ department, students }));

  const subjChartData = Object.entries(
    items.reduce((acc, r) => {
      (r.subjectIds || []).forEach((id) => {
        if (subMap[id]) {
          const code = subMap[id].code;
          acc[code] = (acc[code] || 0) + 1;
        }
      });
      return acc;
    }, {})
  ).map(([subject, students]) => ({ subject, students }));

  return (
    <div className="space-y-7">
      <PageHeader title="Students" subtitle="Students enrolled in your assigned subjects." />

      {!loading && items.length > 0 && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="ui-card p-6">
            <h2 className="text-sm font-bold text-[#172B36] mb-1">Students by Department</h2>
            <p className="text-xs text-[#64748B] mb-4">Distribution across your assigned departments</p>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={deptChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#DCE4E8" />
                  <XAxis dataKey="department" tick={{ fontSize: 12, fill: "#64748B" }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#64748B" }} />
                  <Tooltip />
                  <Bar dataKey="students" name="Students" fill="#0F766E" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="ui-card p-6">
            <h2 className="text-sm font-bold text-[#172B36] mb-1">Students by Assigned Subject</h2>
            <p className="text-xs text-[#64748B] mb-4">Active enrollments per assigned subject</p>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={subjChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#DCE4E8" />
                  <XAxis dataKey="subject" tick={{ fontSize: 12, fill: "#64748B" }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#64748B" }} />
                  <Tooltip />
                  <Bar dataKey="students" name="Students" fill="#0891B2" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      <DataTable
        loading={loading}
        data={items}
        columns={[
          { key: "registrationNumber", label: "Reg No", render: (r) => <span className="font-mono text-xs">{r.registrationNumber}</span> },
          { key: "fullName", label: "Name", render: (r) => <span className="font-semibold text-[#172B36]">{r.fullName}</span> },
          { key: "email", label: "Email" },
          { key: "departmentId", label: "Department", render: (r) => deptMap[r.departmentId]?.code || "—" },
          { key: "academicYearId", label: "Academic Year", render: (r) => ayMap[r.academicYearId]?.name || "—" },
          {
            key: "subjectIds",
            label: "Assigned Subjects",
            render: (r) => {
              const matched = (r.subjectIds || []).filter((id) => subMap[id]).map((id) => subMap[id].code);
              return matched.length ? matched.join(", ") : "—";
            },
          },
          { key: "section", label: "Section" },
        ]}
      />
    </div>
  );
}

export function FacultySchedule() {
  const [exams, setExams] = useState([]);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    api.get("/examinations?limit=50").then((res) => setExams(res.data.data || [])).catch(() => {}).finally(() => setLoading(false));
  }, []);
  return (
    <div>
      <PageHeader title="Examination Schedule" subtitle="Upcoming, published, and ongoing examination schedules." />
      <DataTable
        loading={loading}
        data={exams}
        columns={[
          { key: "code", label: "Code", render: (r) => <span className="font-mono text-xs font-semibold text-[#0F766E]">{r.code}</span> },
          { key: "title", label: "Title", render: (r) => <span className="font-semibold text-[#172B36]">{r.title}</span> },
          { key: "duration", label: "Duration", render: (r) => `${r.duration} mins` },
          { key: "status", label: "Status", render: (r) => <StatusBadge status={r.status} /> },
        ]}
      />
    </div>
  );
}

export function FacultyResults() {
  const [exams, setExams] = useState([]);
  const [selectedExam, setSelectedExam] = useState("");
  const [results, setResults] = useState([]);

  useEffect(() => {
    api.get("/examinations?limit=50").then((res) => {
      const list = res.data.data || [];
      setExams(list);
      if (list.length) setSelectedExam(list[0].id);
    }).catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedExam) return;
    api.get(`/faculty/examinations/${selectedExam}/results`).then((res) => setResults(res.data.data || [])).catch(() => setResults([]));
  }, [selectedExam]);

  return (
    <div className="space-y-4">
      <PageHeader title="Examination Results" subtitle="View student marks and result publication status by examination." />
      <select value={selectedExam} onChange={(e) => setSelectedExam(e.target.value)} className="px-3.5 py-2 text-sm border border-[#DCE4E8] rounded-lg bg-white">
        {exams.map((e) => <option key={e.id} value={e.id}>{e.title} ({e.code})</option>)}
      </select>
      <DataTable
        data={results}
        columns={[
          { key: "studentName", label: "Student", render: (r) => <span className="font-semibold text-[#172B36]">{r.studentName}</span> },
          { key: "obtainedMarks", label: "Marks", render: (r) => `${r.obtainedMarks} / ${r.totalMarks}` },
          { key: "percentage", label: "Percentage", render: (r) => `${r.percentage}%` },
          { key: "grade", label: "Grade" },
          { key: "passStatus", label: "Pass/Fail", render: (r) => <StatusBadge status={r.passStatus} /> },
          { key: "status", label: "Status", render: (r) => <StatusBadge status={r.status} /> },
        ]}
      />
    </div>
  );
}

export function FacultyAnalytics() {
  const [data, setData] = useState(null);
  useEffect(() => { api.get("/analytics/faculty").then((res) => setData(res.data.data)).catch(() => {}); }, []);
  return (
    <div className="space-y-6">
      <PageHeader title="Faculty Analytics" subtitle="Question bank difficulty distribution and overall examination performance." />
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard title="Average Exam Score" value={`${data?.averagePercentage || 0}%`} color="forest" />
        <StatCard title="Overall Pass Rate" value={`${data?.passRate || 0}%`} color="terracotta" />
        <StatCard title="Evaluated Results" value={data?.totalEvaluatedResults || 0} color="sage" />
      </div>
      <div className="ui-card p-6">
        <h2 className="text-base font-bold text-[#172B36] mb-4">Question Bank Difficulty Distribution</h2>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data?.difficultyDistribution || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#DCE4E8" />
              <XAxis dataKey="difficulty" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="count" fill="#0F766E" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}

export function FacultyIntegrityReview() {
  const { showToast } = useToast();
  const [events, setEvents] = useState([]);
  const load = () => api.get("/admin/examination-events").then((res) => setEvents(res.data.data || [])).catch(() => {});
  useEffect(() => { load(); }, []);

  const markReviewed = async (id) => {
    await api.patch(`/admin/examination-events/${id}/review`, { reviewStatus: "reviewed" });
    showToast("Event marked as reviewed", "success");
    load();
  };

  return (
    <div>
      <PageHeader title="Integrity & Activity Review" subtitle="Privacy-conscious examination activity indicators (tab visibility, network events). Review indicators only." />
      <DataTable
        data={events}
        columns={[
          { key: "attemptId", label: "Attempt ID", render: (r) => <span className="font-mono text-xs">{r.attemptId}</span> },
          { key: "eventType", label: "Event Type" },
          { key: "eventTime", label: "Timestamp (UTC)" },
          { key: "reviewStatus", label: "Review Status", render: (r) => <StatusBadge status={r.reviewStatus} /> },
          {
            key: "actions",
            label: "Action",
            render: (r) => r.reviewStatus !== "reviewed" ? (
              <button onClick={() => markReviewed(r.id)} className="text-xs font-semibold text-[#0F766E] hover:underline">Mark Reviewed</button>
            ) : <span className="text-xs text-[#64748B]">Reviewed</span>,
          },
        ]}
      />
    </div>
  );
}

export function FacultyFeedbackReview() {
  const { showToast } = useToast();
  const [items, setItems] = useState([]);
  const load = () => api.get("/faculty/feedback").then((res) => setItems(res.data.data || [])).catch(() => {});
  useEffect(() => { load(); }, []);

  const resolve = async (id, status) => {
    await api.patch(`/feedback/${id}/status`, { status, facultyResponse: `Marked as ${status} by faculty.` });
    showToast(`Request updated to ${status}`, "success");
    load();
  };

  return (
    <div>
      <PageHeader title="Feedback & Revaluation Review" subtitle="Review student feedback and revaluation requests." />
      <div className="space-y-3">
        {items.length === 0 ? <div className="ui-card p-8 text-center text-sm text-[#64748B]">No requests found.</div> : items.map((it) => (
          <div key={it.id} className="ui-card p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-2">
                <span className="font-bold text-sm text-[#172B36]">{it.studentName}</span>
                <span className="text-xs text-[#64748B] capitalize">({it.category})</span>
                <StatusBadge status={it.status} />
              </div>
              <p className="mt-1 text-sm text-[#172B36]">{it.message}</p>
            </div>
            <div className="flex gap-2">
              <button onClick={() => resolve(it.id, "Resolved")} className="px-3.5 py-1.5 rounded-lg bg-[#15803D] text-white text-xs font-semibold">Resolve</button>
              <button onClick={() => resolve(it.id, "Rejected")} className="px-3.5 py-1.5 rounded-lg border border-red-200 text-[#DC2626] text-xs font-semibold">Reject</button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function FacultyReports() {
  const [exams, setExams] = useState([]);
  useEffect(() => { api.get("/examinations?limit=50").then((res) => setExams(res.data.data || [])).catch(() => {}); }, []);

  const downloadExcel = async (examId, code) => {
    const res = await api.get(`/reports/examinations/${examId}/excel`, { responseType: "blob" });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement("a");
    a.href = url;
    a.download = `exam_${code}_results.xlsx`;
    a.click();
  };

  return (
    <div>
      <PageHeader title="Academic Reports" subtitle="Download Excel result reports for your examinations." />
      <DataTable
        data={exams}
        columns={[
          { key: "code", label: "Code", render: (r) => <span className="font-mono text-xs font-semibold text-[#0F766E]">{r.code}</span> },
          { key: "title", label: "Examination Title", render: (r) => <span className="font-semibold text-[#172B36]">{r.title}</span> },
          { key: "status", label: "Status", render: (r) => <StatusBadge status={r.status} /> },
          {
            key: "download",
            label: "Export",
            render: (r) => (
              <button onClick={() => downloadExcel(r.id, r.code)} className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#0F766E] hover:underline">
                <Download className="w-3.5 h-3.5" /> Excel (.xlsx)
              </button>
            ),
          },
        ]}
      />
    </div>
  );
}
