// AI Generated Start
const Dashboard = {
  _last: null,

  init() {
    const btn = $("dash-new-run");
    if (btn) btn.addEventListener("click", () => Router.go("/projects/new"));
    const refresh = $("dash-refresh");
    if (refresh) refresh.addEventListener("click", () => this.load());
    $("launch-new-run")?.addEventListener("click", () => Router.go("/projects/new"));
    $("launch-primary")?.addEventListener("click", () => this.openPrimaryMission());
    $("launch-inspect")?.addEventListener("click", () => Router.go("/dashboard"));
  },

  async load() {
    // AI Generated Start
    const refresh = $("dash-refresh");
    if (refresh) refresh.disabled = true;
    document.body.classList.add("dashboard-loading");
    // AI Generated End
    try {
      const data = await api("/api/sessions");
      this._last = data;
      this.render(data);
    } catch (e) {
      Toast.error(e.message || String(e));
    } finally {
      // AI Generated Start
      if (refresh) refresh.disabled = false;
      document.body.classList.remove("dashboard-loading");
      // AI Generated End
    }
  },

  render(data) {
    const active = data?.active || [];
    const completed = data?.completed || [];
    const all = [...active, ...completed];
    const running = active.filter(
      (s) => (s.experiments_active || 0) > 0 || s.pending_task || s.baseline_running
    ).length;
    const review = all.filter((s) => s.workflow_state === "task_review").length;
    const failed = all.filter((s) => String(s.workflow_state || "").includes("fail")).length;
    let best = null;
    all.forEach((s) => {
      if (s.best_primary_score == null) return;
      const v = Number(s.best_primary_score);
      if (best == null || v > best) best = v;
    });

    $("dash-kpi-active").textContent = String(active.length);
    $("dash-kpi-running").textContent = String(running);
    $("dash-kpi-review").textContent = String(review);
    $("dash-kpi-best").textContent = best != null ? best.toFixed(4) : "—";
    if ($("dash-kpi-failed")) $("dash-kpi-failed").textContent = String(failed);
    if ($("dash-system-state")) {
      const state = failed ? "Failed" : review ? "Review Needed" : running ? "Running" : "Idle";
      $("dash-system-state").textContent = `${state} · ${all.length} missions · ${running} active trainings`;
    }

    const recent = [...all]
      .sort((a, b) => String(b.updated_at || b.session_id).localeCompare(String(a.updated_at || a.session_id)))
      .slice(0, 6);
    this.renderLaunch(data, { active, all, recent, running, review, failed });
    this.renderOrbit(recent);
    this.renderArtifacts(recent);
    const grid = $("dash-recent-grid");
    if (!grid) return;
    if (!recent.length) {
      grid.innerHTML = "";
      $("dash-empty")?.classList.remove("hidden");
      return;
    }
    $("dash-empty")?.classList.add("hidden");
    grid.innerHTML = recent
      .map((s) => this.runCardHtml(s, "mission"))
      .join("");
    grid.querySelectorAll(".run-card-v2").forEach((el) => {
      el.addEventListener("click", () => {
        Router.goSession(el.dataset.id, "overview");
      });
      el.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          Router.goSession(el.dataset.id, "overview");
        }
      });
    });

    const alerts = $("dash-alerts");
    if (!alerts) return;
    const need = all.filter(
      (s) => s.workflow_state === "task_review" || s.pending_task?.type === "round_review"
    );
    const failedItems = all.filter((s) => String(s.workflow_state || "").includes("fail"));
    const attention = [...need, ...failedItems.filter((f) => !need.includes(f))];
    if (!attention.length) {
      alerts.innerHTML = `<div class="attention-empty">No blocking issues. Agent loop is clear.</div>`;
      alerts.classList.remove("hidden");
      return;
    }
    alerts.classList.remove("hidden");
    alerts.innerHTML = attention
      .slice(0, 8)
      .map((s) => this.attentionHtml(s))
      .join("");
    alerts.querySelectorAll(".dash-open-review").forEach((btn) => {
      btn.addEventListener("click", () => Router.goSession(btn.dataset.id, btn.dataset.target || "review"));
    });
  },

  renderLaunch(data, stats) {
    const { active, all, recent, running, review, failed } = stats;
    $("launch-active-count") && ($("launch-active-count").textContent = String(active.length));
    $("launch-review-count") && ($("launch-review-count").textContent = String(review));
    $("launch-failed-count") && ($("launch-failed-count").textContent = String(failed));
    const state = failed ? "Needs attention" : review ? "Review queue open" : running ? "Mission running" : "System idle";
    if ($("launch-system-state")) $("launch-system-state").textContent = `${state} · ${all.length} total missions`;
    const primary = $("launch-primary");
    if (primary) {
      const last = recent[0];
      primary.textContent = last ? "Resume Last Mission" : "Create First Mission";
      primary.dataset.id = last?.session_id || "";
    }
    const host = $("launch-recent-runs");
    if (!host) return;
    if (!recent.length) {
      host.innerHTML = `<div class="launch-empty">No missions yet. Start with a dataset and business goal.</div>`;
      return;
    }
    host.innerHTML = recent.slice(0, 3).map((s) => this.runCardHtml(s, "launch")).join("");
    host.querySelectorAll(".run-card-v2").forEach((el) => {
      el.addEventListener("click", () => Router.goSession(el.dataset.id, "overview"));
    });
  },

  openPrimaryMission() {
    const id = $("launch-primary")?.dataset.id;
    if (id) Router.goSession(id, "overview");
    else Router.go("/projects/new");
  },

  renderOrbit(recent) {
    const host = $("dash-orbit");
    if (!host) return;
    if (!recent.length) {
      host.innerHTML = `<div class="attention-empty">Waiting for mission telemetry.</div>`;
      return;
    }
    host.innerHTML = recent
      .slice(0, 6)
      .map((s, idx) => {
        const used = Number(s.budget_used || 0);
        const total = Number(s.budget_total || 0) || 1;
        const pct = Math.max(6, Math.min(100, Math.round((used / total) * 100)));
        const score = s.best_primary_score != null ? Number(s.best_primary_score).toFixed(3) : "—";
        return `<button type="button" class="orbit-row" data-id="${escapeHtml(s.session_id)}">
          <span class="orbit-index">0${idx + 1}</span>
          <span class="orbit-name">${escapeHtml(s.display_name || s.session_id)}</span>
          <span class="orbit-track"><span style="width:${pct}%"></span></span>
          <span class="orbit-score">${score}</span>
        </button>`;
      })
      .join("");
    host.querySelectorAll(".orbit-row").forEach((el) => {
      el.addEventListener("click", () => Router.goSession(el.dataset.id, "experiments"));
    });
  },

  renderArtifacts(recent) {
    const host = $("dash-artifacts");
    if (!host) return;
    if (!recent.length) {
      host.innerHTML = "";
      return;
    }
    host.innerHTML = recent
      .slice(0, 4)
      .map((s) => {
        const id = escapeHtml(s.session_id);
        return `<button type="button" class="artifact-pill" data-id="${id}">
          <span>model.py</span>
          <strong>${escapeHtml(s.display_name || s.session_id)}</strong>
        </button>`;
      })
      .join("");
    host.querySelectorAll(".artifact-pill").forEach((el) => {
      el.addEventListener("click", () => Router.goSession(el.dataset.id, "artifacts", "training-code"));
    });
  },

  attentionHtml(s) {
    const failed = String(s.workflow_state || "").includes("fail");
    const label = failed ? "Failure" : "Review";
    const target = failed ? "logs" : "review";
    return `<div class="attention-item">
      <span class="status-dot ${failed ? "failed" : "review"}"></span>
      <div>
        <strong>${escapeHtml(s.display_name || s.session_id)}</strong>
        <p>${escapeHtml(label)} · ${escapeHtml(WF_LABELS?.[s.workflow_state] || s.workflow_state || "unknown")}</p>
      </div>
      <button type="button" class="btn btn-primary btn-sm dash-open-review" data-id="${escapeHtml(s.session_id)}" data-target="${target}">Open</button>
    </div>`;
  },

  runCardHtml(s, variant = "default") {
    const score = s.best_primary_score != null ? Number(s.best_primary_score).toFixed(4) : "—";
    const wf = WF_LABELS?.[s.workflow_state] || s.workflow_state || "—";
    return `<article class="run-card-v2 run-card-${variant}" data-id="${escapeHtml(s.session_id)}" tabindex="0" role="button">
      <div class="run-card-v2-head">
        <span class="run-card-v2-title">${escapeHtml(s.display_name || s.session_id)}</span>
        <span class="badge">${escapeHtml(wf)}</span>
      </div>
      <div class="run-card-v2-meta">
        <span>预算 ${s.budget_used}/${s.budget_total}</span>
        <span>最优 ${score}</span>
        <span>训练 ${s.experiments_total}</span>
      </div>
    </article>`;
  },
};
// AI Generated End
