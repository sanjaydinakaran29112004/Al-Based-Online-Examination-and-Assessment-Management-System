import React from "react";
import { X, AlertTriangle, RefreshCw } from "lucide-react";

export function Modal({ open, onClose, title, subtitle, children, maxWidth = "max-w-xl" }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-[#142D35]/50 backdrop-blur-[1px] overflow-y-auto">
      <div className={`bg-white border border-[#DCE4E8] rounded-xl shadow-lg w-full ${maxWidth} my-8 overflow-hidden`}>
        <div className="px-6 py-4 border-b border-[#DCE4E8] flex items-start justify-between gap-4 bg-[#F4F7F9]/60">
          <div>
            <h3 className="text-base font-bold text-[#172B36]">{title}</h3>
            {subtitle && <p className="text-xs text-[#64748B] mt-0.5">{subtitle}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-[#64748B] hover:text-[#172B36] hover:bg-[#F4F7F9]"
            aria-label="Close modal"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="p-6 max-h-[80vh] overflow-y-auto">{children}</div>
      </div>
    </div>
  );
}

export function ConfirmDialog({
  open,
  onClose,
  onConfirm,
  title = "Confirm Action",
  description,
  confirmLabel = "Confirm",
  destructive = true,
  loading = false,
}) {
  if (!open) return null;
  return (
    <Modal open={open} onClose={onClose} title={title} maxWidth="max-w-md">
      <div className="space-y-5">
        <div className="flex items-start gap-3">
          <div className={`p-2 rounded-lg shrink-0 ${destructive ? "bg-[#DC2626]/10 text-[#DC2626]" : "bg-[#0F766E]/10 text-[#0F766E]"}`}>
            <AlertTriangle className="w-5 h-5" />
          </div>
          <p className="text-sm text-[#334155] leading-relaxed">{description}</p>
        </div>
        <div className="flex items-center justify-end gap-3 pt-2 border-t border-[#DCE4E8]">
          <button
            type="button"
            onClick={onClose}
            className="h-10 px-4 rounded-lg border border-[#DCE4E8] text-sm font-semibold text-[#172B36] hover:bg-[#F4F7F9]"
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={loading}
            onClick={onConfirm}
            className={`h-10 px-4 rounded-lg text-sm font-semibold text-white disabled:opacity-50 ${
              destructive ? "bg-[#DC2626] hover:bg-[#B91C1C]" : "bg-[#0F766E] hover:bg-[#0D655E]"
            }`}
          >
            {loading ? "Processing..." : confirmLabel}
          </button>
        </div>
      </div>
    </Modal>
  );
}

export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="bg-white border border-[#DCE4E8] rounded-lg p-10 text-center">
      {Icon && (
        <div className="w-11 h-11 rounded-lg bg-[#F4F7F9] text-[#0F766E] flex items-center justify-center mx-auto mb-3 border border-[#DCE4E8]">
          <Icon className="w-5 h-5" />
        </div>
      )}
      <h3 className="text-sm font-bold text-[#172B36]">{title}</h3>
      {description && <p className="mt-1 text-xs text-[#64748B] max-w-sm mx-auto">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ErrorState({ title = "Unable to load data", message, onRetry }) {
  return (
    <div className="bg-white border border-[#DC2626]/30 rounded-lg p-8 text-center">
      <div className="w-10 h-10 rounded-lg bg-[#DC2626]/10 text-[#DC2626] flex items-center justify-center mx-auto mb-3">
        <AlertTriangle className="w-5 h-5" />
      </div>
      <h3 className="text-sm font-bold text-[#172B36]">{title}</h3>
      {message && <p className="mt-1 text-xs text-[#64748B] max-w-md mx-auto">{message}</p>}
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-4 inline-flex items-center gap-2 h-9 px-3.5 rounded-lg border border-[#DCE4E8] text-xs font-semibold text-[#172B36] hover:bg-[#F4F7F9]"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Retry
        </button>
      )}
    </div>
  );
}

export function LoadingSkeleton({ count = 3, className = "h-28" }) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className={`${className} bg-white rounded-lg border border-[#DCE4E8] animate-pulse`} />
      ))}
    </div>
  );
}

export function SectionHeader({ title, subtitle, actions }) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4">
      <div>
        <h2 className="text-lg font-bold text-[#172B36]">{title}</h2>
        {subtitle && <p className="text-xs text-[#64748B] mt-0.5">{subtitle}</p>}
      </div>
      {actions && <div className="flex items-center gap-2">{actions}</div>}
    </div>
  );
}

export function Tabs({ tabs, activeTab, onChange }) {
  return (
    <div className="border-b border-[#DCE4E8] flex flex-wrap gap-1">
      {tabs.map((t) => {
        const active = t.id === activeTab;
        return (
          <button
            key={t.id}
            type="button"
            onClick={() => onChange(t.id)}
            className={`px-4 py-2.5 text-sm font-semibold border-b-2 transition-colors -mb-px ${
              active
                ? "border-[#0F766E] text-[#0F766E]"
                : "border-transparent text-[#64748B] hover:text-[#172B36]"
            }`}
          >
            {t.label}
          </button>
        );
      })}
    </div>
  );
}

export function AlertBanner({ type = "info", title, message }) {
  const styles = {
    info: "bg-[#F4F7F9] border-[#DCE4E8] text-[#172B36]",
    success: "bg-[#15803D]/10 border-[#15803D]/30 text-[#172B36]",
    warning: "bg-[#D97706]/10 border-[#D97706]/30 text-[#172B36]",
    error: "bg-[#DC2626]/10 border-[#DC2626]/30 text-[#DC2626]",
  };
  return (
    <div className={`p-3.5 rounded-lg border text-xs ${styles[type] || styles.info}`}>
      {title && <p className="font-bold">{title}</p>}
      {message && <p className={title ? "mt-0.5 text-[#64748B]" : "font-medium"}>{message}</p>}
    </div>
  );
}
