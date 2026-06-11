// AI Generated Start
import type { ProjectSnapshot } from "../../../lib/types";
import { WF_LABELS } from "../../../lib/labels";
import { formatScore } from "../../../lib/format";
import { StatusPill } from "../../../components/ui";
import { goWorkbench } from "../../../lib/router";
import { TabPanel } from "../TabPanel";

export function OverviewTab({
  sessionId,
  data,
  embedded,
}: {
  sessionId: string;
  data?: ProjectSnapshot;
  embedded?: boolean;
}) {
  const session = data?.session;
  const progress = (session?.progress || {}) as Record<string, unknown>;
  const baselines = (progress.baselines || session?.baselines || {}) as { total?: number; done?: number; items?: Array<{ label?: string; status?: string }> };
  const checklist = (session?.checklist || []) as Array<{ id?: string; label?: string; done?: boolean }>;

  return (
    <div className="grid gap-4">
      {!embedded && (
        <TabPanel>
          <h3 className="font-display text-2xl font-bold">任务态势</h3>
          <div className="mt-5 grid gap-4 md:grid-cols-4">
            <Metric label="Workflow" value={WF_LABELS[data?.mission?.workflow_state || ""] || data?.mission?.workflow_state || "—"} />
            <Metric label="Budget" value={`${data?.mission?.budget_used || 0}/${data?.mission?.budget_total || 0}`} />
            <Metric label="Active" value={String(data?.mission?.active_experiments || 0)} />
            <Metric label="Best" value={formatScore(data?.mission?.best_primary_score)} />
          </div>
        </TabPanel>
      )}

      {(baselines.total || 0) > 0 && (
        <TabPanel embedded={embedded}>
          <h4 className="font-semibold">基线实验进度</h4>
          <p className="mt-1 text-sm text-coffee-700/65">
            {baselines.done}/{baselines.total} 完成
          </p>
          <ul className="mt-3 grid gap-2">
            {(baselines.items || []).map((item, i) => (
              <li key={item.label || i} className="flex items-center justify-between rounded-2xl border border-coffee-900/8 px-3 py-2 text-sm">
                <span>{item.label || "基线"}</span>
                <StatusPill tone={item.status === "succeeded" ? "done" : item.status === "running" ? "running" : "idle"}>
                  {item.status || "pending"}
                </StatusPill>
              </li>
            ))}
          </ul>
        </TabPanel>
      )}

      {!!checklist.length && (
        <TabPanel embedded={embedded}>
          <h4 className="font-semibold">进度清单</h4>
          <ul className="mt-3 grid gap-2">
            {checklist.map((item, i) => (
              <li key={item.id || i} className="flex items-center gap-2 text-sm">
                <span>{item.done ? "✓" : "○"}</span>
                <span>{item.label || item.id}</span>
              </li>
            ))}
          </ul>
        </TabPanel>
      )}

      {!!data?.attention_queue?.length && (
        <TabPanel embedded={embedded}>
          <h4 className="font-semibold">Attention Queue</h4>
          <ul className="mt-3 grid gap-2">
            {data.attention_queue.map((item, i) => (
              <li key={i}>
                <button
                  type="button"
                  className="w-full rounded-2xl border border-coffee-900/10 px-3 py-2 text-left text-sm hover:bg-ginger-50"
                  onClick={() => item.target_tab && goWorkbench(sessionId, item.target_tab)}
                >
                  <span className="font-semibold text-rust-500">[{item.severity || "info"}]</span> {item.message}
                </button>
              </li>
            ))}
          </ul>
        </TabPanel>
      )}

      {session?.activity_log && (
        <TabPanel embedded={embedded}>
          <h4 className="font-semibold">最近活动</h4>
          <pre className="mt-3 max-h-48 overflow-auto font-mono text-xs leading-6 text-coffee-800 whitespace-pre-wrap">
            {String(session.activity_log).split("\n").slice(-24).join("\n")}
          </pre>
        </TabPanel>
      )}
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-3xl border border-coffee-900/10 bg-white/55 p-4">
      <p className="text-sm text-coffee-700/60">{label}</p>
      <strong className="mt-2 block font-display text-2xl text-coffee-900">{value}</strong>
    </div>
  );
}
// AI Generated End
