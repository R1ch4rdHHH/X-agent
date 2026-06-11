// AI Generated Start
import type { SearchRound, TrainingRun } from "./types";

export function resolveRunRound(run: TrainingRun): number | null {
  const candidates: Array<number | string | null | undefined> = [run.search_round, run.round_id];
  for (const raw of candidates) {
    if (raw == null || raw === "") continue;
    const n = Number(raw);
    if (Number.isFinite(n)) return n;
  }
  return null;
}

export function formatRunRoundLabel(round: number | null | undefined): string {
  if (round == null || !Number.isFinite(round)) return "—";
  if (round === 0) return "基线";
  return `第 ${round} 轮`;
}

export function resolveRunScore(run: TrainingRun): number | null {
  const direct = Number(run.primary_score);
  if (Number.isFinite(direct)) return direct;
  const mj = run.metrics_json;
  if (!mj) return null;
  let obj: Record<string, unknown> | null = null;
  if (typeof mj === "string") {
    try {
      obj = JSON.parse(mj) as Record<string, unknown>;
    } catch {
      obj = null;
    }
  } else if (typeof mj === "object") {
    obj = mj as Record<string, unknown>;
  }
  if (!obj) return null;
  const fallbackKeys = ["primary_score", "score", "f1_macro", "auc", "accuracy", "val_loss"];
  for (const k of fallbackKeys) {
    const val = Number(obj[k]);
    if (Number.isFinite(val)) return val;
  }
  return null;
}

export function formatResolvedScore(run: TrainingRun): string {
  const score = resolveRunScore(run);
  if (score == null) return "—";
  return score.toFixed(4);
}

export function resolveSearchRoundNumber(round: SearchRound, index = 0): number {
  const candidates = [round.round, (round as SearchRound & { round_id?: number }).round_id];
  for (const raw of candidates) {
    const n = Number(raw);
    if (Number.isFinite(n) && n > 0) return n;
  }
  return index + 1;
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
