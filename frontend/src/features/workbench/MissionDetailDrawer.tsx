// AI Generated Start
import { useQuery } from "@tanstack/react-query";
import { useRunLogsIncremental } from "../../hooks/useRunLogsIncremental";
import { X } from "lucide-react";
import { useEffect } from "react";
import { Button } from "../../components/ui";
import { api } from "../../lib/api";
import { cn } from "../../lib/cn";

export type MissionDrawerKind = "llm" | "logs" | "code" | "manifest" | "traces" | null;

export function MissionDetailDrawer({
  open,
  kind,
  sessionId,
  runId,
  llmPreview,
  onClose,
}: {
  open: boolean;
  kind: MissionDrawerKind;
  sessionId: string;
  runId?: string | null;
  llmPreview?: string;
  onClose: () => void;
}) {
  const runLog = useRunLogsIncremental(
    sessionId,
    runId,
    open && kind === "logs" && !!runId,
    open && kind === "logs" ? 2000 : false,
  );
  const code = useQuery({
    queryKey: ["mission-drawer-code", sessionId, runId],
    queryFn: () => api.trainingCode(sessionId, runId!),
    enabled: open && kind === "code" && !!runId,
  });
  const manifest = useQuery({
    queryKey: ["mission-drawer-manifest", sessionId],
    queryFn: () => api.manifest(sessionId),
    enabled: open && kind === "manifest",
  });
  const traces = useQuery({
    queryKey: ["mission-drawer-traces", sessionId],
    queryFn: () => api.llmTraces(sessionId),
    enabled: open && (kind === "traces" || kind === "llm"),
    refetchInterval: open && kind === "llm" ? 1200 : false,
  });

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open || !kind) return null;

  const titles: Record<Exclude<MissionDrawerKind, null>, string> = {
    llm: "LLM 对话",
    logs: "训练日志",
    code: "训练代码",
    manifest: "模型结构 / Manifest",
    traces: "LLM Traces",
  };

  let body = "";
  if (kind === "logs") {
    body = runLog.data?.log || (runLog.isLoading ? "加载中…" : "暂无日志");
  } else if (kind === "code") {
    const payload = code.data;
    const parts: string[] = [];
    if (payload?.model_structure) parts.push(`# 模型结构\n${payload.model_structure}`);
    if (payload?.files) {
      for (const [name, text] of Object.entries(payload.files)) {
        parts.push(`# ${name}\n${text}`);
      }
    }
    body = parts.length ? parts.join("\n\n") : code.isLoading ? "加载中…" : "暂无训练代码";
  } else if (kind === "manifest") {
    body = manifest.isLoading ? "加载中…" : JSON.stringify(manifest.data?.manifest || {}, null, 2);
  } else if (kind === "llm") {
    const traceText = JSON.stringify(traces.data?.traces || [], null, 2);
    body = [llmPreview?.trim(), traceText].filter(Boolean).join("\n\n---\n\n");
  } else {
    body = traces.isLoading ? "加载中…" : JSON.stringify(traces.data?.traces || [], null, 2);
  }

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-coffee-900/35 backdrop-blur-sm" onClick={onClose}>
      <aside
        className={cn(
          "flex h-full w-full max-w-xl flex-col border-l border-coffee-900/15 bg-cream-50 shadow-card",
          "animate-rise-in",
        )}
        onClick={(e) => e.stopPropagation()}
      >
        <header className="flex items-center justify-between border-b border-coffee-900/10 px-5 py-4">
          <h3 className="font-display text-lg font-bold text-coffee-900">{titles[kind]}</h3>
          <Button variant="ghost" className="!px-2.5 !py-2" onClick={onClose}>
            <X className="h-4 w-4" />
          </Button>
        </header>
        <div className="min-h-0 flex-1 overflow-y-auto p-5">
          {runId && (kind === "logs" || kind === "code") && (
            <p className="mb-3 font-mono text-xs text-coffee-700/60">实验 {runId}</p>
          )}
          <pre className="whitespace-pre-wrap rounded-2xl bg-coffee-900 p-4 font-mono text-xs leading-6 text-ginger-100">{body}</pre>
        </div>
      </aside>
    </div>
  );
}
// AI Generated End
