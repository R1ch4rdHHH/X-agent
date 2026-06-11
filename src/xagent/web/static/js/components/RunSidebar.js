// AI Generated Start
const RunSidebar = {
  init() {
    const nav = document.querySelector(".side-nav");
    if (!nav || $("pinned-runs-block")) return;
    const block = document.createElement("div");
    block.id = "pinned-runs-block";
    block.className = "pinned-runs-block";
    block.innerHTML = '<div class="pinned-label">固定 Run</div><ul id="pinned-runs-list" class="pinned-runs-list"></ul>';
    nav.appendChild(block);
    this.render();
  },

  async render() {
    const ul = $("pinned-runs-list");
    if (!ul) return;
    const pins = UiStore.getPinnedRuns();
    if (!pins.length) {
      ul.innerHTML = '<li class="text-muted text-xs">在 Run 详情点击「固定」</li>';
      return;
    }
    let sessions = [];
    try {
      const data = await api("/api/sessions");
      sessions = [...(data.active || []), ...(data.completed || [])];
    } catch {
      /* ignore */
    }
    ul.innerHTML = pins
      .map((id) => {
        const s = sessions.find((x) => x.session_id === id);
        const name = s?.display_name || id;
        return `<li><button type="button" class="pinned-run-btn" data-id="${escapeHtml(id)}">${escapeHtml(name)}</button>
          <button type="button" class="btn btn-ghost btn-sm pinned-unpin" data-id="${escapeHtml(id)}" title="取消固定">×</button></li>`;
      })
      .join("");
    ul.querySelectorAll(".pinned-run-btn").forEach((btn) => {
      btn.addEventListener("click", () => Router.goSession(btn.dataset.id, "overview"));
    });
    ul.querySelectorAll(".pinned-unpin").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        UiStore.unpinRun(btn.dataset.id);
      });
    });
  },
};
// AI Generated End
