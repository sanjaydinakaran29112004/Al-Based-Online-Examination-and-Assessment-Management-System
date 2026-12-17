import React from "react";

export default function ChartTooltip({ active, payload, label, suffix = "" }) {
  if (!active || !payload || payload.length === 0) return null;

  return (
    <div className="bg-white border border-[#DCE4E8] rounded-lg shadow-sm px-3 py-2 text-xs">
      {label !== undefined && label !== "" && (
        <p className="font-semibold text-[#172B36] mb-1 border-b border-[#DCE4E8]/80 pb-1">
          {label}
        </p>
      )}
      <div className="space-y-1">
        {payload.map((entry, idx) => (
          <div key={idx} className="flex items-center justify-between gap-4">
            <span className="flex items-center gap-1.5 text-[#64748B]">
              <span
                className="w-2 h-2 rounded-full shrink-0"
                style={{ backgroundColor: entry.color || entry.fill || "#0F766E" }}
              />
              {entry.name}
            </span>
            <span className="font-semibold text-[#172B36]">
              {entry.value}
              {suffix}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
