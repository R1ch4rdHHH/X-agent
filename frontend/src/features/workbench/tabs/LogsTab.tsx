// AI Generated Start
import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { useRunLogsIncremental } from "../../../hooks/useRunLogsIncremental";
import { api } from "../../../lib/api";
import type { ProjectSnapshot, TrainingRun } from "../../../lib/types";
import { Button } from "../../../components/ui";
import { TabPanel } from "../TabPanel";

export function LogsTab({
  sessionId,
  data,
  activeRunId,
  onSelectRun,
  embedded,
  isActiveTab = true,
}: {
  sessionId: string;
  data?: ProjectSnapshot;
  activeRunId?: string | null;
  onSelectRun: (id: string | null) => void;
  embedded?: boolean;
  /** When false, pause polling (tab not visible). */
  isActiveTab?: boolean;
}) {
  const locked = Boolean(data?.actions?.locked);

  const sessionLog = useQuery({
    queryKey: ["session-logs", sessionId],
    queryFn: () => api.sessionLogs(sessionId),
    refetchInterval: isActiveTab ? 3000 : false,
  });
  const runLog = useRunLogsIncremental(
    sessionId,
    activeRunId,
    !!activeRunId,
    isActiveTab && !!activeRunId ? 2500 : false,
  );

  const sessionText =
    sessionLog.data?.log || String(data?.session?.activity_log || "");
  const runText = runLog.data?.log || "";
  const text = activeRunId ? runText || sessionText : sessionText;

  function exportLog() {
    const blob = new Blob([text], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${sessionId}${activeRunId ? `-${activeRunId}` : ""}-logs.txt`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const runs = useMemo(() => data?.session?.training_runs || [], [data?.session?.training_runs]);

  return (
    <TabPanel embedded={embedded}>
      <div className="flex flex-wrap items-center gap-2">
        <select
          className="rounded-2xl border border-coffee-900/12 px-3 py-2 text-sm"
          value={activeRunId || ""}
          onChange={(e) => onSelectRun(e.target.value || null)}
        >
          <option value="">任务全量日志（活动/LLM/编译/训练）</option>
          {runs.map((r: TrainingRun) => (
            <option key={r.experiment_id} value={r.experiment_id}>
              {r.experiment_id?.slice(0, 12)}… ({r.status})
            </option>
          ))}
        </select>
        <Button variant="ghost" onClick={exportLog}>
          导出日志
        </Button>
      </div>
      {activeRunId && locked && (
        <p className="mt-2 text-xs text-coffee-700/60">已自动跟随当前训练实验日志</p>
      )}
      {(sessionLog.isError || runLog.isError) && (
        <p className="mt-2 rounded-2xl border border-rust-500/25 bg-rust-500/10 px-3 py-2 text-xs text-rust-700">
          {sessionLog.isError
            ? sessionLog.error instanceof Error
              ? sessionLog.error.message
              : "会话日志加载失败"
            : runLog.error instanceof Error
              ? runLog.error.message
              : "实验日志加载失败"}
        </p>
      )}
      {activeRunId && !runText && sessionText && (
        <p className="mt-2 text-xs text-coffee-700/60">
          该实验 logs.txt 为空或尚未写入；下方为任务全量日志（含其它实验片段）。
        </p>
      )}
      <pre className="mt-4 max-h-[36rem] overflow-auto rounded-3xl bg-coffee-900 p-4 font-mono text-xs leading-6 text-ginger-100 whitespace-pre-wrap">
        {sessionLog.isLoading && !text ? "加载中…" : text || "暂无日志"}
      </pre>
    </TabPanel>
  );
}
// AI Generated End
