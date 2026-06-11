// AI Generated Start
const ModelZooPage = {
  init() {
    $("zoo-refresh")?.addEventListener("click", () => this.load());
    $("zoo-filter-paradigm")?.addEventListener("change", () => this.load());
  },

  async load() {
    const tbody = $("zoo-tbody");
    if (!tbody) return;
    const paradigm = $("zoo-filter-paradigm")?.value || "";
    const q = paradigm ? `?paradigm=${encodeURIComponent(paradigm)}` : "";
    tbody.innerHTML = '<tr><td colspan="5" class="text-muted">加载中…</td></tr>';
    try {
      const data = await api(`/api/model-zoo/templates${q}`);
      $("zoo-enabled-badge").textContent = data.enabled ? "已启用" : "未启用";
      $("zoo-enabled-badge").className = `badge ${data.enabled ? "ok" : ""}`;
      const rows = data.templates || [];
      if (!rows.length) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-muted">无匹配模板</td></tr>';
        return;
      }
      tbody.innerHTML = rows
        .map(
          (t) => `<tr>
          <td><code>${escapeHtml(t.template_id)}</code></td>
          <td>${escapeHtml(t.label)}</td>
          <td>${(t.paradigms || []).map(escapeHtml).join(", ")}</td>
          <td>${(t.task_types || []).slice(0, 3).map(escapeHtml).join(", ")}${(t.task_types || []).length > 3 ? "…" : ""}</td>
          <td><span class="badge">${escapeHtml(t.phase || "—")}</span></td>
        </tr>`
        )
        .join("");
      const blocks = $("zoo-blocks");
      if (blocks) {
        blocks.innerHTML = (data.blocks || [])
          .map((b) => `<span class="chip">${escapeHtml(b.block_id)} — ${escapeHtml(b.description)}</span>`)
          .join("");
      }
    } catch (e) {
      tbody.innerHTML = `<tr><td colspan="5">${escapeHtml(e.message || String(e))}</td></tr>`;
    }
  },
};
// AI Generated End
