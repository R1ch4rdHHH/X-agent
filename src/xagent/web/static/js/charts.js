// AI Generated Start
/** Lightweight SVG charts (no external deps). */
const Charts = {
  renderLineChart(container, points, opts = {}) {
    if (!container) return;
    const w = opts.width || container.clientWidth || 400;
    const h = opts.height || 160;
    const pad = { t: 12, r: 12, b: 28, l: 44 };
    const innerW = w - pad.l - pad.r;
    const innerH = h - pad.t - pad.b;
    const vals = points.map((p) => Number(p.y)).filter((v) => !Number.isNaN(v));
    if (!vals.length) {
      container.innerHTML = '<p class="text-muted chart-empty">暂无成功实验得分数据</p>';
      return;
    }
    const minY = Math.min(...vals);
    const maxY = Math.max(...vals);
    const span = maxY - minY || 1;
    const xs = points.length > 1 ? points.length - 1 : 1;
    const scaleX = (i) => pad.l + (i / xs) * innerW;
    const scaleY = (v) => pad.t + innerH - ((v - minY) / span) * innerH;
    const path = points
      .map((p, i) => `${i === 0 ? "M" : "L"}${scaleX(i).toFixed(1)},${scaleY(Number(p.y)).toFixed(1)}`)
      .join(" ");
    container.innerHTML = `
      <svg class="chart-svg" viewBox="0 0 ${w} ${h}" width="100%" height="${h}" role="img" aria-label="得分趋势">
        <line x1="${pad.l}" y1="${pad.t + innerH}" x2="${w - pad.r}" y2="${pad.t + innerH}" stroke="var(--chart-grid)" />
        <line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${pad.t + innerH}" stroke="var(--chart-grid)" />
        <text x="4" y="${pad.t + 8}" class="chart-axis-label">${maxY.toFixed(3)}</text>
        <text x="4" y="${pad.t + innerH}" class="chart-axis-label">${minY.toFixed(3)}</text>
        <path d="${path}" fill="none" stroke="var(--chart-line)" stroke-width="2" />
        ${points
          .map(
            (p, i) =>
              `<circle cx="${scaleX(i).toFixed(1)}" cy="${scaleY(Number(p.y)).toFixed(1)}" r="3" fill="var(--chart-line)" />`
          )
          .join("")}
      </svg>
      <p class="chart-caption text-muted">${opts.caption || "primary_score 随实验序号"}</p>`;
  },

  renderBarChart(container, items, opts = {}) {
    if (!container) return;
    const w = opts.width || container.clientWidth || 400;
    const h = opts.height || 140;
    const pad = { t: 8, r: 8, b: 36, l: 8 };
    const barW = Math.max(12, (w - pad.l - pad.r) / Math.max(items.length, 1) - 6);
    const maxV = Math.max(...items.map((x) => x.value), 1);
    container.innerHTML =
      items.length === 0
        ? '<p class="text-muted chart-empty">暂无数据</p>'
        : `<svg class="chart-svg" viewBox="0 0 ${w} ${h}" width="100%" height="${h}">
        ${items
          .map((it, i) => {
            const bh = ((it.value / maxV) * (h - pad.b - pad.t)) | 0;
            const x = pad.l + i * (barW + 6);
            const y = h - pad.b - bh;
            const fill =
              it.kind === "ok"
                ? "var(--ok)"
                : it.kind === "fail"
                  ? "var(--err)"
                  : it.kind === "running"
                    ? "var(--info)"
                    : "var(--text-muted)";
            return `<rect x="${x}" y="${y}" width="${barW}" height="${bh}" fill="${fill}" rx="2"/>
              <text x="${x + barW / 2}" y="${h - 8}" text-anchor="middle" class="chart-axis-label">${escapeChartText(it.label)}</text>`;
          })
          .join("")}
      </svg>`;
  },

  renderRoundBars(container, runsInRound) {
    const items = runsInRound.map((r, i) => ({
      label: String(i + 1),
      value: r.primary_score != null ? Math.abs(Number(r.primary_score)) : 0.01,
      kind: r.status === "succeeded" ? "ok" : r.status?.startsWith("failed") ? "fail" : "running",
    }));
    this.renderBarChart(container, items, { caption: "本轮各实验 |score|" });
  },
};

function escapeChartText(s) {
  return String(s).replace(/[<>&"]/g, (c) => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;", '"': "&quot;" }[c]));
}
// AI Generated End
