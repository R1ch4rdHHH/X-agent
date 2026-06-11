// AI Generated Start
import type { TrainingRun } from "./types";
import { resolveRunScore } from "./experimentRuns";

export function formatRunScore(run?: {
  primary_score?: number | string | null;
  metrics_json?: string | Record<string, unknown> | null;
}) {
  if (!run) return "—";
  const resolved = resolveRunScore(run as TrainingRun);
  if (resolved != null) return resolved.toFixed(4);
  if (run.primary_score == null || run.primary_score === "") return "—";
  const ps = Number(run.primary_score);
  let metrics = run.metrics_json;
  if (typeof metrics === "string" && metrics) {
    try {
      metrics = JSON.parse(metrics) as Record<string, unknown>;
    } catch {
      metrics = null;
    }
  }
  const cost = (metrics as Record<string, unknown> | null)?.final_cost;
  if (cost != null && Math.abs(ps) < 1e-6) {
    return `0.0000 (业务成本=${cost})`;
  }
  if (cost != null) {
    return `${ps.toFixed(4)} (cost=${cost})`;
  }
  return ps.toFixed(4);
}

export function formatScore(value?: number | string | null) {
  if (value == null || value === "") return "—";
  const n = Number(value);
  return Number.isFinite(n) ? n.toFixed(4) : String(value);
}

export function shortId(id?: string, len = 8) {
  if (!id) return "—";
  return id.length > len ? `${id.slice(0, len)}…` : id;
}
// AI Generated End
