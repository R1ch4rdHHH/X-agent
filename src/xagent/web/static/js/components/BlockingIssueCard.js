// AI Generated Start
const BlockingIssueCard = {
  render(host, items) {
    if (!host) return;
    const rows = items || [];
    if (!rows.length) {
      host.innerHTML = '<div class="blocking-empty">当前没有阻塞问题。</div>';
      return;
    }
    host.innerHTML = rows
      .map(
        (it) => `<button type="button" class="blocking-issue ${escapeHtml(it.severity || "info")}" data-tab="${escapeHtml(it.target_tab || "overview")}">
          <span class="status-dot ${it.severity === "error" ? "failed" : it.severity === "warning" ? "review" : "running"}"></span>
          <strong>${escapeHtml(it.message || it.kind)}</strong>
        </button>`
      )
      .join("");
    host.querySelectorAll(".blocking-issue").forEach((btn) => {
      btn.addEventListener("click", () => Router.goSession(History.detailId, btn.dataset.tab || "overview"));
    });
  },
};
// AI Generated End
