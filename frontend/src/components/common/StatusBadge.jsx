import React from "react";

const STYLES = {
  Approved: "bg-green-50 text-green-700 border-green-200",
  Published: "bg-blue-50 text-blue-700 border-blue-200",
  "Results Published": "bg-indigo-50 text-indigo-700 border-indigo-200",
  Ongoing: "bg-emerald-50 text-emerald-700 border-emerald-200",
  Finalized: "bg-green-50 text-green-700 border-green-200",
  Pass: "bg-green-50 text-green-700 border-green-200",
  Resolved: "bg-green-50 text-green-700 border-green-200",
  Draft: "bg-slate-100 text-slate-700 border-slate-200",
  "Pending Review": "bg-amber-50 text-amber-700 border-amber-200",
  "Pending Evaluation": "bg-amber-50 text-amber-700 border-amber-200",
  "Under Review": "bg-amber-50 text-amber-700 border-amber-200",
  Open: "bg-blue-50 text-blue-700 border-blue-200",
  Fail: "bg-red-50 text-red-700 border-red-200",
  Cancelled: "bg-red-50 text-red-700 border-red-200",
  Rejected: "bg-red-50 text-red-700 border-red-200",
  Easy: "bg-green-50 text-green-700 border-green-200",
  Medium: "bg-amber-50 text-amber-700 border-amber-200",
  Hard: "bg-red-50 text-red-700 border-red-200",
};

export default function StatusBadge({ status }) {
  const cls = STYLES[status] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${cls}`}>
      {status}
    </span>
  );
}
