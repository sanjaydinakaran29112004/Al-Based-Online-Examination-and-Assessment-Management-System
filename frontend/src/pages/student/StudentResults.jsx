import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Download } from "lucide-react";
import api from "../../services/api";
import PageHeader from "../../components/common/PageHeader";
import DataTable from "../../components/common/DataTable";
import StatusBadge from "../../components/common/StatusBadge";

export function StudentResults() {
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/student/results")
      .then((res) => setResults(res.data.data || []))
      .catch(() => setResults([]))
      .finally(() => setLoading(false));
  }, []);

  const columns = [
    { key: "examinationTitle", label: "Examination", render: (r) => <span className="font-semibold">{r.examinationTitle || r.examinationCode}</span> },
    { key: "obtainedMarks", label: "Marks", render: (r) => `${r.obtainedMarks} / ${r.totalMarks}` },
    { key: "percentage", label: "Percentage", render: (r) => `${r.percentage}%` },
    { key: "grade", label: "Grade" },
    { key: "passStatus", label: "Result", render: (r) => <StatusBadge status={r.passStatus} /> },
    {
      key: "actions",
      label: "Actions",
      render: (r) => (
        <div className="flex items-center gap-3">
          <Link to={`/student/results/${r.id}`} className="text-xs font-semibold text-[#2563EB] hover:underline">
            View Scorecard
          </Link>
        </div>
      ),
    },
  ];

  return (
    <div>
      <PageHeader title="Published Results" subtitle="View your finalized and published examination scorecards." />
      <DataTable columns={columns} data={results} loading={loading} emptyMessage="No published results available yet." />
    </div>
  );
}

export function ResultDetail() {
  const { id } = useParams();
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get(`/results/${id}`)
      .then((res) => setResult(res.data.data))
      .catch(() => setResult(null))
      .finally(() => setLoading(false));
  }, [id]);

  const handleDownloadPdf = async () => {
    const res = await api.get(`/reports/results/${id}/pdf`, { responseType: "blob" });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement("a");
    a.href = url;
    a.download = `scorecard_${id}.pdf`;
    a.click();
  };

  if (loading) return <div className="p-8 text-sm text-[#64748B]">Loading scorecard...</div>;
  if (!result) return <div className="p-8 text-sm text-[#DC2626]">Result not found or not published yet.</div>;

  return (
    <div className="space-y-6">
      <PageHeader
        title={result.examinationTitle || "Examination Scorecard"}
        subtitle={`Code: ${result.examinationCode || ""}`}
        actions={
          <button
            onClick={handleDownloadPdf}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#2563EB] text-white text-sm font-semibold hover:bg-blue-700"
          >
            <Download className="w-4 h-4" /> Download PDF Scorecard
          </button>
        }
      />

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm">
        <div><p className="text-xs text-[#64748B]">Score</p><p className="text-xl font-bold">{result.obtainedMarks} / {result.totalMarks}</p></div>
        <div><p className="text-xs text-[#64748B]">Percentage</p><p className="text-xl font-bold">{result.percentage}%</p></div>
        <div><p className="text-xs text-[#64748B]">Grade</p><p className="text-xl font-bold">{result.grade}</p></div>
        <div><p className="text-xs text-[#64748B]">Status</p><div className="mt-1"><StatusBadge status={result.passStatus} /></div></div>
      </div>

      {result.questionReview && (
        <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-sm space-y-4">
          <h2 className="text-base font-bold text-[#0F172A]">Answer Review</h2>
          {result.questionReview.map((q, idx) => (
            <div key={q.questionId} className="p-4 rounded-lg border border-[#E2E8F0] space-y-1.5 text-sm">
              <div className="flex justify-between font-semibold">
                <span>Q{idx + 1}. {q.questionText}</span>
                <span className="text-[#2563EB]">{q.awardedMarks ?? 0} / {q.maximumMarks}</span>
              </div>
              <p className="text-xs text-[#64748B]"><strong>Your Answer:</strong> {Array.isArray(q.studentAnswer) ? q.studentAnswer.join(", ") : (q.studentAnswer || "Not answered")}</p>
              {q.correctAnswer && <p className="text-xs text-[#16A34A]"><strong>Approved Answer:</strong> {Array.isArray(q.correctAnswer) ? q.correctAnswer.join(", ") : q.correctAnswer}</p>}
              {q.explanation && <p className="text-xs text-[#64748B]"><strong>Explanation:</strong> {q.explanation}</p>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
