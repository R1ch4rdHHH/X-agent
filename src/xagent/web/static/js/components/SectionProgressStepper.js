// AI Generated Start
const SectionProgressStepper = {
  render(host, sections) {
    if (!host) return;
    const rows = sections || [];
    if (!rows.length) {
      host.innerHTML = "";
      return;
    }
    host.innerHTML = `<div class="section-progress-stepper">${rows
      .map((s) => {
        const pct = s.progress_pct == null ? "" : `<span class="section-progress-bar"><span style="width:${Math.max(0, Math.min(100, Number(s.progress_pct) || 0))}%"></span></span>`;
        const iter = s.iteration?.total ? `<small>${s.iteration.current}/${s.iteration.total}</small>` : "";
        return `<div class="section-progress-item ${escapeHtml(s.status || "pending")}">
          <span class="section-dot"></span>
          <strong>${escapeHtml(s.label || s.id)}</strong>
          ${iter}
          ${pct}
          <p>${escapeHtml(s.message || s.phase || "")}</p>
        </div>`;
      })
      .join("")}</div>`;
  },
};
// AI Generated End
