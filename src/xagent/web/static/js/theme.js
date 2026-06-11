// AI Generated Start
/** Theme: Nebula Console defaults to dark; light remains optional via topbar toggle. */
const Theme = {
  STORAGE_KEY: "xagent:theme",
  DEFAULT: "dark",

  init() {
    const saved = localStorage.getItem(this.STORAGE_KEY);
    const theme = saved === "dark" || saved === "light" ? saved : this.DEFAULT;
    this.apply(theme, false);
    const btn = document.getElementById("btn-theme-toggle");
    if (btn) {
      btn.addEventListener("click", () => this.toggle());
    }
    this.syncToggleLabel();
  },

  current() {
    return document.documentElement.getAttribute("data-theme") || this.DEFAULT;
  },

  apply(theme, persist = true) {
    const t = theme === "dark" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", t);
    const meta = document.querySelector('meta[name="color-scheme"]');
    if (meta) meta.setAttribute("content", t);
    if (persist) {
      localStorage.setItem(this.STORAGE_KEY, t);
    }
    this.syncToggleLabel();
  },

  toggle() {
    this.apply(this.current() === "dark" ? "light" : "dark");
  },

  syncToggleLabel() {
    const btn = document.getElementById("btn-theme-toggle");
    if (!btn) return;
    const dark = this.current() === "dark";
    btn.setAttribute("aria-label", dark ? "切换到浅色主题" : "切换到深色主题");
    btn.title = dark ? "浅色模式" : "深色模式";
    btn.textContent = dark ? "☀" : "☾";
  },
};

document.addEventListener("DOMContentLoaded", () => Theme.init());
// AI Generated End
