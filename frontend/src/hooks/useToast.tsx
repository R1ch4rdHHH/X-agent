// AI Generated Start
import { createContext, useCallback, useContext, useMemo, useState, type PropsWithChildren } from "react";

type ToastItem = { id: number; message: string; tone: "info" | "error" | "success" };

const ToastContext = createContext<{
  push: (message: string, tone?: ToastItem["tone"]) => void;
} | null>(null);

export function ToastProvider({ children }: PropsWithChildren) {
  const [items, setItems] = useState<ToastItem[]>([]);
  const push = useCallback((message: string, tone: ToastItem["tone"] = "info") => {
    const id = Date.now() + Math.random();
    setItems((prev) => [...prev, { id, message, tone }]);
    window.setTimeout(() => setItems((prev) => prev.filter((t) => t.id !== id)), 4200);
  }, []);
  const value = useMemo(() => ({ push }), [push]);
  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="pointer-events-none fixed bottom-6 right-6 z-[100] grid gap-2">
        {items.map((t) => (
          <div
            key={t.id}
            className={`pointer-events-auto rounded-2xl border px-4 py-3 text-sm font-semibold shadow-card backdrop-blur ${
              t.tone === "error"
                ? "border-rust-500/30 bg-rust-500/10 text-rust-600"
                : t.tone === "success"
                  ? "border-emerald-700/20 bg-emerald-50 text-emerald-800"
                  : "border-coffee-900/10 bg-cream-50/95 text-coffee-900"
            }`}
          >
            {t.message}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast must be used within ToastProvider");
  return ctx;
}
// AI Generated End
