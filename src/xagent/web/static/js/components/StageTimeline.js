// AI Generated Start
const StageTimeline = {
  WF_STEPS: [
    { id: "init", label: "初始化" },
    { id: "awaiting_intent", label: "业务意图" },
    { id: "task_define", label: "任务定义" },
    { id: "baselining", label: "基线" },
    { id: "searching", label: "搜索" },
    { id: "optimizing", label: "优化" },
    { id: "task_review", label: "审查" },
    { id: "task_revise", label: "修订" },
    { id: "final_eval", label: "终评" },
    { id: "completed", label: "完成" },
  ],

  render(host, d) {
    if (!host) return;
    const wf = d?.workflow_state || d?.progress?.workflow?.state || "init";
    const pipe = d?.progress?.workflow?.pipeline || [];
    const idx = pipe.length
      ? (d?.progress?.workflow?.current_index ?? 0)
      : this.WF_STEPS.findIndex((s) => s.id === wf);
    const reviewBadge =
      wf === "task_review" || d?.review?.round_review_waiting
        ? '<span class="stage-badge">!</span>'
        : "";
    const rounds = d?.search_rounds || [];
    const lastRound = rounds.length ? rounds[rounds.length - 1] : null;
    const phase = d?.pending_task?.phase || d?.progress?.pending_task?.phase;

    let html = '<div class="stage-timeline" role="list">';
    this.WF_STEPS.forEach((step, i) => {
      let cls = "stage-step";
      if (i < idx) cls += " done";
      if (i === idx || step.id === wf) cls += " current";
      const extra = step.id === "task_review" ? reviewBadge : "";
      html += `<div class="${cls}" role="listitem" title="${step.label}"><span class="stage-dot"></span><span class="stage-label">${step.label}</span>${extra}</div>`;
      if (i < this.WF_STEPS.length - 1) html += '<span class="stage-connector" aria-hidden="true"></span>';
    });
    html += "</div>";
    if (lastRound || phase) {
      html += `<p class="stage-sub text-muted">${
        lastRound ? `最近轮次 ${lastRound.round_id ?? lastRound.round ?? "—"}` : ""
      }${phase ? ` · Loop: ${LOOP_PHASE_LABELS?.[phase] || phase}` : ""}</p>`;
    }
    host.innerHTML = html;
  },
};
// AI Generated End
