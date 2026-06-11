// AI Generated Start
import type { ProjectSnapshot, SearchRound, SessionSummary, TrainingRun } from "./types";

export const SEARCH_PHASES = [
  { id: "propose", label: "Propose", hint: "生成搜索方向" },
  { id: "modify", label: "Modify", hint: "生成架构 DSL" },
  { id: "execute", label: "Execute", hint: "排队训练" },
  { id: "training", label: "Training", hint: "训练子进程" },
  { id: "reflect", label: "Reflect", hint: "本轮反思" },
] as const;

export type SearchPhaseId = (typeof SEARCH_PHASES)[number]["id"] | "round_review" | "llm" | "baselining" | "queued";

export type CurrentTask = {
  kind?: string;
  label?: string;
  phase?: string;
  progress_pct?: number | null;
  experiment_id?: string;
  eta_at?: string;
  message?: string;
};

export type ActiveRun = {
  experiment_id?: string;
  status?: string;
  runner_type?: string;
  pct?: number | null;
  message?: string;
  is_baseline?: boolean;
};

export type MissionAlert = {
  tone: "info" | "running" | "warning" | "error" | "review";
  title: string;
  detail?: string;
  canStop?: boolean;
};

export type MissionViewModel = {
  visible: boolean;
  missionKind: "search" | "baseline" | "workflow";
  taskLabel: string;
  taskType?: string;
  jobStatus?: string;
  currentRound: number;
  maxRounds: number | null;
  currentPhase: SearchPhaseId;
  phaseLabel: string;
  startedAt?: string;
  currentTask?: CurrentTask;
  activeRun?: ActiveRun;
  experimentsActive: number;
  byStatus?: Record<string, number>;
  completedRounds: SearchRound[];
  roundReviewWaiting: boolean;
  alert?: MissionAlert;
  failedExperiments: number;
};

const LLM_PHASES = new Set<SearchPhaseId>(["propose", "modify", "reflect", "llm"]);

function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" ? (value as Record<string, unknown>) : {};
}

function phaseIndex(phase: string): number {
  return SEARCH_PHASES.findIndex((p) => p.id === phase);
}

export function isLlmPhase(phase: SearchPhaseId): boolean {
  return LLM_PHASES.has(phase);
}

export function shouldShowMissionTracker(data?: ProjectSnapshot): boolean {
  if (!data) return false;
  const session = data.session;
  const pending = asRecord(session?.pending_task);
  const phase = String(pending.phase || "");
  const ptype = String(pending.type || "");
  const wf = String(data.mission?.workflow_state || "");
  const locked = Boolean(data.actions?.locked);

  if (phase === "round_review") return true;
  if (locked && ["run_search", "auto_search", "baselining"].includes(ptype)) return true;
  if (wf === "searching" || wf === "optimizing") return true;
  if (wf === "baselining" && (locked || session?.baseline_running)) return true;
  return false;
}

function resolveRoundNumbers(data: ProjectSnapshot, runs: TrainingRun[]): { current: number; max: number | null } {
  const session = data.session;
  const pending = asRecord(session?.pending_task);
  const rounds = (session?.search_rounds || []) as SearchRound[];
  const completed = rounds.reduce((acc, r, idx) => {
    const n = Number(r.round);
    if (Number.isFinite(n) && n > 0) return Math.max(acc, n);
    return Math.max(acc, idx + 1);
  }, 0);

  const runningRounds = runs
    .filter((r) => r.status === "running" || r.status === "queued")
    .map((r) => Number(r.search_round || 0));
  const latestRunRound = runs.reduce((acc, r) => Math.max(acc, Number(r.search_round || 0)), 0);
  const activeRound = runningRounds.length ? Math.max(...runningRounds) : 0;
  const pendingRound = Number((pending.round as number) || 0);
  const current = Math.max(completed + (activeRound > completed ? 0 : 1), activeRound, latestRunRound, pendingRound, completed || 1);
  return { current: Math.max(1, current), max: null };
}

function buildAlert(data: ProjectSnapshot, jobStatus?: string): MissionAlert | undefined {
  const session = data.session;
  const pending = asRecord(session?.pending_task);
  const phase = String(pending.phase || "");
  const ptype = String(pending.type || "");
  const attention = data.attention_queue || [];
  const locked = Boolean(data.actions?.locked);

  const searchFailed = attention.find((a) => a.kind === "search_failed");
  if (searchFailed && !locked) {
    return {
      tone: "error",
      title: "上一轮搜索失败",
      detail: searchFailed.message || String(data.last_failed_job?.error || "请查看日志"),
      canStop: false,
    };
  }

  const workerLost = attention.find((a) => a.kind === "worker_lost");
  if (workerLost) {
    return {
      tone: "error",
      title: "后台 Worker 状态丢失",
      detail: workerLost.message || "可取消后重试",
      canStop: true,
    };
  }

  if (jobStatus === "failed") {
    const job = data.active_job || data.job;
    return {
      tone: "error",
      title: "搜索任务失败",
      detail: String((job as Record<string, unknown>)?.error || "请查看日志"),
      canStop: false,
    };
  }

  if (jobStatus === "cancelling") {
    return {
      tone: "warning",
      title: "正在取消",
      detail: "当前训练子进程结束后将停止后续轮次",
      canStop: false,
    };
  }

  if (jobStatus === "queued" && (ptype === "run_search" || ptype === "auto_search")) {
    const job = asRecord(data.active_job || data.job);
    const backend = String(job.backend || data.queue?.backend || "");
    const workerOnline = data.queue?.worker_online;
    const staleSec = data.queue?.stale_pending_sec ?? 90;
    if (backend === "inprocess") {
      return {
        tone: "warning",
        title: "进程内搜索启动中",
        detail: "任务在 Web 进程内执行，无需 Celery Worker",
        canStop: true,
      };
    }
    if (workerOnline === false) {
      return {
        tone: "warning",
        title: "Celery Worker 未运行",
        detail: `任务在 Redis 队列中等待；约 ${staleSec} 秒内无人领取将自动切换为进程内执行。可执行：celery -A xagent.worker.celery_app:celery_app worker --loglevel=info`,
        canStop: true,
      };
    }
    return {
      tone: "warning",
      title: "Celery 任务排队中",
      detail: `Worker 可能正在执行其他任务（默认单并发）；超过 ${staleSec} 秒仍为 PENDING 将自动切换为进程内执行`,
      canStop: true,
    };
  }

  if (phase === "round_review" || Boolean(session?.review?.round_review_waiting)) {
    return {
      tone: "review",
      title: "等待轮次审查",
      detail: "本轮搜索已完成，确认方向后可继续下一轮",
      canStop: true,
    };
  }

  if (locked) {
    return {
      tone: "running",
      title: "任务进行中",
      detail: "可随时点击「停止任务」终止后台搜索",
      canStop: true,
    };
  }

  return undefined;
}

