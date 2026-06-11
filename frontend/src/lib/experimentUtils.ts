// AI Generated Start
import type { SearchRound, TrainingRun } from "./types";

export function parseMetricsJson(
  mj?: string | Record<string, unknown> | null,
): Record<string, unknown> | null {
  if (!mj) return null;
  if (typeof mj === "object") return mj;
  try {
    return JSON.parse(mj) as Record<string, unknown>;
  } catch {
    return null;
  }
}

/** Backend ExperimentStore uses `round_id`; legacy UI used `search_round`. */
export function resolveRunRound(run: TrainingRun): number | null {
  const direct = Number(run.search_round ?? (run as TrainingRun & { round_id?: number }).round_id);
  if (Number.isFinite(direct)) return direct;
  const params = parseMetricsJson(null);
  void params;
  const raw = (run as TrainingRun & { params_json?: string | Record<string, unknown> }).params_json;
  let p: Record<string, unknown> | null = null;
  if (typeof raw === "string" && raw) {
    try {
      p = JSON.parse(raw) as Record<string, unknown>;
    } catch {
      p = null;
    }
  } else if (raw && typeof raw === "object") {
    p = raw as Record<string, unknown>;
  }
  const fromParams = Number(p?.round_id);
  if (Number.isFinite(fromParams)) return fromParams;
  return null;
}

export function formatRoundLabel(round: number | null | undefined): string {
  if (round == null || !Number.isFinite(round)) return "—";
  if (round === 0) return "基线";
  return `第 ${round} 轮`;
}

export function resolveSearchRoundNumber(round: SearchRound): number | null {
  const n = Number(round.round ?? round.round_id);
  return Number.isFinite(n) ? n : null;
}

export function resolveRunScore(run: TrainingRun): number | null {
  const direct = Number(run.primary_score);
  if (Number.isFinite(direct)) return direct;
  const obj = parseMetricsJson(run.metrics_json);
  if (!obj) return null;
  const fallbackKeys = ["primary_score", "score", "f1_macro", "auc", "accuracy", "val_auc", "test_auc"];
  for (const k of fallbackKeys) {
    const val = Number(obj[k]);
    if (Number.isFinite(val)) return val;
  }
  return null;
}

export function normalizeTrainingRun(run: TrainingRun): TrainingRun {
  const round = resolveRunRound(run);
  return {
    ...run,
    search_round: round ?? run.search_round,
    round_id: (run as TrainingRun & { round_id?: number }).round_id ?? round ?? undefined,
  };
}
// AI Generated End
