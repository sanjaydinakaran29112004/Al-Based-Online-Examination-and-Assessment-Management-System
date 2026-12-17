import React from "react";

const STYLES = {
  Approved: "bg-[#15803D]/10 text-[#15803D] border-[#15803D]/25",
  Published: "bg-[#0F766E]/10 text-[#0F766E] border-[#0F766E]/25",
  "Results Published": "bg-[#0F766E]/10 text-[#0F766E] border-[#0F766E]/25",
  Ongoing: "bg-[#0891B2]/12 text-[#0891B2] border-[#0891B2]/30",
  Finalized: "bg-[#15803D]/10 text-[#15803D] border-[#15803D]/25",
  Pass: "bg-[#15803D]/10 text-[#15803D] border-[#15803D]/25",
  Resolved: "bg-[#15803D]/10 text-[#15803D] border-[#15803D]/25",
  Revised: "bg-[#0891B2]/12 text-[#0891B2] border-[#0891B2]/30",
  Draft: "bg-[#F4F7F9] text-[#64748B] border-[#DCE4E8]",
  Archived: "bg-[#F4F7F9] text-[#64748B] border-[#DCE4E8]",
  "Pending Review": "bg-[#D97706]/10 text-[#D97706] border-[#D97706]/30",
  "Pending Evaluation": "bg-[#D97706]/10 text-[#D97706] border-[#D97706]/30",
  "Under Review": "bg-[#D97706]/10 text-[#D97706] border-[#D97706]/30",
  Open: "bg-[#0891B2]/10 text-[#0891B2] border-[#0891B2]/30",
  Fail: "bg-[#DC2626]/10 text-[#DC2626] border-[#DC2626]/25",
  Cancelled: "bg-[#DC2626]/10 text-[#DC2626] border-[#DC2626]/25",
  Rejected: "bg-[#DC2626]/10 text-[#DC2626] border-[#DC2626]/25",
  Easy: "bg-[#15803D]/10 text-[#15803D] border-[#15803D]/25",
  Medium: "bg-[#D97706]/10 text-[#D97706] border-[#D97706]/30",
  Hard: "bg-[#DC2626]/10 text-[#DC2626] border-[#DC2626]/25",
};

export default function StatusBadge({ status }) {
  const cls = STYLES[status] || "bg-[#F4F7F9] text-[#64748B] border-[#DCE4E8]";
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-md text-xs font-semibold border whitespace-nowrap ${cls}`}>
      {status}
    </span>
  );
}
