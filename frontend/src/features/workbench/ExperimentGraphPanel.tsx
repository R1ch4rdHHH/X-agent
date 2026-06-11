// AI Generated Start
import { formatResolvedScore, formatRunRoundLabel, resolveRunRound } from "../../lib/experimentRuns";
import type { TrainingRun } from "../../lib/types";

type GraphNode = {
  id?: string;
  label?: string;
  kind?: string;
  status?: string;
  primary_score?: number | string | null;
  round_id?: number | string | null;
};

type GraphPayload = {
  nodes?: GraphNode[];
  edges?: Array<{ from?: string; to?: string; kind?: string }>;
  rounds?: Array<{ round_id?: number; proposal_brief?: string; experiment_ids?: string[] }>;
};

export function ExperimentGraphPanel({ graph, runs }: { graph?: GraphPayload | null; runs: TrainingRun[] }) {
  const nodes = (graph?.nodes || []).filter((n) => n.kind !== "round");
  const roundNodes = (graph?.nodes || []).filter((n) => n.kind === "round");
  const edges = graph?.edges || [];

  if (!nodes.length && !roundNodes.length && !runs.length) {
    return <p className="text-sm text-coffee-700/65">暂无实验图数据；运行搜索后将展示节点与血缘关系。</p>;
  }

  return (
    <div className="grid min-w-0 gap-4">
      {!!roundNodes.length && (
        <div className="min-w-0">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-coffee-700/55">搜索轮次</p>
          <ul className="grid min-w-0 gap-2">
            {roundNodes.map((n) => (
              <li key={n.id} className="min-w-0 rounded-2xl border border-coffee-900/10 px-3 py-2 text-sm">
                <span className="font-semibold">{n.label || n.id}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      {!!nodes.length && (
        <div className="min-w-0 overflow-x-auto">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-coffee-700/55">实验节点</p>
          <table className="w-full min-w-[28rem] text-left text-sm">
            <thead className="text-xs uppercase text-coffee-700/60">
              <tr>
                <th className="px-2 py-1">ID</th>
                <th className="px-2 py-1">轮次</th>
                <th className="px-2 py-1">状态</th>
                <th className="px-2 py-1">Score</th>
              </tr>
            </thead>
            <tbody>
              {nodes.slice(0, 40).map((n) => {
                const run = runs.find((r) => r.experiment_id === n.id);
                const round = resolveRunRound(run || { round_id: n.round_id });
                return (
                  <tr key={n.id} className="border-t border-coffee-900/6">
                    <td className="max-w-[8rem] truncate px-2 py-1.5 font-mono text-xs">{n.label || n.id}</td>
                    <td className="px-2 py-1.5">{formatRunRoundLabel(round)}</td>
                    <td className="px-2 py-1.5">{n.status || run?.status || "—"}</td>
                    <td className="px-2 py-1.5">
                      {run
                        ? formatResolvedScore(run)
                        : (() => {
                            const s = Number(n.primary_score);
                            return Number.isFinite(s) ? s.toFixed(4) : "—";
                          })()}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      {!!edges.length && (
        <p className="text-xs text-coffee-700/55">{edges.length} 条血缘边 · 完整 JSON 可在日志/调试中查看</p>
      )}
    </div>
  );
}
// AI Generated End
