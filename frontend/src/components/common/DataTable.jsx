import React from "react";
import { Search, ChevronLeft, ChevronRight, Inbox } from "lucide-react";

export default function DataTable({
  columns,
  data = [],
  loading = false,
  emptyMessage = "No records found.",
  searchValue,
  onSearchChange,
  searchPlaceholder = "Search records...",
  pagination,
  onPageChange,
  toolbarExtra,
}) {
  return (
    <div className="bg-white border border-[#DCE4E8] rounded-lg overflow-hidden">
      {(onSearchChange || toolbarExtra) && (
        <div className="p-4 border-b border-[#DCE4E8] flex flex-wrap items-center justify-between gap-3 bg-white">
          {onSearchChange && (
            <div className="relative max-w-sm w-full">
              <Search className="w-4 h-4 text-[#64748B] absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchValue || ""}
                onChange={(e) => onSearchChange(e.target.value)}
                placeholder={searchPlaceholder}
                className="w-full h-[40px] pl-10 pr-3.5 text-sm bg-[#F4F7F9]/70 border border-[#DCE4E8] rounded-lg text-[#172B36] placeholder:text-[#64748B] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#0F766E]/20 focus:border-[#0F766E]"
              />
            </div>
          )}
          {toolbarExtra && <div className="flex flex-wrap items-center gap-2">{toolbarExtra}</div>}
        </div>
      )}

      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="bg-[#F4F7F9] border-b border-[#DCE4E8]">
              {columns.map((col) => (
                <th
                  key={col.key}
                  className="px-4 py-3 text-[12px] font-semibold uppercase tracking-wider text-[#64748B] whitespace-nowrap"
                >
                  {col.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-[#DCE4E8] text-[13px]">
            {loading ? (
              Array.from({ length: 4 }).map((_, idx) => (
                <tr key={idx} className="h-[50px]">
                  {columns.map((col) => (
                    <td key={col.key} className="px-4 py-3">
                      <div className="h-4 bg-[#F4F7F9] rounded animate-pulse w-3/4" />
                    </td>
                  ))}
                </tr>
              ))
            ) : data.length === 0 ? (
              <tr>
                <td colSpan={columns.length} className="px-4 py-12 text-center">
                  <div className="flex flex-col items-center gap-2 text-[#64748B]">
                    <Inbox className="w-7 h-7 text-[#0891B2]" />
                    <span className="text-sm font-medium">{emptyMessage}</span>
                  </div>
                </td>
              </tr>
            ) : (
              data.map((row, idx) => (
                <tr key={row.id || row._id || idx} className="min-h-[50px] hover:bg-[#F4F7F9]/60 transition-colors">
                  {columns.map((col) => (
                    <td key={col.key} className="px-4 py-3 text-[#172B36] align-middle">
                      {col.render ? col.render(row) : row[col.key] ?? "—"}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {pagination && pagination.totalPages > 1 && (
        <div className="px-4 py-3 border-t border-[#DCE4E8] bg-[#F4F7F9]/60 flex items-center justify-between text-xs text-[#64748B]">
          <span>
            Page <strong className="text-[#172B36]">{pagination.page}</strong> of{" "}
            <strong className="text-[#172B36]">{pagination.totalPages}</strong> ({pagination.total} records)
          </span>
          <div className="flex items-center gap-1.5">
            <button
              disabled={pagination.page <= 1}
              onClick={() => onPageChange(pagination.page - 1)}
              className="p-1.5 rounded-lg border border-[#DCE4E8] bg-white disabled:opacity-40 hover:bg-[#F4F7F9]"
              aria-label="Previous page"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <button
              disabled={pagination.page >= pagination.totalPages}
              onClick={() => onPageChange(pagination.page + 1)}
              className="p-1.5 rounded-lg border border-[#DCE4E8] bg-white disabled:opacity-40 hover:bg-[#F4F7F9]"
              aria-label="Next page"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
