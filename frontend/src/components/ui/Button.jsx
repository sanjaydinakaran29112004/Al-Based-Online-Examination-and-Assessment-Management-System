import React from "react";

const VARIANTS = {
  primary: "bg-[#0F766E] text-white hover:bg-[#0D655E] focus:ring-[#0F766E]/25",
  secondary: "bg-[#334155] text-white hover:bg-[#1E293B] focus:ring-[#334155]/25",
  accent: "bg-[#0891B2] text-white hover:bg-[#0E7490] focus:ring-[#0891B2]/25",
  success: "bg-[#15803D] text-white hover:bg-[#166534] focus:ring-[#15803D]/25",
  danger: "bg-[#DC2626] text-white hover:bg-[#B91C1C] focus:ring-[#DC2626]/25",
  destructive: "bg-[#DC2626] text-white hover:bg-[#B91C1C] focus:ring-[#DC2626]/25",
  outline: "bg-white text-[#172B36] border border-[#DCE4E8] hover:bg-[#F4F7F9] focus:ring-[#0F766E]/20",
  ghost: "bg-transparent text-[#64748B] hover:text-[#172B36] hover:bg-[#F4F7F9] focus:ring-[#DCE4E8]",
};

const SIZES = {
  sm: "h-9 px-3 text-xs gap-1.5",
  md: "h-[42px] px-4 text-sm gap-2",
  lg: "h-11 px-5 text-sm gap-2",
  icon: "h-9 w-9 p-0 justify-center",
};

export default function Button({
  children,
  variant = "primary",
  size = "md",
  className = "",
  disabled = false,
  type = "button",
  ...props
}) {
  return (
    <button
      type={type}
      disabled={disabled}
      className={`inline-flex items-center justify-center font-semibold rounded-lg transition-colors focus:outline-none focus:ring-2 disabled:opacity-50 disabled:pointer-events-none ${
        VARIANTS[variant] || VARIANTS.primary
      } ${SIZES[size] || SIZES.md} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
