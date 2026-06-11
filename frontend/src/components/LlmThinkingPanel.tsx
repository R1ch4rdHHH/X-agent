// AI Generated Start
import { BrainCircuit, Loader2 } from "lucide-react";
import type { LlmActivity } from "../lib/types";

export function LlmThinkingPanel({
  activity,
  pendingLabel,
  className = "",
}: {
  activity?: LlmActivity | null;
  pendingLabel?: string;
  className?: string;
}) {
  const label = activity?.label || pendingLabel || "LLM 正在思考";
  const tokens = activity?.token_count ?? 0;
  const chars = activity?.char_count ?? 0;
  const preview = activity?.preview?.trim();

  return (
    <div
      className={`rounded-3xl border border-ginger-400/35 bg-ginger-100/40 p-5 ${className}`}
      role="status"
      aria-live="polite"
    >
      <div className="flex items-start gap-3">
        <span className="grid h-10 w-10 shrink-0 place-items-center rounded-2xl bg-coffee-900 text-ginger-100">
          <Loader2 className="h-5 w-5 animate-spin" />
        </span>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <BrainCircuit className="h-4 w-4 text-coffee-900" />
            <p className="font-semibold text-coffee-900">{label}</p>
          </div>
          <p className="mt-1 text-sm text-coffee-700/75">
            系统运行正常，正在调用大模型处理。请稍候，无需刷新页面。
          </p>
          <p className="mt-2 font-mono text-xs text-coffee-800/80">
            {tokens > 0 ? (
              <>
                已接收约 <strong>{tokens}</strong> tokens
                {chars > 0 ? ` · ${chars} 字符` : ""}
              </>
            ) : (
              <>等待模型响应…（连接与排队可能需数秒）</>
            )}
          </p>
          {preview && (
            <pre className="mt-3 max-h-28 overflow-auto rounded-2xl bg-coffee-900/90 p-3 font-mono text-[11px] leading-5 text-ginger-100 whitespace-pre-wrap">
              {preview}
              <span className="animate-pulse">▍</span>
            </pre>
          )}
        </div>
      </div>
    </div>
  );
}
// AI Generated End
