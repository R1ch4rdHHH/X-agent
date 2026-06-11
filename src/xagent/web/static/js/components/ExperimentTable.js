// AI Generated Start
const ExperimentTable = {
  _rows: [],
  _sort: { key: "created_at", dir: -1 },
  _filter: "",
  _visible: { eid: true, runner: true, status: true, score: true, round: true, directive: true },
  _selected: new Set(),
  onSelectionChange: null,

  mount(tbodyId, toolbarId) {
    this.tbody = $(tbodyId);
    this.toolbar = $(toolbarId);
    if (this.toolbar && !this.toolbar.dataset.bound) {
      this.toolbar.dataset.bound = "1";
      this.toolbar.innerHTML = `
        <div class="exp-toolbar-row">
          <input type="search" id="exp-filter" class="input input-sm" placeholder="筛选 ID / runner / 状态…" />
          <select id="exp-sort" class="input input-sm">
            <option value="score-desc">得分 ↓</option>
            <option value="score-asc">得分 ↑</option>
            <option value="time-desc">时间 ↓</option>
            <option value="time-asc">时间 ↑</option>
            <option value="round-desc">轮次 ↓</option>
          </select>
          <details class="exp-cols-menu">
            <summary class="btn btn-ghost btn-sm">列</summary>
            <div class="exp-cols-panel" id="exp-cols-panel"></div>
          </details>
          <span id="exp-select-count" class="text-muted text-sm"></span>
        </div>`;
      $("exp-filter")?.addEventListener("input", (e) => {
        this._filter = e.target.value.toLowerCase();
        this.paint();
      });
      $("exp-sort")?.addEventListener("change", (e) => this.applySortKey(e.target.value));
      const panel = $("exp-cols-panel");
      Object.entries(this._visible).forEach(([k, on]) => {
        const label = { eid: "实验 ID", runner: "Runner", status: "状态", score: "Score", round: "轮次", directive: "Directive" }[k];
        panel.innerHTML += `<label class="toggle-pill"><input type="checkbox" data-col="${k}" ${on ? "checked" : ""}/><span>${label}</span></label>`;
      });
      panel.querySelectorAll("input").forEach((inp) => {
        inp.addEventListener("change", () => {
          this._visible[inp.dataset.col] = inp.checked;
          this.paint();
        });
      });
    }
  },

  applySortKey(key) {
    const map = {
      "score-desc": { key: "primary_score", dir: -1 },
      "score-asc": { key: "primary_score", dir: 1 },
      "time-desc": { key: "created_at", dir: -1 },
      "time-asc": { key: "created_at", dir: 1 },
      "round-desc": { key: "search_round", dir: -1 },
    };
    this._sort = map[key] || this._sort;
    this.paint();
  },

  setRows(runs, sessionId, activityLog) {
    this._rows = SearchRounds.assignRuns(runs || [], sessionId, activityLog || "");
    this.paint();
  },

  getSelectedIds() {
    return [...this._selected];
  },

  paint() {
    if (!this.tbody) return;
    let rows = [...this._rows];
    if (this._filter) {
      rows = rows.filter((r) => {
        const blob = [r.experiment_id, r.runner_type, r.status, r.directive_id]
          .join(" ")
          .toLowerCase();
        return blob.includes(this._filter);
      });
    }
    const { key, dir } = this._sort;
    rows.sort((a, b) => {
      const av = a[key];
      const bv = b[key];
      if (av == null && bv == null) return 0;
      if (av == null) return 1;
      if (bv == null) return -1;
      if (key === "created_at") return dir * String(av).localeCompare(String(bv));
      return dir * (Number(av) - Number(bv));
    });

    const cols = this._visible;
    this.tbody.innerHTML = "";
    if (!rows.length) {
      this.tbody.innerHTML = `<tr><td colspan="8" class="empty-hint">尚无实验</td></tr>`;
      return;
    }
    rows.forEach((r) => {
      const tr = document.createElement("tr");
      const st = r.status || "—";
      const eid = r.experiment_id || "";
      const checked = this._selected.has(eid);
      if (["running", "queued"].includes(st)) tr.classList.add("row-running");
      if (st.startsWith("failed")) tr.classList.add("row-failed");
      if (st === "succeeded") tr.classList.add("row-ok");
      tr.innerHTML = `
        <td><input type="checkbox" class="exp-row-cb" data-eid="${escapeHtml(eid)}" ${checked ? "checked" : ""} aria-label="对比"/></td>
        ${cols.eid ? `<td><code class="mono">${escapeHtml(String(eid).slice(0, 12))}</code></td>` : ""}
        ${cols.runner ? `<td>${escapeHtml(r.runner_type || "—")}</td>` : ""}
        ${cols.status ? `<td><span class="act-status ${st}">${STATUS_LABELS[st] || st}</span></td>` : ""}
        ${cols.score ? `<td class="tabular-nums">${formatRunScore(r)}</td>` : ""}
        ${cols.round ? `<td>${r.search_round === 0 ? "基线" : `R${r.search_round}`}</td>` : ""}
        ${cols.directive ? `<td class="text-muted">${escapeHtml(String(r.directive_id || "—").slice(0, 10))}</td>` : ""}
        <td class="exp-actions">
          <button type="button" class="btn btn-ghost btn-sm exp-log" data-run="${escapeHtml(eid)}">日志</button>
          <button type="button" class="btn btn-ghost btn-sm exp-code" data-run="${escapeHtml(eid)}">代码</button>
          <button type="button" class="btn btn-ghost btn-sm exp-diff" data-run="${escapeHtml(eid)}">Diff</button>
        </td>`;
      this.tbody.appendChild(tr);
    });

    $("exp-select-count").textContent = this._selected.size
      ? `已选 ${this._selected.size} 条对比曲线`
      : "";

    this.tbody.querySelectorAll(".exp-row-cb").forEach((cb) => {
      cb.addEventListener("change", () => {
        const id = cb.dataset.eid;
        if (cb.checked) this._selected.add(id);
        else this._selected.delete(id);
        $("exp-select-count").textContent = `已选 ${this._selected.size} 条对比曲线`;
        if (this.onSelectionChange) this.onSelectionChange(this.getSelectedIds());
      });
    });
    this.tbody.querySelectorAll(".exp-log").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        History.openRunLogs(btn.dataset.run);
      });
    });
    this.tbody.querySelectorAll(".exp-code").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        History.openTrainingCode(btn.dataset.run);
      });
    });
    this.tbody.querySelectorAll(".exp-diff").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        DiffPanel.open(History.detailId, btn.dataset.run);
      });
    });
  },
};
// AI Generated End
