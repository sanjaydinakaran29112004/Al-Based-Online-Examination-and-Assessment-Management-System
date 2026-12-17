import React from "react";

export default function StatCard({ title, value, subtitle, icon: Icon, color = "blue" }) {
  const colorMap = {
    blue: "bg-blue-50 text-[#2563EB]",
    indigo: "bg-indigo-50 text-[#4F46E5]",
    green: "bg-green-50 text-[#16A34A]",
    amber: "bg-amber-50 text-[#D97706]",
    red: "bg-red-50 text-[#DC2626]",
    slate: "bg-slate-100 text-[#0F172A]",
  };

  return (
    <div className="bg-white border border-[#E2E8F0] rounded-xl p-5 shadow-sm flex items-start justify-between">
      <div>
        <p className="text-xs font-medium uppercase tracking-wider text-[#64748B]">{title}</p>
        <p className="mt-2 text-2xl font-bold text-[#0F172A]">{value ?? 0}</p>
        {subtitle && <p className="mt-1 text-xs text-[#64748B]">{subtitle}</p>}
      </div>
      {Icon && (
        <div className={`p-2.5 rounded-lg ${colorMap[color] || colorMap.blue}`}>
          <Icon className="w-5 h-5" />
        </div>
      )}
    </div>
  );
}
