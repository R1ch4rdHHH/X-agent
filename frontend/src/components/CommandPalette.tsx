// AI Generated Start
import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import { go, goWorkbench } from "../lib/router";
import { WF_LABELS } from "../lib/labels";

export function CommandPalette() {
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const sessions = useQuery({ queryKey: ["sessions", "list"], queryFn: api.sessions, enabled: open });

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setOpen((v) => !v);
      }
      if (e.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const items = useMemo(() => {
    const all = [...(sessions.data?.active || []), ...(sessions.data?.completed || [])];
    const needle = q.trim().toLowerCase();
    const filtered = needle
      ? all.filter((s) => `${s.display_name} ${s.session_id} ${s.workflow_state}`.toLowerCase().includes(needle))
      : all;
    return [
      { type: "nav" as const, label: "Mission Control", action: () => go("/launch") },
      { type: "nav" as const, label: "新建 Run", action: () => go("/projects/new") },
      { type: "nav" as const, label: "Data Vault", action: () => go("/data") },
      ...filtered.slice(0, 12).map((s) => ({
        type: "run" as const,
        label: `${s.display_name || s.session_id} · ${WF_LABELS[s.workflow_state || ""] || s.workflow_state}`,
        action: () => goWorkbench(s.session_id),
      })),
    ];
  }, [sessions.data, q]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-[90] grid place-items-start bg-coffee-900/40 px-4 pt-[12vh] backdrop-blur-sm" onClick={() => setOpen(false)}>
      <div
        className="w-full max-w-xl overflow-hidden rounded-[1.75rem] border border-coffee-900/10 bg-cream-50 shadow-card"
        onClick={(e) => e.stopPropagation()}
      >
        <input
          autoFocus
          className="w-full border-b border-coffee-900/8 bg-transparent px-5 py-4 text-base outline-none"
          placeholder="搜索 Run 或跳转页面… (Ctrl+K)"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <ul className="max-h-80 overflow-auto p-2">
          {items.map((item, i) => (
            <li key={`${item.type}-${i}`}>
              <button
                type="button"
                className="w-full rounded-2xl px-4 py-3 text-left text-sm font-semibold text-coffee-900 hover:bg-ginger-100"
                onClick={() => {
                  item.action();
                  setOpen(false);
                }}
              >
                {item.label}
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
// AI Generated End
