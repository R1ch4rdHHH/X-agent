// AI Generated Start
const SettingsPage = {
  init() {
    $("settings-refresh")?.addEventListener("click", () => this.load());
  },

  async load() {
    const el = $("settings-config-pre");
    const meta = $("settings-loaded");
    if (meta) meta.textContent = `刷新于 ${new Date().toLocaleString("zh-CN")}`;
    if (!el) return;
    el.textContent = "加载中…";
    try {
      const data = await api("/api/config/public");
      el.textContent = JSON.stringify(data.config || {}, null, 2);
      if (typeof Prism !== "undefined") {
        el.classList.add("language-json");
        Prism.highlightElement(el);
      }
    } catch (e) {
      el.textContent = e.message || String(e);
    }
  },
};
// AI Generated End
