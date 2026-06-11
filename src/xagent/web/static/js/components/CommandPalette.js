// AI Generated Start
const CommandPalette = {
  _open: false,
  _items: [],

  init() {
    if ($("cmd-palette")) return;
    const el = document.createElement("div");
    el.id = "cmd-palette";
    el.className = "cmd-palette hidden";
    el.innerHTML = `
      <div class="cmd-palette-backdrop"></div>
      <div class="cmd-palette-dialog" role="dialog" aria-label="命令面板">
        <input type="text" id="cmd-input" class="input" placeholder="搜索命令或 Run…" autocomplete="off" />
        <ul id="cmd-list" class="cmd-list"></ul>
        <p class="hint cmd-hint">↑↓ 选择 · Enter 执行 · Esc 关闭</p>
      </div>`;
    document.body.appendChild(el);
    el.querySelector(".cmd-palette-backdrop").addEventListener("click", () => this.close());
    $("cmd-input").addEventListener("input", () => this.filter());
    $("cmd-input").addEventListener("keydown", (e) => this.onKey(e));
    document.addEventListener("keydown", (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        this.toggle();
      }
      if (e.key === "Escape" && this._open) this.close();
    });
  },

  toggle() {
    this._open ? this.close() : this.open();
  },

  async open() {
    this.init();
    this._open = true;
    $("cmd-palette").classList.remove("hidden");
    $("cmd-input").value = "";
    $("cmd-input").focus();
    await this.buildItems();
    this.filter();
  },

  close() {
    this._open = false;
    $("cmd-palette")?.classList.add("hidden");
  },

  async buildItems() {
    this._items = [
      { label: "Dashboard", run: () => Router.go("/dashboard") },
      // AI Generated Start
      { label: "新建 Run", run: () => Router.go("/projects/new") },
      // AI Generated End
      { label: "Runs 列表", run: () => Router.go("/runs") },
      { label: "Model Zoo", run: () => Router.go("/model-zoo") },
      { label: "数据源", run: () => Router.go("/data") },
      { label: "设置", run: () => Router.go("/settings") },
    ];
    if (History.detailId) {
      const id = History.detailId;
      this._items.push(
        { label: `推进一步 (${id})`, run: () => History.advance() },
        { label: `运行搜索 (${id})`, run: () => History.runSearch() },
        { label: `停止任务 (${id})`, run: () => History.stopTask() },
        { label: `Review (${id})`, run: () => Router.goSession(id, "review") }
      );
    }
    try {
      const data = await api("/api/sessions");
      [...(data.active || []), ...(data.completed || [])].slice(0, 30).forEach((s) => {
        this._items.push({
          label: `打开 Run: ${s.display_name || s.session_id}`,
          run: () => Router.goSession(s.session_id, "overview"),
        });
      });
    } catch {
      /* ignore */
    }
  },

  filter() {
    const q = ($("cmd-input")?.value || "").toLowerCase();
    const list = $("cmd-list");
    const matched = this._items.filter((it) => !q || it.label.toLowerCase().includes(q));
    list.innerHTML = matched
      .slice(0, 12)
      .map(
        (it, i) =>
          `<li class="cmd-item${i === 0 ? " active" : ""}" data-idx="${i}">${escapeHtml(it.label)}</li>`
      )
      .join("");
    list.querySelectorAll(".cmd-item").forEach((li) => {
      li.addEventListener("click", () => {
        const idx = parseInt(li.dataset.idx, 10);
        matched[idx]?.run?.();
        this.close();
      });
    });
    this._matched = matched;
  },

  onKey(e) {
    if (e.key === "Enter") {
      this._matched?.[0]?.run?.();
      this.close();
    }
  },
};
// AI Generated End
