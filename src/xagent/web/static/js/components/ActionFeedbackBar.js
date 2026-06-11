// AI Generated Start
const ActionFeedbackBar = {
  render(host, detail) {
    if (!host) return;
    const actions = detail?.actions || detail?.snapshot?.actions || {};
    const primary = actions.primary || {};
    const pending = detail?.pending_task || detail?.progress?.pending_task;
    const mission = detail?.snapshot?.mission || {};
    const activeJob = detail?.snapshot?.active_job;
    const jobStatus = activeJob?.status ? `Worker ${activeJob.status}` : "";
    const message = jobStatus || pending?.label || primary.label || WorkflowUI?.hint?.(detail) || "等待下一步操作";
    const locked = actions.locked || Boolean(pending);
    host.innerHTML = `
      <div class="action-feedback ${locked ? "is-running" : ""}">
        <span class="status-dot ${locked ? "running" : mission.state === "review_needed" ? "review" : "running"}"></span>
        <div>
          <strong>${escapeHtml(message)}</strong>
          <p>${escapeHtml(mission.state || detail?.workflow_state || "idle")} · ${escapeHtml(detail?.workflow_state || "")}${activeJob?.job_id ? ` · job ${escapeHtml(String(activeJob.job_id).slice(0, 8))}` : ""}</p>
        </div>
        <button type="button" class="btn btn-primary btn-sm" ${primary.enabled ? "" : "disabled"} data-target="${escapeHtml(primary.target_tab || "overview")}">
          ${escapeHtml(primary.label || "等待操作")}
        </button>
      </div>`;
    host.querySelector("button")?.addEventListener("click", () => {
      const target = primary.target_tab || "overview";
      // AI Generated Start
      const command = primary.command || primary.id;
      if (command === "run_search") History.runSearch?.();
      else if (command === "advance") History.advance?.();
      else if (command === "ack_review") Router.goSession(History.detailId, "review");
      else if (command === "continue_search") Router.goSession(History.detailId, "review");
      // AI Generated End
      else if (target === "artifacts") Router.goSession(History.detailId, "artifacts", "summary");
      else Router.goSession(History.detailId, target);
    });
  },
};
// AI Generated End
