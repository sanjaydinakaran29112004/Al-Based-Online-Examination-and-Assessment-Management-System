import React, { createContext, useContext, useState, useCallback } from "react";
import { CheckCircle2, AlertCircle, Info, X } from "lucide-react";

const ToastContext = createContext(null);

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  const showToast = useCallback((message, type = "info") => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4000);
  }, []);

  const removeToast = (id) => setToasts((prev) => prev.filter((t) => t.id !== id));

  return (
    <ToastContext.Provider value={{ showToast }}>
      {children}
      <div className="fixed bottom-5 right-5 z-50 flex flex-col gap-2 max-w-sm">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`flex items-center gap-3 px-4 py-3 rounded-lg border text-sm font-medium bg-white shadow-md ${
              t.type === "success"
                ? "border-[#15803D]/30 text-[#15803D]"
                : t.type === "error"
                ? "border-[#DC2626]/30 text-[#DC2626]"
                : "border-[#DCE4E8] text-[#172B36]"
            }`}
          >
            {t.type === "success" && <CheckCircle2 className="w-4 h-4 text-[#15803D] shrink-0" />}
            {t.type === "error" && <AlertCircle className="w-4 h-4 text-[#DC2626] shrink-0" />}
            {t.type === "info" && <Info className="w-4 h-4 text-[#0F766E] shrink-0" />}
            <span className="flex-1 text-[#172B36]">{t.message}</span>
            <button onClick={() => removeToast(t.id)} className="text-[#64748B] hover:text-[#172B36]">
              <X className="w-4 h-4" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  return useContext(ToastContext);
}