export function parseMissionState(data?: ProjectSnapshot): MissionViewModel {
  const empty: MissionViewModel = {
    visible: false,
    missionKind: "search",
    taskLabel: "",
    currentRound: 1,
    maxRounds: null,
    currentPhase: "propose",
    phaseLabel: "",
    experimentsActive: 0,
    completedRounds: [],
    roundReviewWaiting: false,
    failedExperiments: 0,
  };
  if (!data || !shouldShowMissionTracker(data)) return empty;

  const session: SessionSummary | undefined = data.session;
  const progress = asRecord(session?.progress);
  const pending = asRecord(session?.pending_task);
  const currentTask = asRecord(progress.current_task) as CurrentTask;
  const activeRun = asRecord(progress.active_run) as ActiveRun;
  const experiments = asRecord(progress.experiments);
  const byStatus = experiments.by_status as Record<string, number> | undefined;
  const runs = (session?.training_runs || []) as TrainingRun[];
  const wf = String(data.mission?.workflow_state || "");
  const ptype = String(pending.type || "");
  const phaseRaw = String(pending.phase || currentTask.phase || "");
  const job = data.active_job || data.job;
  const jobStatus = job?.status;

  let missionKind: MissionViewModel["missionKind"] = "search";
  if (ptype === "baselining" || wf === "baselining") missionKind = "baseline";

  let currentPhase: SearchPhaseId = "propose";
  if (phaseRaw === "queued") currentPhase = "queued";
  else if (phaseRaw === "round_review") currentPhase = "round_review";
  else if (missionKind === "baseline") currentPhase = "baselining";
  else if (phaseRaw === "llm") currentPhase = "llm";
  else if (SEARCH_PHASES.some((p) => p.id === phaseRaw)) currentPhase = phaseRaw as SearchPhaseId;
  else if (activeRun.experiment_id || runs.some((r) => r.status === "running")) currentPhase = "training";
  else if (jobStatus === "queued" && (ptype === "run_search" || ptype === "auto_search")) currentPhase = "queued";
  else if (ptype === "run_search" || ptype === "auto_search") currentPhase = "propose";

  const { current, max } = resolveRoundNumbers(data, runs);
  const phaseMeta = SEARCH_PHASES.find((p) => p.id === currentPhase);
  const phaseLabel = String(pending.label || currentTask.label || phaseMeta?.hint || currentPhase);

  const failed = runs.filter((r) => String(r.status || "").startsWith("failed")).length;

  return {
    visible: true,
    missionKind,
    taskLabel: String(pending.label || job?.label || (ptype === "auto_search" ? "自动搜索" : ptype === "run_search" ? "单轮搜索" : "任务进行中")),
    taskType: ptype || undefined,
    jobStatus,
    currentRound: current,
    maxRounds: max,
    currentPhase,
    phaseLabel,
    startedAt: String(pending.started_at || ""),
    currentTask,
    activeRun,
    experimentsActive: Number(data.mission?.active_experiments ?? experiments.active ?? 0),
    byStatus,
    completedRounds: (session?.search_rounds || []) as SearchRound[],
    roundReviewWaiting: currentPhase === "round_review" || Boolean(session?.review?.round_review_waiting),
    alert: buildAlert(data, jobStatus),
    failedExperiments: failed,
  };
}

export function phaseStepState(current: SearchPhaseId, stepId: string): "done" | "current" | "pending" | "review" {
  if (current === "queued") return "pending";
  if (current === "round_review") {
    if (stepId === "reflect") return "review";
    const idx = phaseIndex(stepId);
    return idx >= 0 && idx < phaseIndex("reflect") ? "done" : "pending";
  }
  if (current === "baselining" || current === "llm") {
    return stepId === "training" ? "current" : "pending";
  }
  const curIdx = phaseIndex(current);
  const stepIdx = phaseIndex(stepId);
  if (curIdx < 0 || stepIdx < 0) return "pending";
  if (stepIdx < curIdx) return "done";
  if (stepIdx === curIdx) return "current";
  return "pending";
}

export function formatElapsed(startedAt?: string): string {
  if (!startedAt) return "—";
  const start = Date.parse(startedAt);
  if (!Number.isFinite(start)) return "—";
  const sec = Math.max(0, Math.floor((Date.now() - start) / 1000));
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

export function tailLogLines(text: string, lines = 3): string {
  return text.split("\n").filter(Boolean).slice(-lines).join("\n");
}
// AI Generated End
