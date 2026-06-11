// AI Generated Start
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, BrainCircuit, ChevronDown, Code2, FileText, ScrollText, TerminalSquare } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Button, StatusPill } from "../../components/ui";
import { useLlmActivity } from "../../hooks/useLlmActivity";
import { useRunLogsIncremental } from "../../hooks/useRunLogsIncremental";
import { api } from "../../lib/api";
import { cn } from "../../lib/cn";
import { goWorkbench } from "../../lib/router";
import {
  formatElapsed,
  isLlmPhase,
  parseMissionState,
  phaseStepState,
  SEARCH_PHASES,
  tailLogLines,
  type MissionViewModel,
  type SearchPhaseId,
} from "../../lib/searchMission";
import type { ProjectSnapshot } from "../../lib/types";
import { MissionDetailDrawer, type MissionDrawerKind } from "./MissionDetailDrawer";

function AlertBar({ model, onStop }: { model: MissionViewModel; onStop?: () => void }) {
  const alert = model.alert;
  if (!alert) return null;
  const tones = {
    info: "border-coffee-900/15 bg-white/55 text-coffee-800",
    running: "border-ginger-500/35 bg-ginger-100/50 text-coffee-900",
    warning: "border-amber-500/35 bg-amber-50 text-amber-900",
    error: "border-rust-500/35 bg-rust-500/10 text-rust-600",
    review: "border-rust-500/30 bg-rust-500/8 text-coffee-900",
  };
  return (
    <div className={cn("flex flex-wrap items-center justify-between gap-3 rounded-2xl border px-4 py-3 text-sm", tones[alert.tone])}>
      <div className="flex items-start gap-2">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
        <div>
          <p className="font-semibold">{alert.title}</p>
          {alert.detail && <p className="mt-0.5 text-xs opacity-80">{alert.detail}</p>}
        </div>
      </div>
      {alert.canStop && onStop && (
        <Button variant="ghost" className="!px-3 !py-1.5 text-xs" onClick={onStop}>
          停止任务
        </Button>
      )}
    </div>
  );
}

