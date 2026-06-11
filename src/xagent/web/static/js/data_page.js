// AI Generated Start
const DataPage = {
  init() {
    $("data-refresh")?.addEventListener("click", () => this.load());
    $("data-go-create")?.addEventListener("click", () => Router.go("/projects/new"));
  },

  async load() {
    const tbody = $("data-tbody");
    if (!tbody) return;
    tbody.innerHTML = '<tr><td colspan="4" class="text-muted">加载中…</td></tr>';
    try {
      const data = await api("/api/datasources");
      const list = data.datasources || [];
      if (!list.length) {
        tbody.innerHTML =
          '<tr><td colspan="4" class="text-muted">未配置数据源。请在 config.yaml 的 datasources 中添加后重启服务。</td></tr>';
        return;
      }
      tbody.innerHTML = list
        .map(
          (ds) => `<tr>
          <td><code>${escapeHtml(ds.id || "")}</code></td>
          <td>${escapeHtml(ds.type || "—")}</td>
          <td>${escapeHtml(ds.description || ds.path || ds.host || "—")}</td>
          <td><button type="button" class="btn btn-ghost btn-sm data-use-ds" data-id="${escapeHtml(ds.id)}">用于新建 Run</button></td>
        </tr>`
        )
        .join("");
      tbody.querySelectorAll(".data-use-ds").forEach((btn) => {
        btn.addEventListener("click", () => {
          Router.go("/projects");
          setTimeout(() => {
            const sel = $("ws-datasource-select");
            if (sel) sel.value = btn.dataset.id;
          }, 80);
        });
      });
    } catch (e) {
      tbody.innerHTML = `<tr><td colspan="4" class="text-muted">${escapeHtml(e.message || String(e))}</td></tr>`;
    }
  },
};
// AI Generated End
