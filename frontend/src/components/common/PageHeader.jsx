import React from "react";

export default function PageHeader({ title, subtitle, actions }) {
  return (
    <div className="mb-6 flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4 pb-5 border-b border-[#DCE4E8]">
      <div>
        <h1 className="text-2xl sm:text-[28px] font-bold text-[#172B36] tracking-tight leading-tight">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-[#64748B]">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-3">{actions}</div>}
    </div>
  );
}