function PhaseStepper({ currentPhase }: { currentPhase: SearchPhaseId }) {
  if (currentPhase === "queued") {
    return (
      <div className="flex items-center gap-2">
        <span className="inline-flex items-center gap-2 rounded-full border border-amber-500/35 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-900">
          <span className="h-2 w-2 animate-pulse rounded-full bg-amber-500" />
          排队中 · 等待 Worker
        </span>
      </div>
    );
  }
  if (currentPhase === "baselining") {
    return (
      <div className="flex items-center gap-2">
        <span className="inline-flex items-center gap-2 rounded-full border border-ginger-500/40 bg-ginger-100 px-3 py-1.5 text-xs font-semibold text-coffee-900">
          <span className="h-2 w-2 animate-pulse rounded-full bg-ginger-500" />
          基线训练进行中
        </span>
      </div>
    );
  }

  return (
    <ol className="flex flex-wrap items-center gap-1.5">
      {SEARCH_PHASES.map((step, index) => {
        const state = phaseStepState(currentPhase, step.id);
        return (
          <li key={step.id} className="flex items-center gap-1.5">
            {index > 0 && <span className="text-coffee-700/35">→</span>}
            <span
              className={cn(
                "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-semibold",
                state === "done" && "border-emerald-700/25 bg-emerald-50 text-emerald-800",
                state === "current" && "border-ginger-500/40 bg-ginger-100 text-coffee-900",
                state === "pending" && "border-coffee-900/10 bg-white/50 text-coffee-700/55",
                state === "review" && "border-rust-500/35 bg-rust-500/10 text-rust-600",
              )}
            >
              {state === "current" && <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-ginger-500" />}
              {state === "done" && "✓"}
              {step.label}
            </span>
          </li>
        );
      })}
      {currentPhase === "round_review" && (
        <>
          <span className="text-coffee-700/35">→</span>
          <span className="rounded-full border border-rust-500/35 bg-rust-500/10 px-2.5 py-1 text-xs font-semibold text-rust-600">
            Review
          </span>
        </>
      )}
    </ol>
  );
}

function PhaseLivePanel({
  model,
  logTail,
  llmTokens,
  llmPreview,
  onOpen,
  onGoReview,
  onGoExperiments,
}: {
  model: MissionViewModel;
  logTail: string;
  llmTokens?: number;
  llmPreview?: string;
  onOpen: (kind: MissionDrawerKind) => void;
  onGoReview: () => void;
  onGoExperiments: () => void;
}) {
  const phase = model.currentPhase;
  const pct = model.activeRun?.pct ?? model.currentTask?.progress_pct;
  const runId = model.activeRun?.experiment_id || model.currentTask?.experiment_id;

  if (phase === "round_review" || model.roundReviewWaiting) {
    return (
      <div className="rounded-2xl border border-rust-500/20 bg-rust-500/5 p-4">
        <p className="font-semibold text-coffee-900">第 {model.currentRound} 轮已完成，等待审查</p>
        <p className="mt-1 text-sm text-coffee-700/70">确认或调整搜索方向后，可继续下一轮自动搜索。</p>
        <div className="mt-3 flex flex-wrap gap-2">
          <Button onClick={onGoReview}>去 Review</Button>
          <Button variant="ghost" onClick={onGoExperiments}>
            查看本轮实验
          </Button>
        </div>
      </div>
    );
  }

  if (phase === "queued") {
    const alert = model.alert;
    return (
      <div className="rounded-2xl border border-amber-500/25 bg-amber-50/60 p-4">
        <p className="font-semibold text-coffee-900">{alert?.title || model.phaseLabel || "搜索任务排队中"}</p>
        <p className="mt-1 text-sm text-coffee-700/70">
          {alert?.detail ||
            "任务已提交到 Celery 队列。若无 Worker 领取，约 90 秒后将自动切换为进程内执行。"}
        </p>
      </div>
    );
  }

  if (phase === "baselining") {
    return (
      <div className="rounded-2xl border border-coffee-900/10 bg-white/50 p-4">
        <p className="font-semibold">{model.phaseLabel}</p>
        {pct != null && (
          <div className="mt-3">
            <div className="h-2 overflow-hidden rounded-full bg-coffee-900/10">
              <div className="h-full rounded-full bg-ginger-500 transition-all" style={{ width: `${Math.min(100, Number(pct))}%` }} />
            </div>
            <p className="mt-1 text-xs text-coffee-700/65">{pct}% · 活跃训练 {model.experimentsActive}</p>
          </div>
        )}
        <div className="mt-3 flex flex-wrap gap-2">
          {runId && (
            <>
              <Button variant="secondary" className="!px-3 !py-1.5 text-xs" onClick={() => onOpen("logs")}>
                <TerminalSquare className="mr-1.5 inline h-3.5 w-3.5" />
                实时日志
              </Button>
              <Button variant="ghost" className="!px-3 !py-1.5 text-xs" onClick={() => onOpen("code")}>
                <Code2 className="mr-1.5 inline h-3.5 w-3.5" />
                训练代码
              </Button>
            </>
          )}
        </div>
        {logTail && (
          <pre className="mt-3 max-h-20 overflow-hidden rounded-xl bg-coffee-900/90 p-3 font-mono text-[11px] leading-5 text-ginger-100">{logTail}</pre>
        )}
      </div>
    );
  }

  if (isLlmPhase(phase)) {
    return (
      <div className="rounded-2xl border border-ginger-400/30 bg-ginger-100/35 p-4">
        <div className="flex items-center gap-2">
          <BrainCircuit className="h-5 w-5 text-coffee-800" />
          <p className="font-semibold text-coffee-900">{model.phaseLabel}</p>
          <span className="ml-auto text-xs text-coffee-700/60">{llmTokens ? `~${llmTokens} tokens` : "思考中…"}</span>
        </div>
        {llmPreview && (
          <p className="mt-2 line-clamp-2 text-sm text-coffee-800/80">{llmPreview}</p>
        )}
        <div className="mt-3 flex flex-wrap gap-2">
          <Button variant="secondary" className="!px-3 !py-1.5 text-xs" onClick={() => onOpen("llm")}>
            查看 LLM
          </Button>
          <Button variant="ghost" className="!px-3 !py-1.5 text-xs" onClick={() => onOpen("traces")}>
            <ScrollText className="mr-1.5 inline h-3.5 w-3.5" />
            Traces
          </Button>
        </div>
      </div>
    );
  }

  if (phase === "execute") {
    const queued = model.byStatus?.queued || 0;
    const running = model.byStatus?.running || 0;
    return (
      <div className="rounded-2xl border border-coffee-900/10 bg-white/50 p-4">
        <p className="font-semibold">{model.phaseLabel}</p>
        <p className="mt-1 text-sm text-coffee-700/70">
          排队 {queued} · 训练中 {running} · 活跃合计 {model.experimentsActive}
        </p>
        <div className="mt-3">
          <Button variant="secondary" className="!px-3 !py-1.5 text-xs" onClick={onGoExperiments}>
            实验列表
          </Button>
        </div>
      </div>
    );
  }

  if (phase === "training") {
    const msg = model.activeRun?.message || model.currentTask?.label || "训练子进程运行中";
    return (
      <div className="rounded-2xl border border-coffee-900/10 bg-white/50 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <p className="font-semibold text-coffee-900">{msg}</p>
          {runId && (
            <code className="rounded-lg bg-coffee-900/5 px-2 py-0.5 font-mono text-xs">{runId.slice(0, 10)}…</code>
          )}
          <StatusPill tone="running">{model.activeRun?.status || "running"}</StatusPill>
        </div>
        {pct != null && (
          <div className="mt-3">
            <div className="h-2.5 overflow-hidden rounded-full bg-coffee-900/10">
              <div className="h-full rounded-full bg-ginger-500 transition-all duration-500" style={{ width: `${Math.min(100, Number(pct))}%` }} />
            </div>
            <p className="mt-1 text-xs font-medium text-coffee-700/70">{pct}%</p>
          </div>
        )}
        {logTail && (
          <pre className="mt-3 max-h-20 overflow-hidden rounded-xl bg-coffee-900/90 p-3 font-mono text-[11px] leading-5 text-ginger-100">{logTail}</pre>
        )}
        <div className="mt-3 flex flex-wrap gap-2">
          <Button variant="secondary" className="!px-3 !py-1.5 text-xs" onClick={() => onOpen("logs")}>
            <TerminalSquare className="mr-1.5 inline h-3.5 w-3.5" />
            实时日志
          </Button>
          <Button variant="ghost" className="!px-3 !py-1.5 text-xs" onClick={() => onOpen("code")}>
            <Code2 className="mr-1.5 inline h-3.5 w-3.5" />
            训练代码
          </Button>
          <Button variant="ghost" className="!px-3 !py-1.5 text-xs" onClick={() => onOpen("manifest")}>
            <FileText className="mr-1.5 inline h-3.5 w-3.5" />
            模型结构
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-2xl border border-coffee-900/10 bg-white/50 p-4">
      <p className="font-semibold">{model.phaseLabel}</p>
      <div className="mt-3 flex flex-wrap gap-2">
        <Button variant="ghost" className="!px-3 !py-1.5 text-xs" onClick={onGoExperiments}>
          实验列表
        </Button>
        <Button variant="ghost" className="!px-3 !py-1.5 text-xs" onClick={() => onOpen("traces")}>
          Traces
        </Button>
      </div>
    </div>
  );
}

function RoundTimeline({
  rounds,
  sessionId,
  onOpenTraces,
}: {
  rounds: MissionViewModel["completedRounds"];
  sessionId: string;
  onOpenTraces: () => void;
}) {
  const [open, setOpen] = useState(false);
  if (!rounds.length) return null;
  return (
    <div className="rounded-2xl border border-coffee-900/10 bg-white/40">
      <button
        type="button"
        className="flex w-full items-center justify-between px-4 py-3 text-left text-sm font-semibold text-coffee-900"
        onClick={() => setOpen((v) => !v)}
      >
        <span>已完成轮次 ({rounds.length})</span>
        <ChevronDown className={cn("h-4 w-4 transition", open && "rotate-180")} />
      </button>
      {open && (
        <ul className="grid gap-2 border-t border-coffee-900/8 px-4 py-3">
          {rounds.map((r) => (
            <li key={r.round} className="rounded-xl border border-coffee-900/8 bg-cream-50/80 px-3 py-2 text-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <strong>第 {r.round} 轮</strong>
                <span className="text-xs text-coffee-700/60">{(r.experiment_ids || []).length} 条实验</span>
              </div>
              <p className="mt-1 text-xs text-coffee-700/70 line-clamp-2">{r.proposal_brief || r.round_summary || r.action || "—"}</p>
              <div className="mt-2 flex flex-wrap gap-2">
                <button type="button" className="text-xs font-semibold underline" onClick={() => goWorkbench(sessionId, "experiments")}>
                  实验
                </button>
                <button type="button" className="text-xs font-semibold underline" onClick={onOpenTraces}>
                  Trace
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function SearchMissionTracker({
  sessionId,
  data,
  onStop,
  onActiveRunChange,
}: {
  sessionId: string;
  data?: ProjectSnapshot;
  onStop?: () => void;
  onActiveRunChange?: (runId: string | null) => void;
}) {
  const model = useMemo(() => parseMissionState(data), [data]);
  const rootRef = useRef<HTMLElement>(null);
  const prevVisible = useRef(false);
  const [drawer, setDrawer] = useState<MissionDrawerKind>(null);
  const [elapsed, setElapsed] = useState("—");

  const llmEnabled = model.visible && isLlmPhase(model.currentPhase);
  const llmPoll = useLlmActivity(sessionId, llmEnabled);

  const activeRunId = model.activeRun?.experiment_id || model.currentTask?.experiment_id || null;
  const trainingActive = model.visible && (model.currentPhase === "training" || model.currentPhase === "baselining");

  const runLog = useRunLogsIncremental(
    sessionId,
    activeRunId,
    trainingActive && !!activeRunId,
    trainingActive ? 2000 : false,
  );

  useEffect(() => {
    onActiveRunChange?.(activeRunId);
  }, [activeRunId, onActiveRunChange]);

  useEffect(() => {
    if (model.visible && !prevVisible.current && rootRef.current) {
      rootRef.current.scrollIntoView({ behavior: "smooth", block: "start" });
    }
    prevVisible.current = model.visible;
  }, [model.visible]);

  useEffect(() => {
    if (!model.visible) return;
    const tick = () => setElapsed(formatElapsed(model.startedAt));
    tick();
    const id = window.setInterval(tick, 1000);
    return () => window.clearInterval(id);
  }, [model.visible, model.startedAt]);

  if (!model.visible) return null;

  const logTail = tailLogLines(runLog.data?.log || "", 3);
  const llmActivity = llmPoll.data?.activity;
  const roundLabel = `第 ${model.currentRound} 轮`;

  return (
    <>
      <section
        ref={rootRef}
        className="sticky top-0 z-10 -mx-1 space-y-4 rounded-[1.5rem] border border-ginger-400/35 bg-ginger-50/80 p-5 shadow-card backdrop-blur-md"
      >
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-coffee-700/55">Search Mission</p>
            <h3 className="font-display text-xl font-bold text-coffee-900">{model.taskLabel}</h3>
            <p className="mt-1 text-sm text-coffee-700/70">
              {roundLabel}
              {model.jobStatus && ` · ${model.jobStatus}`}
              {model.failedExperiments > 0 && ` · ${model.failedExperiments} 失败`}
            </p>
          </div>
          <div className="text-right text-sm">
            <p className="text-coffee-700/60">已运行</p>
            <p className="font-mono text-lg font-semibold text-coffee-900">{elapsed}</p>
          </div>
        </div>

        <AlertBar model={model} onStop={onStop} />
        <PhaseStepper currentPhase={model.currentPhase} />
        <PhaseLivePanel
          model={model}
          logTail={logTail}
          llmTokens={llmActivity?.token_count}
          llmPreview={llmActivity?.preview}
          onOpen={setDrawer}
          onGoReview={() => goWorkbench(sessionId, "review")}
          onGoExperiments={() => goWorkbench(sessionId, "experiments")}
        />
        <RoundTimeline rounds={model.completedRounds} sessionId={sessionId} onOpenTraces={() => setDrawer("traces")} />
      </section>

      <MissionDetailDrawer
        open={drawer != null}
        kind={drawer}
        sessionId={sessionId}
        runId={activeRunId}
        llmPreview={llmActivity?.preview}
        onClose={() => setDrawer(null)}
      />
    </>
  );
}
// AI Generated End
