// AI Generated Start
const Workspace = {
  selectedFile: null,
  datasources: [],
  sessionId: null,
  intentDraft: null,
  // AI Generated Start
  createLogs: [],
  // AI Generated End

  init() {
    const createBtn = $("ws-btn-create");
    if (!createBtn) {
      console.error("workspace: #ws-btn-create not found");
      return;
    }
    this.bindMode();
    this.bindSegmented("ws-paradigm-group", "paradigm");
    this.bindSegmented("ws-family-group", "family");
    this.syncCausalTemplatePanel();
    this.bindFilePicker();
    this.bindDatasource();
    this.loadDatasources();
    createBtn.addEventListener("click", () => this.createSession());
    $("ws-btn-confirm-intent")?.addEventListener("click", () => this.confirmAndGenerateSpec());
    $("ws-btn-reanalyze")?.addEventListener("click", () => this.analyzeIntent());
    $("ws-business-goal")?.addEventListener("input", () => this.syncCreateButton());
    $("ws-success-go").addEventListener("click", () => {
      const id = $("ws-success-id").textContent;
      // AI Generated Start
      if (id && id.startsWith("proj_")) Router.goSession(id, "overview");
      // AI Generated End
    });
    $("ws-create-another").addEventListener("click", () => this.showForm());
    $("server-path")?.addEventListener("input", () => this.syncCreateButton());
    $("ws-datasource-select")?.addEventListener("change", () => this.onDatasourceChange());
    $("ws-db-table")?.addEventListener("input", () => this.syncCreateButton());
    $("ws-db-sql")?.addEventListener("input", () => this.syncCreateButton());
    this.syncCreateButton();
  },

  syncCausalTemplatePanel() {
    const wrap = $("ws-causal-template-wrap");
    if (!wrap) return;
    const causal = this.selectedParadigm() === "causal";
    wrap.classList.toggle("hidden", !causal);
  },

  createOptionsPayload() {
    const payload = {
      model_paradigm: this.selectedParadigm(),
      task_family: this.selectedFamily(),
    };
    if (payload.model_paradigm === "causal") {
      payload.preferred_template_id = $("ws-causal-template")?.value || "dragonnet_v1";
    }
    return payload;
  },

  paradigmLabel(paradigm) {
    if (paradigm === "generative") return "生成式";
    if (paradigm === "causal") return "因果 / Uplift";
    return "判别式";
  },

  bindSegmented(groupId, dataAttr) {
    const group = $(groupId);
    if (!group) return;
    group.querySelectorAll(".segmented-item").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (btn.disabled) return;
        group.querySelectorAll(".segmented-item").forEach((t) => t.classList.remove("active"));
        btn.classList.add("active");
        if (groupId === "ws-paradigm-group") this.syncCausalTemplatePanel();
        this.syncCreateButton();
      });
    });
  },

  selectedParadigm() {
    return (
      document.querySelector("#ws-paradigm-group .segmented-item.active")?.dataset.paradigm ||
      "discriminative"
    );
  },

  selectedFamily() {
    return (
      document.querySelector("#ws-family-group .segmented-item.active")?.dataset.family ||
      "classification"
    );
  },

  activeMode() {
    return document.querySelector("#page-workspace .segmented-item.active")?.dataset.mode || "datasource";
  },

  syncCreateButton() {
    const btn = $("ws-btn-create");
    if (!btn) return;
    btn.disabled = !this.canCreate();
    // AI Generated Start
    this.setWizardStep(this.canCreate() ? "intent" : "data");
    // AI Generated End
  },

  canCreate() {
    const goal = $("ws-business-goal")?.value.trim();
    if (!goal) return false;
    const mode = this.activeMode();
    if (mode === "datasource") {
      const id = $("ws-datasource-select")?.value;
      if (!id) return false;
      const ds = this.datasources.find((d) => d.id === id);
      if (!ds) return false;
      if (ds.type === "file") return true;
      const table = $("ws-db-table")?.value.trim();
      const sql = $("ws-db-sql")?.value.trim();
      return Boolean(table || sql || ds.default_table);
    }
    if (mode === "path") return Boolean($("server-path")?.value.trim());
    return Boolean(this.selectedFile);
  },

  showForm() {
    $("ws-form").classList.remove("hidden");
    $("ws-intent-panel")?.classList.add("hidden");
    $("ws-success").classList.add("hidden");
    this.sessionId = null;
    this.intentDraft = null;
    this.selectedFile = null;
    $("csv-file").value = "";
    $("ws-file-preview").classList.add("hidden");
    $("ws-display-name").value = "";
    $("server-path").value = "";
    $("ws-db-table").value = "";
    $("ws-db-sql").value = "";
    $("ws-business-goal").value = "";
    // AI Generated Start
    this.clearCreateLog();
    // AI Generated End
    this.syncCreateButton();
  },

  showSuccess(session) {
    $("ws-form").classList.add("hidden");
    $("ws-intent-panel")?.classList.add("hidden");
    $("ws-success").classList.remove("hidden");
    $("ws-success-id").textContent = session.session_id;
    $("ws-success-name").textContent = session.display_name || session.session_id;
  },

  showIntentPanel(draft) {
    this.intentDraft = draft;
    $("ws-intent-panel")?.classList.remove("hidden");
    const fp = draft?.cost_matrix?.false_positive;
    const fn = draft?.cost_matrix?.false_negative;
    $("ws-intent-meta").textContent = [
      `模型: ${this.paradigmLabel(draft?.model_paradigm)}`,
      `任务: ${draft?.task_family === "regression" ? "回归" : "分类"}`,
      fp ? `FP 代价 ${fp.cost}` : "",
      fn ? `FN 代价 ${fn.cost}` : "",
    ]
      .filter(Boolean)
      .join(" · ");
    const lines = [
      draft?.intent_summary || "",
      draft?.llm_rationale ? `\n【推理】\n${draft.llm_rationale}` : "",
      draft?.risks?.length ? `\n【风险】\n${draft.risks.join("\n")}` : "",
    ];
    $("ws-intent-summary").textContent = lines.join("\n").trim() || "（无摘要）";
    if (draft?.model_paradigm === "generative") {
      $("ws-intent-status").textContent =
        "注意：生成式管线尚未实现，确认后无法进入基线训练。";
    }
  },

  bindMode() {
    document.querySelectorAll("#page-workspace .segmented-item").forEach((tab) => {
      if (!tab.dataset.mode) return;
      tab.addEventListener("click", () => {
        const mode = tab.dataset.mode;
        document.querySelectorAll("#page-workspace .segmented-item").forEach((t) => {
          if (t.dataset.mode) t.classList.toggle("active", t.dataset.mode === mode);
        });
        $("ws-mode-datasource").classList.toggle("hidden", mode !== "datasource");
        $("ws-mode-upload").classList.toggle("hidden", mode !== "upload");
        $("ws-mode-path").classList.toggle("hidden", mode !== "path");
        this.syncCreateButton();
      });
    });
  },

  bindDatasource() {},

  async loadDatasources() {
    const sel = $("ws-datasource-select");
    const hint = $("ws-datasource-hint");
    try {
      const data = await api("/api/datasources");
      this.datasources = data.datasources || [];
      sel.innerHTML = "";
      if (!this.datasources.length) {
        sel.innerHTML = '<option value="">（未配置）</option>';
        hint.textContent =
          "请在项目根目录 config.yaml 的 datasources 中添加数据源（可复制 config.yaml.example），然后重启服务。";
        this.syncCreateButton();
        return;
      }
      const opt0 = document.createElement("option");
      opt0.value = "";
      opt0.textContent = "请选择数据源…";
      sel.appendChild(opt0);
      this.datasources.forEach((ds) => {
        const o = document.createElement("option");
        o.value = ds.id;
        const kind = ds.type === "file" ? "文件" : "数据库";
        o.textContent = `${ds.label || ds.id}（${kind}）`;
        sel.appendChild(o);
      });
      hint.textContent = `共 ${this.datasources.length} 个服务器数据源`;
      this.onDatasourceChange();
    } catch (e) {
      sel.innerHTML = '<option value="">加载失败</option>';
      hint.textContent = `无法加载数据源列表：${e.message || e}`;
    }
    this.syncCreateButton();
  },

  onDatasourceChange() {
    const id = $("ws-datasource-select")?.value;
    const ds = this.datasources.find((d) => d.id === id);
    const dbFields = $("ws-datasource-db-fields");
    const hint = $("ws-datasource-hint");
    if (!ds) {
      dbFields?.classList.add("hidden");
      this.syncCreateButton();
      return;
    }
    if (ds.type === "file") {
      dbFields?.classList.add("hidden");
      hint.textContent = ds.path ? `服务器文件：${ds.path}` : "文件路径未配置";
    } else {
      dbFields?.classList.remove("hidden");
      const parts = [ds.dialect, ds.host, ds.database].filter(Boolean).join(" / ");
      hint.textContent = parts || "数据库连接（密钥在 config.yaml / .env）";
      if (ds.default_table && !$("ws-db-table").value.trim()) {
        $("ws-db-table").value = ds.default_table;
      }
    }
    this.syncCreateButton();
  },

  bindFilePicker() {
    const input = $("csv-file");
    const zone = $("ws-drop-zone");
    $("ws-pick-file").addEventListener("click", () => input.click());
    zone.addEventListener("click", () => input.click());
    input.addEventListener("change", () => {
      const f = input.files[0];
      if (f) this.setFile(f);
    });
    ["dragenter", "dragover"].forEach((ev) => {
      zone.addEventListener(ev, (e) => {
        e.preventDefault();
        zone.classList.add("dragover");
      });
    });
    ["dragleave", "drop"].forEach((ev) => {
      zone.addEventListener(ev, (e) => {
        e.preventDefault();
        zone.classList.remove("dragover");
      });
    });
    zone.addEventListener("drop", (e) => {
      const f = e.dataTransfer?.files?.[0];
      if (f) this.setFile(f);
    });
    $("ws-clear-file").addEventListener("click", (e) => {
      e.stopPropagation();
      this.setFile(null);
    });
  },

  setFile(file) {
    this.selectedFile = file;
    if (!file) {
      $("ws-file-preview").classList.add("hidden");
      this.syncCreateButton();
      return;
    }
    if (!file.name.toLowerCase().endsWith(".csv")) {
      alert("请选择 CSV 文件");
      return;
    }
    $("ws-file-name").textContent = file.name;
    $("ws-file-size").textContent = `${(file.size / 1024).toFixed(1)} KB`;
    $("ws-file-preview").classList.remove("hidden");
    this.syncCreateButton();
  },

  async createSessionRecord() {
    const mode = this.activeMode();
    const displayName = $("ws-display-name").value.trim();
    if (mode === "datasource") {
      const datasourceId = $("ws-datasource-select").value;
      return api("/api/sessions/from-datasource", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          datasource_id: datasourceId,
          display_name: displayName || null,
          table: $("ws-db-table").value.trim() || null,
          sql: $("ws-db-sql").value.trim() || null,
          ...this.createOptionsPayload(),
        }),
      });
    }
    if (mode === "path") {
      const path = $("server-path").value.trim();
      if (!path) throw new Error("请填写服务器路径");
      return api("/api/sessions/from-path", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          dataset_path: path,
          display_name: displayName || null,
          ...this.createOptionsPayload(),
        }),
      });
    }
    const file = this.selectedFile || $("csv-file").files[0];
    if (!file) throw new Error("请选择 CSV 文件");
    const fd = new FormData();
    fd.append("file", file);
    if (displayName) fd.append("display_name", displayName);
    const opts = this.createOptionsPayload();
    if (opts.model_paradigm) fd.append("model_paradigm", opts.model_paradigm);
    if (opts.task_family) fd.append("task_family", opts.task_family);
    if (opts.preferred_template_id) fd.append("preferred_template_id", opts.preferred_template_id);
    return api("/api/sessions", { method: "POST", body: fd });
  },

  async analyzeIntent() {
    if (!this.sessionId) return;
    const statusEl = $("ws-intent-status") || $("ws-create-status");
    // AI Generated Start
    this.appendCreateLog("正在进行 LLM 对话：业务意图分析");
    // AI Generated End
    statusEl.textContent = "LLM 分析业务意图中…";
    // AI Generated Start
    this.setWizardStep("analysis");
    // AI Generated End
    const draft = await api(`/api/sessions/${this.sessionId}/intent/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ...this.createOptionsPayload(),
        business_goal_text: $("ws-business-goal").value.trim(),
      }),
    });
    this.showIntentPanel(draft.draft);
    // AI Generated Start
    this.setWizardStep("spec");
    // AI Generated End
    statusEl.textContent = "";
    // AI Generated Start
    this.appendCreateLog("LLM 业务意图分析完成，等待确认");
    // AI Generated End
  },

  async createSession() {
    const statusEl = $("ws-create-status");
    const createBtn = $("ws-btn-create");
    if (!this.canCreate()) {
      statusEl.textContent = "请填写数据源/文件与业务目标描述";
      return;
    }
    createBtn.disabled = true;
    // AI Generated Start
    this.clearCreateLog();
    this.appendCreateLog("任务已开始：创建会话");
    this.appendCreateLog("正在创建任务：会话初始化 + 数据探针");
    // AI Generated End
    statusEl.textContent = "创建会话并运行数据探针（约 5–30 秒）…";
    try {
      const session = await this.createSessionRecord();
      this.sessionId = session.session_id;
      // AI Generated Start
      this.appendCreateLog(`会话创建成功：${session.session_id}`);
      // AI Generated End
      statusEl.textContent = "数据探针完成，正在分析业务意图…";
      await this.analyzeIntent();
      statusEl.textContent = "请确认下方 LLM 分析结果";
      // AI Generated Start
      this.appendCreateLog("创建流程完成：请确认意图并生成 Task Spec");
      // AI Generated End
    } catch (e) {
      statusEl.textContent = `失败：${e.message || e}`;
      // AI Generated Start
      this.appendCreateLog(`任务失败：${e.message || e}`);
      // AI Generated End
    } finally {
      this.syncCreateButton();
    }
  },

  async confirmAndGenerateSpec() {
    if (!this.sessionId || !this.intentDraft) return;
    const statusEl = $("ws-intent-status");
    const btn = $("ws-btn-confirm-intent");
    btn.disabled = true;
    // AI Generated Start
    this.appendCreateLog("正在创建任务：确认业务意图");
    // AI Generated End
    statusEl.textContent = "确认意图并生成 Task Spec…";
    try {
      // AI Generated Start
      if (this.intentDraft.model_paradigm === "generative") {
        statusEl.textContent = "生成式管线尚未实现，请选择判别式任务继续。";
        btn.disabled = false;
        return;
      }
      // AI Generated End
      await api(`/api/sessions/${this.sessionId}/intent`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ profile: this.intentDraft }),
      });
      // AI Generated Start
      this.appendCreateLog("正在创建任务：生成 Task Spec");
      // AI Generated End
      await api(`/api/sessions/${this.sessionId}/task-spec/generate`, { method: "POST" });
      const detail = await api(`/api/sessions/${this.sessionId}`);
      this.showSuccess(detail);
      statusEl.textContent = "";
      // AI Generated Start
      this.appendCreateLog("Task Spec 已生成，任务进入可训练状态");
      this.setWizardStep("spec");
      // AI Generated End
      // AI Generated Start
      Router.goSession(this.sessionId, "overview");
      // AI Generated End
    } catch (e) {
      statusEl.textContent = `失败：${e.message || e}`;
      // AI Generated Start
      this.appendCreateLog(`任务失败：${e.message || e}`);
      // AI Generated End
    } finally {
      btn.disabled = false;
    }
  },
  // AI Generated Start
  clearCreateLog() {
    this.createLogs = [];
    const box = $("ws-create-log");
    if (box) box.textContent = "（暂无任务日志）";
  },

  appendCreateLog(message) {
    const box = $("ws-create-log");
    if (!box) return;
    const now = new Date().toLocaleTimeString("zh-CN", { hour12: false });
    this.createLogs.push(`[${now}] ${message}`);
    this.createLogs = this.createLogs.slice(-80);
    box.textContent = this.createLogs.join("\n");
  },

  setWizardStep(step) {
    const order = ["data", "intent", "analysis", "spec"];
    const idx = order.indexOf(step);
    document.querySelectorAll("#mission-wizard-stepper [data-step]").forEach((el) => {
      const i = order.indexOf(el.dataset.step);
      el.classList.toggle("active", i === idx);
      el.classList.toggle("done", i >= 0 && idx >= 0 && i < idx);
    });
  },
  // AI Generated End
};
// AI Generated End
