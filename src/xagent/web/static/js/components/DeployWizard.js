// AI Generated Start
const DeployWizard = {
  render(container, d) {
    if (!container) return;
    const p = d?.progress || {};
    const search = p?.search || {};
    const bestId = search.best_experiment_id || d?.best_experiment_id || "—";
    const wf = d?.workflow_state || "";
    const canDeploy = ["final_eval", "completed"].includes(wf);
    container.innerHTML = `
      <section class="deploy-wizard card-nested">
        <h3 class="section-title">部署导出</h3>
        <p class="hint">最优实验 <code>${escapeHtml(String(bestId))}</code> · 工作流 <strong>${escapeHtml(WF_LABELS[wf] || wf)}</strong></p>
        <ol class="deploy-steps">
          <li class="${canDeploy ? "done" : ""}">完成终评 / 搜索</li>
          <li class="${bestId && bestId !== "—" ? "done" : ""}">确认最优实验</li>
          <li>下载 <code>model_bundle/</code> 与 requirements</li>
        </ol>
        <div class="btn-row">
          <button type="button" id="deploy-open-artifacts" class="btn btn-secondary btn-sm" ${canDeploy ? "" : "disabled"}>打开 Artifacts</button>
          <button type="button" id="deploy-export-log" class="btn btn-ghost btn-sm">导出 activity.log</button>
        </div>
        <pre id="deploy-bundle-hint" class="log-panel log-panel-compact text-muted">bundle 路径：data_lake/projects/${escapeHtml(d?.session_id || History.detailId || "")}/experiments/${escapeHtml(String(bestId))}/model_bundle/</pre>
      </section>`;
    $("deploy-open-artifacts")?.addEventListener("click", () => {
      if (History.detailId) Router.goSession(History.detailId, "artifacts", "summary");
    });
    $("deploy-export-log")?.addEventListener("click", () => History.exportActivityLog());
  },
};
// AI Generated End
