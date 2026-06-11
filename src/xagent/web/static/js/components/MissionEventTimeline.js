// AI Generated Start
const MissionEventTimeline = {
  render(host, events) {
    if (!host) return;
    const rows = (events || []).slice(-8).reverse();
    if (!rows.length) {
      host.innerHTML = '<p class="text-muted">暂无任务事件。执行操作后会在这里记录阶段变化。</p>';
      return;
    }
    host.innerHTML = `<ol class="mission-event-timeline">${rows
      .map(
        (ev) => `<li class="${escapeHtml(ev.status || "info")}">
          <span class="event-time">${escapeHtml(ev.ts || "")}</span>
          <strong>${escapeHtml(ev.message || ev.kind || "event")}</strong>
          <p>${escapeHtml(ev.section || "mission")} · ${escapeHtml(ev.kind || "")}</p>
        </li>`
      )
      .join("")}</ol>`;
  },
};
// AI Generated End
