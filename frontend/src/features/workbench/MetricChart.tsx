// AI Generated Start
import type { TrainingRun } from "../../lib/types";
import { resolveRunScore } from "../../lib/experimentRuns";

export function MetricChart({ runs, selected }: { runs: TrainingRun[]; selected: Set<string> }) {
  const rows = runs.filter((r) => !selected.size || (r.experiment_id && selected.has(r.experiment_id)));
  const scored = rows
    .map((r) => ({ id: r.experiment_id || "", score: resolveRunScore(r) }))
    .filter((r): r is { id: string; score: number } => r.score != null && Number.isFinite(r.score));
  if (!scored.length) {
    return <p className="text-sm text-coffee-700/65">勾选实验行以绘制得分曲线（或等待成功实验）。</p>;
  }
  const max = Math.max(...scored.map((s) => s.score), 0.01);
  const min = Math.min(...scored.map((s) => s.score), 0);
  const range = max - min || 1;
  const w = 560;
  const h = 200;
  const left = 52;
  const right = 16;
  const top = 16;
  const bottom = 32;
  const tickValues = [0, 0.25, 0.5, 0.75, 1].map((t) => min + t * range);
  const points = scored.map((s, i) => {
    const x = left + (i / Math.max(1, scored.length - 1)) * (w - left - right);
    const y = h - bottom - ((s.score - min) / range) * (h - top - bottom);
    return { ...s, x, y };
  });
  const pts = points.map((p) => `${p.x},${p.y}`).join(" ");
  return (
    <div className="min-w-0 max-w-full">
      <div className="overflow-x-auto">
        <svg viewBox={`0 0 ${w} ${h}`} className="h-auto w-full min-w-[20rem] max-w-full text-ginger-500" preserveAspectRatio="xMidYMid meet">
          <text x={4} y={12} className="fill-coffee-700 text-[10px] font-semibold">
            Score
          </text>
          {tickValues.map((val, i) => {
            const t = i / Math.max(1, tickValues.length - 1);
            const y = h - bottom - t * (h - top - bottom);
            return (
              <g key={val}>
                <line x1={left} y1={y} x2={w - right} y2={y} stroke="currentColor" strokeOpacity="0.12" />
                <text x={left - 6} y={y + 3} textAnchor="end" className="fill-coffee-700 text-[9px]">
                  {val.toFixed(3)}
                </text>
              </g>
            );
          })}
          <polyline fill="none" stroke="currentColor" strokeWidth="2.5" points={pts} />
          {points.map((p) => (
            <circle key={p.id || `${p.x}-${p.y}`} cx={p.x} cy={p.y} r={4} fill="currentColor">
              <title>{`${p.id || "run"}: ${p.score.toFixed(4)}`}</title>
            </circle>
          ))}
        </svg>
      </div>
      <p className="mt-2 text-xs text-coffee-700/55">{scored.length} 个实验 · primary_score</p>
    </div>
  );
}
// AI Generated End
