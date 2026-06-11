// AI Generated Start
import { useMemo, useState } from "react";
import type { ProjectSnapshot, SearchRound, TrainingRun } from "../../../lib/types";
import { formatRunRoundLabel, normalizeTrainingRun, resolveRunRound, resolveSearchRoundNumber } from "../../../lib/experimentRuns";
import { ExperimentGraphPanel } from "../ExperimentGraphPanel";
import { ExperimentTable } from "../ExperimentTable";
import { MetricChart } from "../MetricChart";
import { TabPanel } from "../TabPanel";
import { goWorkbench } from "../../../lib/router";

export function ExperimentsTab({
  sessionId,
  data,
  onOpenRunLogs,
  embedded,
}: {
  sessionId: string;
  data?: ProjectSnapshot;
  onOpenRunLogs: (runId: string) => void;
  embedded?: boolean;
}) {
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [roundFilter, setRoundFilter] = useState("all");
  const graph = data?.session?.experiment_graph;

  const runs = useMemo(
    () => ((data?.session?.training_runs || []) as TrainingRun[]).map(normalizeTrainingRun),
    [data?.session?.training_runs],
  );
  const rounds = useMemo(
    () => [...new Set(runs.map((r) => resolveRunRound(r)).filter((n): n is number => n != null))].sort((a, b) => a - b),
    [runs],
  );
  const filtered = useMemo(
    () => (roundFilter === "all" ? runs : runs.filter((r) => String(resolveRunRound(r)) === roundFilter)),
    [runs, roundFilter],
  );
  const timeline = (data?.session?.search_rounds || []) as SearchRound[];
  const byStatus = ((data?.session?.progress as Record<string, unknown>)?.experiments as { by_status?: Record<string, number> })
    ?.by_status;

  return (
    <div className="grid min-w-0 max-w-full gap-4">
      <TabPanel embedded={embedded} className="min-w-0">
        <div className="flex min-w-0 flex-wrap items-center justify-between gap-3">
          {!embedded && <h3 className="font-display text-2xl font-bold">Experiment Lab</h3>}
          {embedded && <h4 className="font-semibold">实验曲线</h4>}
          <select className="rounded-2xl border border-coffee-900/12 px-3 py-2 text-sm" value={roundFilter} onChange={(e) => setRoundFilter(e.target.value)}>
            <option value="all">全部轮次</option>
            {rounds.map((r) => (
              <option key={r} value={String(r)}>
                {formatRunRoundLabel(r)}
              </option>
            ))}
          </select>
        </div>
        <div className="mt-4 min-w-0">
          <MetricChart runs={filtered} selected={selected} />
        </div>
        {byStatus && (
          <div className="mt-4 flex flex-wrap gap-2">
            {Object.entries(byStatus).map(([k, v]) => (
              <span key={k} className="rounded-full bg-coffee-900/5 px-3 py-1 text-xs font-semibold">
                {k}: {v}
              </span>
            ))}
          </div>
        )}
      </TabPanel>

      <TabPanel embedded={embedded} className="min-w-0">
        <ExperimentTable
          runs={filtered}
          selected={selected}
          onSelect={setSelected}
          onOpenLogs={onOpenRunLogs}
          onOpenArtifacts={(id, focus) => goWorkbench(sessionId, "artifacts", "training-code", id, focus)}
        />
      </TabPanel>

      {!!timeline.length && (
        <TabPanel embedded={embedded} className="min-w-0">
          <h4 className="font-semibold">搜索轮次时间线</h4>
          <div className="mt-3 grid min-w-0 gap-3">
            {timeline.map((r, idx) => {
              const roundNum = resolveSearchRoundNumber(r, idx);
              return (
                <details key={`${roundNum}-${idx}`} className="min-w-0 rounded-2xl border border-coffee-900/10 px-4 py-3" open={idx === timeline.length - 1}>
                  <summary className="cursor-pointer font-semibold">
                    {formatRunRoundLabel(roundNum)} · {(r.experiment_ids || []).length} 条实验
                  </summary>
                  <p className="mt-2 break-words text-sm text-coffee-700/70">{r.proposal_brief || r.round_summary || r.action}</p>
                </details>
              );
            })}
          </div>
        </TabPanel>
      )}

      {graph != null && (
        <TabPanel embedded={embedded} className="min-w-0">
          <h4 className="font-semibold">实验图 (Agent Map)</h4>
          <div className="mt-3 min-w-0">
            <ExperimentGraphPanel graph={graph as Parameters<typeof ExperimentGraphPanel>[0]["graph"]} runs={runs} />
          </div>
        </TabPanel>
      )}
    </div>
  );
}
// AI Generated End
