// AI Generated Start
import { motion } from "framer-motion";
import { ArrowRight, BrainCircuit, Flame, Play, Sparkles } from "lucide-react";
import type { CSSProperties } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { SessionSummary, SessionsResponse } from "../lib/types";
import { go, goWorkbench } from "../lib/router";
import { Button, ShellCard, StatusPill } from "./ui";

function scoreLabel(run: SessionSummary) {
  if (run.best_primary_score === null || run.best_primary_score === undefined) return "暂无";
  const value = Number(run.best_primary_score);
  return Number.isFinite(value) ? value.toFixed(4) : String(run.best_primary_score);
}

export function MissionControl({ data }: { data?: SessionsResponse }) {
  const active = data?.active || [];
  const completed = data?.completed || [];
  const all = [...active, ...completed].sort((a, b) => String(b.updated_at || "").localeCompare(String(a.updated_at || "")));
  const review = all.filter((run: SessionSummary) => run.workflow_state === "task_review" || run.pending_task?.type === "round_review");
  const running = active.filter((run: SessionSummary) => run.pending_task || run.baseline_running || (run.experiments_active || 0) > 0);
  const heroRun = running[0] || review[0] || all[0];

  return (
    <main className="grid h-full min-h-0 grid-cols-1 gap-4 px-4 py-4 lg:grid-cols-[minmax(0,17.5rem)_minmax(0,1fr)] lg:gap-5 lg:px-5 lg:py-5">
      <section className="scrollbar-soft relative flex min-h-0 flex-col justify-between overflow-y-auto rounded-[2rem] bg-coffee-900 p-6 text-cream-50 shadow-ginger lg:max-h-full">
        <div className="absolute -right-24 -top-24 h-80 w-80 rounded-full bg-ginger-400/35 blur-3xl animate-drift" />
        <div className="absolute bottom-12 left-1/2 h-44 w-44 rounded-full border border-ginger-300/20" />
        <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.65 }}>
          <div className="inline-flex items-center gap-2 rounded-full border border-ginger-300/30 bg-cream-50/8 px-4 py-2 text-sm text-ginger-100">
            <Sparkles className="h-4 w-4" />
            Ginger Lab Command Desk
          </div>
          <h1 className="mt-8 font-display text-3xl font-bold leading-[1.05] tracking-tight lg:text-4xl">
            Warm, precise, stateful AutoML command.
          </h1>
          <p className="mt-4 text-sm leading-7 text-cream-100/78 lg:text-base">
            用统一的任务驾驶舱串联数据、意图、搜索、Review 与终评。每一步只展示下一件真正可做的事。
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Button variant="secondary" onClick={() => go("/projects/new")}>
              Start New Mission
            </Button>
            <Button variant="ghost" className="border border-cream-50/15 text-cream-50 hover:bg-cream-50/10" onClick={() => (heroRun ? goWorkbench(heroRun.session_id) : go("/dashboard"))}>
              {heroRun ? "Resume Workbench" : "Command Center"}
            </Button>
          </div>
        </motion.div>

        <div className="grid gap-3 pt-10 md:grid-cols-3">
          {[
            ["Active", active.length, <Play className="h-4 w-4" key="play" />],
            ["Review", review.length, <BrainCircuit className="h-4 w-4" key="brain" />],
            ["Running", running.length, <Flame className="h-4 w-4" key="flame" />],
          ].map(([label, value, icon]) => (
            <div key={String(label)} className="rounded-3xl border border-cream-50/10 bg-cream-50/8 p-4 backdrop-blur">
              <div className="flex items-center justify-between text-ginger-100">
                <span>{label}</span>
                {icon}
              </div>
              <strong className="mt-2 block font-display text-2xl">{value}</strong>
            </div>
          ))}
        </div>
      </section>

      <section className="scrollbar-soft grid min-h-0 content-start gap-4 overflow-y-auto pr-1">
        <div className="flex items-center justify-between px-2">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.28em] text-coffee-700/70">Mission Queue</p>
            <h2 className="font-display text-3xl font-bold text-coffee-900">统一任务队列</h2>
          </div>
          <Button variant="primary" onClick={() => go("/projects/new")}>
            新建 Run
          </Button>
        </div>
        <div className="grid gap-4">
          {all.slice(0, 7).map((run, index) => (
            <ShellCard key={run.session_id} className="animate-rise-in" style={{ animationDelay: `${index * 55}ms` } as CSSProperties}>
              <button className="grid w-full gap-4 text-left md:grid-cols-[1fr_auto]" onClick={() => goWorkbench(run.session_id)}>
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="font-display text-xl font-bold text-coffee-900">{run.display_name || run.session_id}</h3>
                    <StatusPill tone={run.workflow_state === "task_review" ? "review" : run.pending_task ? "running" : "idle"}>
                      {run.pending_task?.label || run.workflow_state || "idle"}
                    </StatusPill>
                  </div>
                  <p className="mt-2 text-sm text-coffee-700/70">
                    budget {run.budget_used || 0}/{run.budget_total || 0} · best {scoreLabel(run)}
                  </p>
                </div>
                <span className="inline-flex items-center gap-2 self-center rounded-full bg-coffee-900 px-4 py-2 text-sm font-semibold text-ginger-100">
                  Open <ArrowRight className="h-4 w-4" />
                </span>
              </button>
            </ShellCard>
          ))}
          {!all.length && (
            <ShellCard className="p-8 text-center">
              <p className="font-display text-2xl font-bold">还没有 Run</p>
              <p className="mt-2 text-coffee-700/70">从一个数据集和业务目标开始，系统会引导你完成全链路。</p>
            </ShellCard>
          )}
        </div>
      </section>
    </main>
  );
}
// AI Generated End
