// AI Generated Start
const ProjectsList = {
  init() {
    $("projects-new")?.addEventListener("click", () => Router.go("/projects/new"));
    $("projects-refresh")?.addEventListener("click", () => this.load());
  },

  async load() {
    const ul = $("projects-session-list");
    if (!ul) return;
    try {
      const data = await api("/api/sessions");
      const all = [...(data.active || []), ...(data.completed || [])];
      ul.innerHTML = "";
      if (!all.length) {
        ul.innerHTML = '<li class="empty-state"><p>暂无项目</p></li>';
        return;
      }
      all.forEach((s) => {
        const li = document.createElement("li");
        li.className = "run-card-v2";
        li.style.listStyle = "none";
        const score = s.best_primary_score != null ? Number(s.best_primary_score).toFixed(4) : "—";
        const wf = WF_LABELS?.[s.workflow_state] || s.workflow_state || "—";
        li.innerHTML = `<div class="run-card-v2-head"><span class="run-card-v2-title">${escapeHtml(s.display_name || s.session_id)}</span><span class="badge">${escapeHtml(wf)}</span></div>
          <div class="run-card-v2-meta"><span>预算 ${s.budget_used}/${s.budget_total}</span><span>最优 ${score}</span></div>`;
        li.addEventListener("click", () => Router.goSession(s.session_id, "overview"));
        ul.appendChild(li);
      });
    } catch (e) {
      Toast.error(e.message || String(e));
    }
  },
};
// AI Generated End
