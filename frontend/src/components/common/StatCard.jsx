import React from "react";
import { Link } from "react-router-dom";
import { ArrowUpRight } from "lucide-react";

const COLOR_MAP = {
  forest: {
    iconBg: "bg-[#0F766E]/10 text-[#0F766E]",
    bar: "bg-[#0F766E]",
    badge: "bg-[#0F766E]/10 text-[#0F766E]",
  },
  teal: {
    iconBg: "bg-[#0F766E]/10 text-[#0F766E]",
    bar: "bg-[#0F766E]",
    badge: "bg-[#0F766E]/10 text-[#0F766E]",
  },
  sage: {
    iconBg: "bg-[#0891B2]/12 text-[#0891B2]",
    bar: "bg-[#0891B2]",
    badge: "bg-[#0891B2]/12 text-[#0891B2]",
  },
  cyan: {
    iconBg: "bg-[#0891B2]/12 text-[#0891B2]",
    bar: "bg-[#0891B2]",
    badge: "bg-[#0891B2]/12 text-[#0891B2]",
  },
  terracotta: {
    iconBg: "bg-[#334155]/10 text-[#334155]",
    bar: "bg-[#334155]",
    badge: "bg-[#334155]/10 text-[#334155]",
  },
  slate: {
    iconBg: "bg-[#334155]/10 text-[#334155]",
    bar: "bg-[#334155]",
    badge: "bg-[#334155]/10 text-[#334155]",
  },
  green: {
    iconBg: "bg-[#15803D]/10 text-[#15803D]",
    bar: "bg-[#15803D]",
    badge: "bg-[#15803D]/10 text-[#15803D]",
  },
  amber: {
    iconBg: "bg-[#D97706]/12 text-[#D97706]",
    bar: "bg-[#D97706]",
    badge: "bg-[#D97706]/12 text-[#D97706]",
  },
  red: {
    iconBg: "bg-[#DC2626]/10 text-[#DC2626]",
    bar: "bg-[#DC2626]",
    badge: "bg-[#DC2626]/10 text-[#DC2626]",
  },
};

export default function StatCard({
  title,
  value,
  subtitle,
  icon: Icon,
  color = "teal",
  badge,
  progress,
  to,
}) {
  const theme = COLOR_MAP[color] || COLOR_MAP.teal;
  const clampedProgress =
    typeof progress === "number" && !Number.isNaN(progress)
      ? Math.max(0, Math.min(100, progress))
      : null;

  const content = (
    <div
      className={`group bg-white border border-[#DCE4E8] rounded-lg p-5 flex flex-col justify-between gap-3 transition-all ${
        to ? "hover:border-[#0F766E]/50 hover:shadow-sm cursor-pointer" : ""
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <p className="text-[11px] font-bold uppercase tracking-wider text-[#64748B] truncate">
              {title}
            </p>
            {badge && (
              <span className={`px-1.5 py-0.5 rounded text-[10px] font-semibold shrink-0 ${theme.badge}`}>
                {badge}
              </span>
            )}
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <p className="text-2xl font-bold text-[#172B36] tracking-tight">
              {value ?? 0}
            </p>
            {to && (
              <ArrowUpRight className="w-3.5 h-3.5 text-[#64748B] opacity-0 group-hover:opacity-100 transition-opacity" />
            )}
          </div>
          {subtitle && (
            <p className="mt-1 text-xs text-[#64748B] truncate">{subtitle}</p>
          )}
        </div>
        {Icon && (
          <div className={`p-2.5 rounded-lg shrink-0 ${theme.iconBg}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>

      {clampedProgress !== null && (
        <div className="pt-1">
          <div className="h-1.5 w-full rounded-full bg-[#F4F7F9] overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-500 ${theme.bar}`}
              style={{ width: `${clampedProgress}%` }}
            />
          </div>
        </div>
      )}
    </div>
  );

  if (to) {
    return (
      <Link to={to} className="block focus:outline-none">
        {content}
      </Link>
    );
  }

  return content;
}
