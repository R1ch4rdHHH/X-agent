// AI Generated Start
import { useMemo, useState } from "react";
import type { TrainingRun } from "../../lib/types";
import { STATUS_LABELS } from "../../lib/labels";
import { formatResolvedScore, resolveRunRound, resolveRunScore, formatRunRoundLabel } from "../../lib/experimentRuns";
import { shortId } from "../../lib/format";

type SortKey = "score-desc" | "score-asc" | "round-desc";

export function ExperimentTable({
  runs,
  selected,
  onSelect,
  onOpenLogs,
  onOpenArtifacts,
}: {
  runs: TrainingRun[];
  selected: Set<string>;
  onSelect: (ids: Set<string>) => void;
  onOpenLogs?: (experimentId: string) => void;
  onOpenArtifacts?: (experimentId: string, focus: "code" | "structure") => void;
}) {
  const [filter, setFilter] = useState("");
  const [sort, setSort] = useState<SortKey>("score-desc");

  const rows = useMemo(() => {
    let list = [...runs];
    const needle = filter.trim().toLowerCase();
    if (needle) {
      list = list.filter((r) =>
        [r.experiment_id, r.runner_type, r.status, r.directive_id].join(" ").toLowerCase().includes(needle),
      );
    }
    list.sort((a, b) => {
      const sa = resolveRunScore(a) ?? -Infinity;
      const sb = resolveRunScore(b) ?? -Infinity;
      if (sort === "score-desc") return sb - sa;
      if (sort === "score-asc") return sa - sb;
      return (resolveRunRound(b) ?? 0) - (resolveRunRound(a) ?? 0);
    });
    return list;
  }, [runs, filter, sort]);

  function toggle(id?: string) {
    if (!id) return;
    const next = new Set(selected);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    onSelect(next);
  }

  return (
    <div className="grid min-w-0 gap-3">
      <div className="flex min-w-0 flex-wrap gap-2">
        <input
          className="min-w-0 flex-1 rounded-2xl border border-coffee-900/12 bg-white/65 px-3 py-2 text-sm"
          placeholder="筛选 ID / runner / 状态…"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        />
        <select className="rounded-2xl border border-coffee-900/12 bg-white/65 px-3 py-2 text-sm" value={sort} onChange={(e) => setSort(e.target.value as SortKey)}>
          <option value="score-desc">得分 ↓</option>
          <option value="score-asc">得分 ↑</option>
          <option value="round-desc">轮次 ↓</option>
        </select>
        <span className="self-center text-xs text-coffee-700/55">已选 {selected.size}</span>
      </div>
      <div className="min-w-0 overflow-x-auto rounded-3xl border border-coffee-900/10">
        <table className="w-full min-w-[52rem] text-left text-sm">
          <thead className="bg-coffee-900/5 text-xs uppercase text-coffee-700/65">
            <tr>
              <th className="px-3 py-2" />
              <th className="px-3 py-2">轮次</th>
              <th className="px-3 py-2">实验 ID</th>
              <th className="px-3 py-2">Runner</th>
              <th className="px-3 py-2">状态</th>
              <th className="px-3 py-2">Score</th>
              <th className="px-3 py-2">模型代码</th>
              <th className="px-3 py-2">模型结构</th>
              <th className="px-3 py-2">日志</th>
            </tr>
          </thead>
          <tbody>
            {!rows.length && (
              <tr>
                <td colSpan={9} className="px-4 py-6 text-coffee-700/65">尚无训练运行</td>
              </tr>
            )}
            {rows.map((r) => (
              <tr key={r.experiment_id} className="border-t border-coffee-900/6 hover:bg-ginger-50/40">
                <td className="px-3 py-2">
                  <input type="checkbox" checked={!!r.experiment_id && selected.has(r.experiment_id)} onChange={() => toggle(r.experiment_id)} />
                </td>
                <td className="whitespace-nowrap px-3 py-2">{formatRunRoundLabel(resolveRunRound(r))}</td>
                <td className="max-w-[10rem] truncate px-3 py-2 font-mono text-xs" title={r.experiment_id}>
                  {shortId(r.experiment_id, 10)}
                </td>
                <td className="px-3 py-2">{r.runner_type || "—"}</td>
                <td className="px-3 py-2">{STATUS_LABELS[r.status || ""] || r.status}</td>
                <td className="whitespace-nowrap px-3 py-2 font-mono text-xs">{formatResolvedScore(r)}</td>
                <td className="px-3 py-2">
                  {r.experiment_id && onOpenArtifacts && (
                    <button
                      type="button"
                      className="text-xs font-semibold text-coffee-900 underline"
                      onClick={() => onOpenArtifacts(r.experiment_id!, "code")}
                    >
                      查看代码
                    </button>
                  )}
                </td>
                <td className="px-3 py-2">
                  {r.experiment_id && onOpenArtifacts && (
                    <button
                      type="button"
                      className="text-xs font-semibold text-coffee-900 underline"
                      onClick={() => onOpenArtifacts(r.experiment_id!, "structure")}
                    >
                      查看结构
                    </button>
                  )}
                </td>
                <td className="px-3 py-2">
                  {r.experiment_id && onOpenLogs && (
                    <button type="button" className="text-xs font-semibold text-coffee-900 underline" onClick={() => onOpenLogs(r.experiment_id!)}>
                      查看
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
// AI Generated End
