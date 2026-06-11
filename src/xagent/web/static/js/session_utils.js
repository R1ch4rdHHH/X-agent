// AI Generated Start
/** Session-scoped helpers: search rounds, workflow actions, export. */
const SearchRounds = {
  key(sessionId) {
    return `xagent:rounds:${sessionId}`;
  },

  load(sessionId) {
    try {
      return JSON.parse(localStorage.getItem(this.key(sessionId)) || "[]");
    } catch {
      return [];
    }
  },

  save(sessionId, rounds) {
    localStorage.setItem(this.key(sessionId), JSON.stringify(rounds.slice(-50)));
  },

  add(sessionId, loopResult) {
    const rounds = this.load(sessionId);
    const ids = loopResult?.experiment_ids || [];
    rounds.push({
      round: rounds.length + 1,
      at: new Date().toISOString(),
      directive_id: loopResult?.directive_id ?? null,
      action: loopResult?.action ?? "",
      experiment_ids: ids,
    });
    this.save(sessionId, rounds);
    return rounds;
  },

  /** Assign each run to a round number (baseline = 0). */
  assignRuns(runs, sessionId, activityLog) {
    const rounds = this.load(sessionId);
    const idToRound = {};
    rounds.forEach((r) => {
      (r.experiment_ids || []).forEach((id) => {
        idToRound[id] = r.round;
      });
    });
    const sorted = [...(runs || [])].sort((a, b) =>
      String(a.created_at || "").localeCompare(String(b.created_at || ""))
    );
    let roundByDirective = {};
    rounds.forEach((r) => {
      if (r.directive_id != null) roundByDirective[r.directive_id] = r.round;
    });
    return sorted.map((run) => {
      const eid = run.experiment_id;
      let round = idToRound[eid];
      if (round == null && run.directive_id != null && roundByDirective[run.directive_id] != null) {
        round = roundByDirective[run.directive_id];
      }
      if (round == null && (run.runner_type === "ml" || !run.directive_id)) {
        round = 0;
      }
      if (round == null) {
        round = 1;
      }
      return { ...run, search_round: round };
    });
  },

  mergeFromServer(sessionId, serverRounds) {
    if (!serverRounds?.length) return this.load(sessionId);
    const local = this.load(sessionId);
    const byId = new Map(local.map((r) => [r.round, r]));
    serverRounds.forEach((sr) => {
      const round = sr.round_id ?? sr.round;
      byId.set(round, {
        round,
        at: sr.finished_at || sr.started_at || "",
        directive_id: sr.directive_id ?? null,
        action: sr.action || "",
        experiment_ids: sr.experiment_ids || [],
        proposal_brief: sr.proposal_brief || "",
        round_summary: sr.round_summary || "",
      });
    });
    const merged = [...byId.values()].sort((a, b) => a.round - b.round);
    this.save(sessionId, merged);
    return merged;
  },

  timeline(sessionId, runs, serverRounds) {
    const rounds = serverRounds?.length
      ? this.mergeFromServer(sessionId, serverRounds)
      : this.load(sessionId);
    if (rounds.length) return rounds;
    const withDir = (runs || []).filter((r) => r.directive_id != null);
    const groups = {};
    withDir.forEach((r) => {
      const k = String(r.directive_id);
      if (!groups[k]) groups[k] = { round: Object.keys(groups).length + 1, experiment_ids: [], at: r.created_at };
      groups[k].experiment_ids.push(r.experiment_id);
    });
    return Object.values(groups);
  },
};

const WorkflowUI = {
  isTerminal(d) {
    return d?.category === "completed" || d?.workflow_state === "completed" || d?.workflow_state === "paused";
  },

  canAdvance(d, locked) {
    if (locked || this.isTerminal(d)) return false;
    if (d?.intent_required) return false;
    const wf = d?.workflow_state;
    if (wf === "task_define" && !d?.has_task_spec) return false;
    return ["task_define", "task_revise", "baselining", "final_eval"].includes(wf);
  },

  canRunSearch(d, locked) {
    if (locked || this.isTerminal(d)) return false;
    return ["searching", "optimizing"].includes(d?.workflow_state);
  },

  canFinishSearch(d, locked) {
    if (locked || this.isTerminal(d)) return false;
    return ["searching", "optimizing"].includes(d?.workflow_state);
  },

  canReview(d, locked) {
    return this.canReviewChat(d);
  },

  canReviewChat(d) {
    if (this.isTerminal(d)) return false;
    const wf = d?.workflow_state;
    if (!["searching", "optimizing", "task_review"].includes(wf)) return false;
    const active = d?.progress?.experiments?.active ?? d?.experiments_active ?? 0;
    return active === 0;
  },

  roundReviewWaiting(d) {
    return Boolean(
      d?.review?.round_review_waiting ||
        d?.ui_state?.round_review?.waiting ||
        d?.pending_task?.phase === "round_review" ||
        d?.pending_task?.type === "round_review"
    );
  },

  hint(d) {
    const wf = d?.workflow_state;
    const rr = this.roundReviewWaiting(d);
    const map = {
      init: "请先完成业务意图向导",
      awaiting_intent: "请在工作区或下方完成业务意图并生成 Task Spec",
      task_define: d?.has_task_spec ? "可推进一步进入基线" : "请先生成 Task Spec",
      baselining: "基线训练进行中，完成后可自动进入审查或搜索",
      task_review: "Review 页可与助手对话修改方案，应用草案后确认继续搜索",
      task_revise: "Spec 已修订，可推进一步",
      searching: rr
        ? "本轮已完成：请在 Review 页对话调整方案，确认后继续搜索"
        : "可运行内层搜索（每轮一次），训练结束后可在 Review 页调整方向",
      optimizing: rr
        ? "本轮已完成：请在 Review 页审查并继续"
        : "可继续内层搜索，或结束搜索进入终评",
      completed: "实验已结束，见「总结」",
    };
    return map[wf] || "";
  },
};

function downloadText(filename, text) {
  const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  URL.revokeObjectURL(a.href);
}

function copyToClipboard(text) {
  if (navigator.clipboard?.writeText) {
    return navigator.clipboard.writeText(text);
  }
  return Promise.reject(new Error("clipboard unavailable"));
}
// AI Generated End
