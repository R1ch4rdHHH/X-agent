// AI Generated Start
/** Non-blocking toast notifications. */
const Toast = {
  _root: null,

  init() {
    if (this._root) return;
    this._root = document.createElement("div");
    this._root.id = "toast-root";
    this._root.className = "toast-root";
    this._root.setAttribute("aria-live", "polite");
    document.body.appendChild(this._root);
  },

  show(message, kind = "info", durationMs = 4200) {
    this.init();
    const el = document.createElement("div");
    el.className = `toast toast-${kind}`;
    el.textContent = message;
    this._root.appendChild(el);
    requestAnimationFrame(() => el.classList.add("toast-visible"));
    setTimeout(() => {
      el.classList.remove("toast-visible");
      setTimeout(() => el.remove(), 280);
    }, durationMs);
  },

  success(msg) {
    this.show(msg, "ok");
  },
  error(msg) {
    this.show(msg, "err");
  },
  info(msg) {
    this.show(msg, "info");
  },
};
// AI Generated End
