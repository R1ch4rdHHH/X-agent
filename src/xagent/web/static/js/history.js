// AI Generated Start
const STATUS_LABELS = {
  queued: "排队",
  running: "训练中",
  succeeded: "成功",
  failed_error: "失败",
  failed_oom: "OOM",
  pending: "待运行",
};

const SOURCE_LABELS = {
  datasource_file: "服务器文件",
  datasource_db: "服务器数据库",
  database: "数据库",
  upload: "本地上传",
  local_path: "服务器路径",
};

const WF_LABELS = {
  init: "初始化",
  awaiting_intent: "业务意图",
  task_define: "任务定义",
  baselining: "基线",
  searching: "搜索中",
  optimizing: "优化",
  task_review: "审查",
  task_revise: "修订",
  final_eval: "终评",
  completed: "已完成",
  paused: "已暂停",
};

const DETAIL_TABS = ["overview", "experiments", "review", "artifacts", "logs", "traces"];
const ARTIFACT_SUBTABS = ["training-code", "summary", "manifest", "config"];

function formatRunScore(r) {
  if (r?.primary_score == null || r?.primary_score === "") return "—";
  const ps = Number(r.primary_score);
  let metrics = r.metrics_json;
  if (typeof metrics === "string" && metrics) {
    try {
      metrics = JSON.parse(metrics);
    } catch {
      metrics = null;
    }
  }
  const cost = metrics?.final_cost;
  if (cost != null && Math.abs(ps) < 1e-6) {
    return `0.0000 (业务成本=${cost})`;
  }
  if (cost != null) {
    return `${ps.toFixed(4)} (cost=${cost})`;
  }
  return ps.toFixed(4);
}

const LOOP_PHASE_LABELS = {
  propose: "Proposer",
  modify: "Modifier",
  execute: "Executor",
  training: "训练中",
  reflect: "Reflector",
};

const History = {
  listTab: "active",
  pollTimer: null,
  logPollTimer: null,
  detailId: null,
  detailTab: "overview",
  _artifactSub: "training-code",
  _trainLogOffset: 0,
  _activeRunId: null,
  _lastDetail: null,
  _lastActivityLog: "",
  _lastChallenges: null,
  _taskSpecLoaded: false,
  _taskSpecText: "",
  _manifestLoaded: false,
  _trainingCodeRunId: null,
  _trainingCodeLoadedFor: null,

  init() {
    $("hist-refresh").addEventListener("click", () => this.loadList());
    document.querySelectorAll(".hist-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        this.listTab = btn.dataset.tab;
        document.querySelectorAll(".hist-tab").forEach((b) => {
          b.classList.toggle("active", b.dataset.tab === this.listTab);
        });
        this.renderList(this._lastList);
      });
    });
    $("hist-back").addEventListener("click", () => Router.go("/runs"));
    $("hist-poll").addEventListener("change", () => this.togglePoll());
    $("btn-advance").addEventListener("click", () => this.advance());
    $("btn-run-search").addEventListener("click", () => this.runSearch());
    $("btn-auto-search").addEventListener("click", () => this.runAutoSearch());
    $("btn-finish-search").addEventListener("click", () => this.finishSearch());
    $("btn-stop-task").addEventListener("click", () => this.stopTask());
    $("btn-rcb-refresh").addEventListener("click", () => this.loadDetail(this.detailId));
    $("btn-refresh-detail").addEventListener("click", () => this.loadDetail(this.detailId));
    $("hist-delete").addEventListener("click", () => this.deleteSession());
    $("hist-copy-id").addEventListener("click", () => this.copySessionId());
    $("btn-challenge-tab")?.addEventListener("click", () => this.fetchChallenge());
    $("btn-ack-review-tab")?.addEventListener("click", () => this.ackReview());
    $("btn-review-continue-tab")?.addEventListener("click", () => this.continueSearchAfterReview());
    $("btn-review-send")?.addEventListener("click", () => this.sendReviewChat());
    $("btn-review-apply")?.addEventListener("click", () => this.applyReviewDraft());
    // AI Generated Start
    $("btn-goto-review")?.addEventListener("click", () => {
      if (this.detailId) Router.goSession(this.detailId, "review");
    });
    // AI Generated End
    $("btn-export-log").addEventListener("click", () => this.exportActivityLog());
    $("btn-training-code").addEventListener("click", () => this.openTrainingCode());
    $("btn-open-training-code").addEventListener("click", () => this.openTrainingCode());
    document.querySelectorAll(".detail-tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (!this.detailId) return;
        Router.goSession(this.detailId, btn.dataset.tab);
      });
    });
    document.querySelectorAll(".artifact-sub-tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (!this.detailId) return;
        this._artifactSub = btn.dataset.artifact || "training-code";
        Router.goSession(this.detailId, "artifacts", this._artifactSub);
      });
    });
    ExperimentTable.mount("hist-runs-tbody", "exp-table-toolbar");
    ExperimentTable.onSelectionChange = (ids) => MetricChart.setSelected(ids);
    MetricChart.init("chart-score-line");
    $("exp-chart-xmode")?.addEventListener("change", () => {
      if (this._lastDetail) this.renderSearchTab(this._lastDetail);
    });
    $("exp-round-filter")?.addEventListener("change", () => {
      if (this._lastDetail) this.renderSearchTab(this._lastDetail);
    });
    $("btn-pin-run")?.addEventListener("click", () => {
      if (this.detailId) {
        UiStore.pinRun(this.detailId);
        Toast.success("已固定到侧栏");
      }
    });
    this._bindExpSidebarResize();
  },

  _bindExpSidebarResize() {
    const bar = $("exp-run-sidebar");
    const handle = $("exp-sidebar-resize");
    if (!bar || !handle || handle.dataset.bound) return;
    handle.dataset.bound = "1";
    bar.style.width = `${UiStore.getRunSidebarWidth()}px`;
    let startX = 0;
    let startW = 0;
    const onMove = (e) => {
      const w = Math.min(420, Math.max(240, startW + (e.clientX - startX)));
      bar.style.width = `${w}px`;
      UiStore.setRunSidebarWidth(w);
    };
    const onUp = () => {
      document.removeEventListener("mousemove", onMove);
      document.removeEventListener("mouseup", onUp);
    };
    handle.addEventListener("mousedown", (e) => {
      e.preventDefault();
      startX = e.clientX;
      startW = bar.offsetWidth;
      document.addEventListener("mousemove", onMove);
      document.addEventListener("mouseup", onUp);
    });
  },

  openRunLogs(runId) {
    if (!this.detailId || !runId) return;
    this._activeRunId = runId;
    this._trainLogOffset = UiStore.getLogOffset(this.detailId, runId);
    $("hist-recent-log").textContent = "";
    // AI Generated Start
    Router.goSession(this.detailId, "logs");
    // AI Generated End
    this.startLogPoll(runId);
  },

  copySessionId() {
    if (!this.detailId) return;
    copyToClipboard(this.detailId)
      .then(() => {
        const btn = $("hist-copy-id");
        const prev = btn.textContent;
        btn.textContent = "已复制";
        setTimeout(() => {
          btn.textContent = prev;
        }, 1500);
      })
      .catch(() => alert(this.detailId));
  },

  _resolveTab(tab, artifactSub) {
    let main = tab || "overview";
    let sub = artifactSub || null;
    if (Router.TAB_LEGACY[main]) {
      const mapped = Router.TAB_LEGACY[main];
      if (mapped === "artifacts") {
        sub = sub || main;
        main = "artifacts";
      } else {
        main = mapped;
      }
    }
    if (!DETAIL_TABS.includes(main)) main = "overview";
    if (main === "artifacts") {
      sub = sub || this._artifactSub || "training-code";
      if (!ARTIFACT_SUBTABS.includes(sub)) sub = "training-code";
      this._artifactSub = sub;
    }
    return { main, sub };
  },

  switchTab(tab, artifactSub) {
    const { main, sub } = this._resolveTab(tab, artifactSub);
    this.detailTab = main;

    const header = document.querySelector(".detail-header-card");
    if (header) header.classList.toggle("artifacts-active", main === "artifacts");

    document.querySelectorAll(".detail-tab-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === main);
    });
    document.querySelectorAll(".artifact-sub-tab-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.artifact === (sub || this._artifactSub));
    });

    const panelIds = [
      "detail-tab-console",
      "detail-tab-search",
      "detail-tab-review",
      "detail-tab-logs",
      "detail-tab-llm",
      "detail-tab-training-code",
      "detail-tab-summary",
      "detail-tab-manifest",
      "detail-tab-config",
    ];
    panelIds.forEach((id) => {
      const el = $(id);
      if (el) el.classList.add("hidden");
    });

    const consoleEl = $("detail-tab-console");
    if (main === "overview") {
      consoleEl?.classList.remove("hidden");
      consoleEl?.classList.toggle("console-mode-overview", main === "overview");
      consoleEl?.classList.toggle("console-mode-experiments", main === "experiments");
    }
    if (main === "experiments") $("detail-tab-search")?.classList.remove("hidden");
    if (main === "review") $("detail-tab-review")?.classList.remove("hidden");
    if (main === "logs") $("detail-tab-logs")?.classList.remove("hidden");
    if (main === "traces") $("detail-tab-llm")?.classList.remove("hidden");
    if (main === "artifacts") {
      const subName = this._artifactSub || "training-code";
      $(`detail-tab-${subName}`)?.classList.remove("hidden");
    }

    if (main !== "overview" && main !== "logs") this.stopLogPoll();

    if (main === "artifacts" && sub === "config" && this.detailId && !this._taskSpecLoaded) {
      this.loadTaskSpec();
    }
    if (main === "artifacts" && sub === "manifest" && this.detailId && !this._manifestLoaded) {
      this.loadManifestTab();
    }
    if (main === "artifacts" && sub === "training-code") {
      this.loadTrainingCodeTab();
    }
    if (main === "experiments" && this._lastDetail) {
      this.renderSearchTab(this._lastDetail);
    }
    if (main === "review" && this.detailId && WorkflowUI.canReviewChat(this._lastDetail)) {
      if (!this._reviewSession) this.loadReviewSession();
    }
    if (main === "artifacts" && sub === "summary" && this._lastDetail) {
      this.renderSummary(this._lastDetail);
    }
    if ((main === "overview" || main === "logs") && this._activeRunId && !this.logPollTimer) {
      this.startLogPoll(this._activeRunId);
    }
  },

  resetDetailCache() {
    LogStream.stop();
    MetricChart.dispose();
    this._trainLogOffset = 0;
    this._activeRunId = null;
    this._lastChallenges = null;
    this._taskSpecLoaded = false;
    this._taskSpecText = "";
    this._manifestLoaded = false;
    this._trainingCodeRunId = null;
    this._trainingCodeLoadedFor = null;
    this.stopLogPoll();
  },

  formatEta(iso) {
    if (!iso) return "";
    try {
      const d = new Date(iso);
      if (Number.isNaN(d.getTime())) return "";
      return `预计完成约 ${d.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" })}`;
    } catch {
      return "";
    }
  },

  isLocked(d) {
    if (!this.detailId) return false;
    const active = d?.progress?.experiments?.active ?? d?.experiments_active ?? 0;
    const bl = d?.progress?.baselines || d?.baselines;
    const blDone =
      bl && (bl.total || 0) > 0 && (bl.done || 0) >= (bl.total || 0) && active === 0;
    const baselineRunning = d?.progress?.baseline_running || d?.baseline_running;
    const pending = d?.pending_task || d?.progress?.pending_task || d?.ui_state?.pending_task;
    if (pending && (pending.type === "round_review" || pending.phase === "round_review")) {
      return active > 0;
    }
    if (pending && (pending.type === "baselining" || pending.phase === "baselining")) {
      if (blDone || baselineRunning || active > 0) {
        return true;
      }
      return false;
    }
    if (RunController.isBusy(this.detailId) && (baselineRunning || active > 0 || pending)) {
      return true;
    }
    if (pending) return true;
    if (active > 0) return true;
    if (RunController.isBusy(this.detailId) && !blDone) {
      return true;
    }
    return false;
  },

  syncActionButtons(d) {
    const locked = this.isLocked(d);
    const stopBtn = $("btn-stop-task");
    if (stopBtn) {
      const showStop =
        RunController.isBusy(this.detailId) ||
        Boolean(d?.pending_task || d?.progress?.pending_task);
      stopBtn.classList.toggle("hidden", !showStop);
      stopBtn.disabled = RunController.getMode(this.detailId) === "cancelling";
    }
    const busy = RunController.isBusy(this.detailId);
    ["btn-advance", "btn-run-search", "btn-auto-search"].forEach((id) => {
      const el = $(id);
      if (el) el.setAttribute("aria-busy", busy ? "true" : "false");
    });
    const pending = d?.pending_task || d?.progress?.pending_task;
    const wf = d?.workflow_state;
    const canReviewChat = WorkflowUI.canReviewChat(d);
    const wfReview = d?.workflow_state === "task_review";
    const roundReviewWait = WorkflowUI.roundReviewWaiting(d);
    const canAdv = WorkflowUI.canAdvance(d, locked);
    const canSearch = WorkflowUI.canRunSearch(d, locked);

    $("hist-action-hint").textContent = WorkflowUI.hint(d) || "";

    const canFinishSearch = WorkflowUI.canFinishSearch(d, locked);

    $("btn-advance").disabled = !canAdv;
    $("btn-run-search").disabled = !canSearch;
    if ($("btn-auto-search")) $("btn-auto-search").disabled = !canSearch;
    if ($("btn-finish-search")) $("btn-finish-search").disabled = !canFinishSearch;
    $("btn-challenge-tab").disabled = !canReviewChat;
    $("btn-ack-review-tab").disabled = !canReviewChat || !wfReview;
    const btnContinue = $("btn-review-continue");
    const btnContinueTab = $("btn-review-continue-tab");
    if (btnContinue) {
      btnContinue.classList.toggle("hidden", !roundReviewWait);
      btnContinue.disabled = !canReviewChat;
    }
    if (btnContinueTab) {
      btnContinueTab.classList.toggle("hidden", !roundReviewWait);
      btnContinueTab.disabled = !canReviewChat;
    }

    $("hist-actions").classList.toggle("hidden", wfReview || WorkflowUI.isTerminal(d));
    const reviewBanner = $("hist-review-banner");
    if (reviewBanner) {
      const showBanner =
        canReviewChat && (wfReview || roundReviewWait || d?.workflow_state === "task_review");
      reviewBanner.classList.toggle("hidden", !showBanner);
    }

    if (pending?.label) {
      $("btn-advance").title = locked ? pending.label : "";
      $("btn-run-search").title = locked ? pending.label : "";
    } else {
      $("btn-advance").title = "";
      $("btn-run-search").title = "";
    }

    if (locked && pending?.label) {
      if (!canReviewChat && !roundReviewWait) {
        $("btn-advance").textContent = "任务进行中…";
        $("btn-run-search").textContent = "任务进行中…";
        if ($("btn-auto-search")) $("btn-auto-search").textContent = "任务进行中…";
      } else if (roundReviewWait) {
        $("btn-run-search").textContent = "请先完成 Review";
        if ($("btn-auto-search")) $("btn-auto-search").textContent = "等待轮次审查";
      }
    } else {
      $("btn-advance").textContent = "推进一步";
      $("btn-run-search").textContent = "运行内层搜索（1 轮）";
      if ($("btn-auto-search")) $("btn-auto-search").textContent = "自动搜索（多轮）";
    }

    if (d?.intent_required) {
      $("btn-advance").disabled = true;
      $("btn-run-search").disabled = true;
      if ($("btn-auto-search")) $("btn-auto-search").disabled = true;
    }
    if (wf === "task_define" && !d?.has_task_spec && !d?.intent_required) {
      $("btn-advance").disabled = true;
      $("hist-action-hint").textContent = "请在工作区完成业务意图并生成 Task Spec";
    }
    const intentBanner = $("hist-intent-banner");
    if (intentBanner) {
      if (d?.intent_required) {
        intentBanner.classList.remove("hidden");
        intentBanner.innerHTML =
          '须先完成<strong>业务意图</strong>（模型类别、任务类别、业务目标）并生成 Task Spec。' +
          ' <a href="#/projects">前往新建 Run</a>，或在 Artifacts → Task Spec 查看探针结果。';
      } else {
        intentBanner.classList.add("hidden");
      }
    }
  },

  _parseParams(raw) {
    if (raw && typeof raw === "object") return raw;
    try {
      return JSON.parse(raw || "{}");
    } catch {
      return {};
    }
  },

  trainingCodeRunId(p, d) {
    return this._trainingCodeRunId || this.resolveActiveRunId(p, d || {}) || "";
  },

  updateTrainingCodeButtons(p, d) {
    const runId = this.trainingCodeRunId(p, d);
    const show = Boolean(runId && this.detailId);
    const rcb = $("btn-training-code");
    const inline = $("btn-open-training-code");
    if (rcb) rcb.classList.toggle("hidden", !show);
    if (inline) inline.classList.toggle("hidden", !show);
  },

  openTrainingCode(runId) {
    if (!this.detailId) return;
    const p = this._lastDetail?.progress || {};
    const id = runId || this.trainingCodeRunId(p, this._lastDetail || {});
    if (!id) {
      Toast.info("当前没有可查看的训练运行");
      return;
    }
    this._trainingCodeRunId = id;
    this._trainingCodeLoadedFor = null;
    Router.goSession(this.detailId, "artifacts", "training-code");
  },

  async loadTrainingCodeTab(runId) {
    if (!this.detailId) return;
    const p = this._lastDetail?.progress || {};
    const eid = runId || this.trainingCodeRunId(p, this._lastDetail || {});
    if (!eid) {
      $("training-code-meta").textContent = "暂无进行中的训练运行";
      $("training-code-structure").textContent = "（等待训练启动后可查看模型结构与代码）";
      return;
    }
    if (this._trainingCodeLoadedFor === eid) return;
    $("training-code-meta").textContent = `加载中… · run ${eid.slice(0, 8)}…`;
    try {
      const data = await api(`/api/sessions/${this.detailId}/runs/${eid}/training-code`);
      this._trainingCodeLoadedFor = eid;
      const parts = [
        `runner: ${data.runner_type || "—"}`,
        data.code_snapshot ? `快照: ${data.code_snapshot}` : data.code_bundle_path ? `bundle: ${data.code_bundle_path}` : "",
        data.runner_script_path ? `script: ${data.runner_script_path}` : "",
      ].filter(Boolean);
      if (data.weights_retained === false) {
        parts.push(`权重已裁剪（仅 Top ${data.keep_model_weights_top_n || "?"} 保留 checkpoint）`);
      } else if (data.in_topn_weights) {
        parts.push("含模型权重");
      }
      $("training-code-meta").textContent = parts.join(" · ") || "—";
      let structText = data.model_structure || "（无模型结构摘要，见下方源码）";
      if (data.dsl_yaml && data.dsl_yaml.trim()) {
        structText += `\n\n【架构 DSL】\n${data.dsl_yaml.trim()}`;
      }
      $("training-code-structure").textContent = structText;
      const files = data.files || {};
      const showFile = (elId, key, titleEl) => {
        const el = $(elId);
        const text = files[key];
        if (!text) {
          el.classList.add("hidden");
          el.textContent = "";
          return;
        }
        el.classList.remove("hidden");
        el.textContent = text;
        if (titleEl) titleEl.classList.remove("hidden");
      };
      showFile("training-code-model", "model.py");
      showFile("training-code-train", "train.py");
      CodePanel.highlight($("training-code-model"), "python");
      CodePanel.highlight($("training-code-train"), "python");
      const runnerEl = $("training-code-runner");
      const runnerText = files["runner.py"];
      if (runnerText) {
        runnerEl.classList.remove("hidden");
        runnerEl.textContent = runnerText;
        CodePanel.highlight(runnerEl, "python");
      } else {
        runnerEl.classList.add("hidden");
      }
    } catch (e) {
      $("training-code-meta").textContent = `加载失败：${e.message || e}`;
    }
  },

  resolveActiveRunId(p, d) {
    const task = p?.current_task || {};
    const logs = p?.recent_logs || {};
    let id = task.experiment_id || logs.experiment_id || p?.active_run?.experiment_id || "";
    if (id) return id;
    const runs = d?.training_runs || [];
    for (const r of runs) {
      if (!["queued", "running"].includes(r.status)) continue;
      const params = this._parseParams(r.params_json);
      if (params.is_baseline || (r.runner_type && !r.directive_id)) {
        return r.experiment_id;
      }
    }
    for (const it of p?.baselines?.items || []) {
      if (it.experiment_id && ["queued", "running"].includes(it.status)) {
        return it.experiment_id;
      }
    }
    return "";
  },

  renderCurrentTask(p, d) {
    const task = p?.current_task || {};
    const logs = p?.recent_logs || {};
    const wf = d?.workflow_state || p?.workflow?.state;
    const baselining = wf === "baselining" || p?.baseline_running || d?.baseline_running;
    $("hist-task-label").textContent = task.label || "暂无进行中的任务";
    const pct = task.progress_pct;
    const bar = $("hist-task-bar");
    if (pct != null && pct !== "") {
      bar.style.width = `${Math.min(100, Number(pct))}%`;
    } else {
      bar.style.width = "0%";
    }
    const eta = this.formatEta(task.eta_at);
    const phaseHint =
      task.phase === "baselining"
        ? "基线实验进行中，上方清单会随刷新更新；日志见下方"
        : task.phase === "llm"
        ? "正在调用大模型（Manifest / Task Spec），请稍候…"
        : task.phase === "propose"
          ? "Proposer：生成搜索方向…"
          : task.phase === "modify"
            ? "Modifier：生成架构…"
            : task.phase === "execute"
              ? "Executor：排队训练…"
              : task.phase === "reflect"
                ? "Reflector：提炼经验…"
                : task.phase === "round_review"
                  ? "本轮搜索已完成，请在 Review 页审查并调整方向"
                  : task.phase === "training"
                  ? "训练子进程运行中（日志实时刷新）"
                  : "";
    $("hist-task-eta").textContent = [eta, phaseHint].filter(Boolean).join(" · ");

    const runId = this.resolveActiveRunId(p, d || {});
    const logHint = $("hist-baseline-log-hint");
    if (runId && runId !== this._activeRunId) {
      this._activeRunId = runId;
      this._trainLogOffset = 0;
      $("hist-recent-log").textContent = "";
    }
    if (!runId) {
      this._activeRunId = null;
      this.stopLogPoll();
      if (baselining) {
        $("hist-recent-log").textContent =
          "（尚无运行中的基线训练。若已启动，请稍候刷新；或到下方「训练运行与结果」表点击「日志」。）";
        if (logHint) {
          logHint.classList.remove("hidden");
          logHint.textContent = "会话摘要见页面底部「会话日志」；此处仅显示训练子进程 tqdm/进度。";
        }
      } else {
        $("hist-recent-log").textContent = "（暂无进行中的训练）";
        if (logHint) logHint.classList.add("hidden");
      }
    } else {
      if (logHint) logHint.classList.add("hidden");
      this.startLogPoll(runId);
      if (!this._trainLogOffset && logs.training) {
        $("hist-recent-log").textContent = logs.training;
        this._trainLogOffset = logs.training.length;
      }
    }
    this.updateTrainingCodeButtons(p, d || {});
    if (this.detailTab === "artifacts" && runId && runId !== this._trainingCodeLoadedFor) {
      this.loadTrainingCodeTab(runId);
    }
  },

  stopLogPoll() {
    LogStream.stop();
    if (this.logPollTimer) {
      clearInterval(this.logPollTimer);
      this.logPollTimer = null;
    }
  },

  startLogPoll(runId) {
    this.stopLogPoll();
    if (!this.detailId || !runId) return;
    this._trainLogOffset = UiStore.getLogOffset(this.detailId, runId);
    const onChunk = (data) => {
      if (data.log) {
        const el = $("hist-recent-log");
        el.textContent += data.log;
        this._trainLogOffset = data.offset || 0;
        UiStore.setLogOffset(this.detailId, runId, this._trainLogOffset);
        el.scrollTop = el.scrollHeight;
      }
      if (data.progress?.pct != null) {
        $("hist-task-bar").style.width = `${Math.min(100, data.progress.pct)}%`;
      }
      if (data.done) {
        this.stopLogPoll();
        this._activeRunId = null;
      }
    };
    if (
      LogStream.start(this.detailId, runId, onChunk) &&
      (this.detailTab === "overview" || this.detailTab === "logs")
    ) {
      return;
    }
    const poll = async () => {
      try {
        const data = await api(
          `/api/sessions/${this.detailId}/runs/${runId}/logs?offset=${this._trainLogOffset}`
        );
        if (data.log) {
          const el = $("hist-recent-log");
          el.textContent += data.log;
          this._trainLogOffset = data.offset || 0;
          el.scrollTop = el.scrollHeight;
        }
        if (data.progress?.pct != null) {
          $("hist-task-bar").style.width = `${Math.min(100, data.progress.pct)}%`;
          if (data.progress.message) {
            const base = $("hist-task-label").textContent.split(" · ")[0];
            $("hist-task-label").textContent = `${base} · ${data.progress.message}`;
          }
        }
        if (data.done) {
          this.stopLogPoll();
          this._activeRunId = null;
        }
      } catch {
        /* ignore poll errors */
      }
    };
    poll();
    this.logPollTimer = setInterval(poll, 1500);
  },

  renderLlmTraces(traces) {
    const box = $("hist-llm-traces");
    // AI Generated Start
    const strip = $("trace-summary-strip");
    if (strip) {
      const modules = new Set((traces || []).map((t) => t.module).filter(Boolean));
      strip.innerHTML = `
        <div><strong>${(traces || []).length}</strong><span>Total spans</span></div>
        <div><strong>${modules.size}</strong><span>Modules</span></div>
        <div><strong>${traces?.[0]?.ts ? escapeHtml(traces[0].ts) : "—"}</strong><span>Latest</span></div>`;
    }
    // AI Generated End
    if (!traces?.length) {
      box.innerHTML = '<p class="text-muted">尚无 LLM 记录。推进工作流、运行搜索或生成 Spec 后会自动记录。</p>';
      return;
    }
    box.innerHTML = traces
      .map((t, i) => {
        return `
        <details class="llm-trace-item" ${i < 2 ? "open" : ""}>
          <summary>
            <span class="llm-trace-module">${escapeHtml(t.module || "")}</span>
            <span class="llm-trace-label">${escapeHtml(t.label || "")}</span>
            <span class="llm-trace-ts text-muted">${escapeHtml(t.ts || "")}</span>
          </summary>
          <div class="llm-trace-body">
            <div class="llm-trace-block">
              <div class="llm-trace-heading">关键 Prompt</div>
              <pre class="llm-trace-pre">${escapeHtml(t.prompt_summary || "")}</pre>
            </div>
            <div class="llm-trace-block">
              <div class="llm-trace-heading">模型回复摘要</div>
              <pre class="llm-trace-pre">${escapeHtml(t.response_preview || "")}</pre>
            </div>
          </div>
        </details>`;
      })
      .join("");
  },

  applyChallengeReport(d) {
    const cr = d?.challenge_report;
    if (cr?.challenges?.length) {
      this._lastChallenges = {
        challenges: cr.challenges,
        auto_fixable: cr.auto_fixable,
        proposed_spec_delta: cr.proposed_spec_delta,
      };
    } else if (this._lastChallenges) {
      /* keep in-memory refresh */
    } else {
      this._lastChallenges = null;
    }
    if (this._lastChallenges) {
      this.renderChallenges(
        this._lastChallenges.challenges,
        this._lastChallenges.auto_fixable,
        this._lastChallenges.proposed_spec_delta
      );
    } else if (d?.workflow_state === "task_review") {
      $("hist-challenge-list").innerHTML =
        '<p class="text-muted">审查报告生成中或尚未落盘。可点击「刷新质疑」重新生成 M5b 报告。</p>';
    }
    this.renderReviewFromDetail(d);
  },

  renderReviewFromDetail(d) {
    if (!WorkflowUI.canReviewChat(d) && d?.workflow_state !== "task_review") return;
    const session = d?.review_session;
    if (session) {
      this._reviewSession = session;
      this.renderReviewChat(session.messages);
      this.renderReviewDraft(session.draft);
    } else {
      this.loadReviewSession();
    }
  },

  renderReviewChat(messages) {
    const box = $("hist-review-chat");
    if (!box) return;
    if (!messages?.length) {
      box.innerHTML = '<p class="text-muted">暂无对话。发送消息与审查助手讨论修改方案。</p>';
      return;
    }
    box.innerHTML = messages
      .map(
        (m) => `<div class="review-chat-msg review-chat-${escapeHtml(m.role || "assistant")}">
        <span class="review-chat-role">${m.role === "user" ? "你" : "审查助手"}</span>
        <div class="review-chat-body">${escapeHtml(m.content || "")}</div>
      </div>`
      )
      .join("");
    box.scrollTop = box.scrollHeight;
    ChatReviewDrawer.syncMessages();
  },

  renderReviewDraft(draft) {
    const pre = $("hist-review-draft");
    if (!pre) return;
    pre.textContent = draft && Object.keys(draft).length ? JSON.stringify(draft, null, 2) : "（尚无草案，请先对话）";
  },

  async loadReviewSession() {
    if (!this.detailId || !WorkflowUI.canReviewChat(this._lastDetail)) return;
    try {
      const res = await api(`/api/projects/${this.detailId}/review/session`);
      this._reviewSession = res.session;
      this.renderReviewChat(res.session?.messages);
      this.renderReviewDraft(res.session?.draft);
    } catch (e) {
      $("hist-review-chat").innerHTML = `<p class="text-muted">无法加载审查会话：${escapeHtml(e.message || String(e))}</p>`;
    }
  },

  async sendReviewChat() {
    if (!this.detailId || !WorkflowUI.canReviewChat(this._lastDetail)) {
      Toast.info("请等待训练结束后再进行审查对话");
      return;
    }
    const input = $("hist-review-input");
    const message = (input?.value || "").trim();
    if (!message) return;
    const btn = $("btn-review-send");
    if (btn) btn.disabled = true;
    try {
      const res = await api(`/api/projects/${this.detailId}/review/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message }),
      });
      if (input) input.value = "";
      this._reviewSession = { ...(this._reviewSession || {}), draft: res.draft, messages: res.messages };
      this.renderReviewChat(res.messages);
      this.renderReviewDraft(res.draft);
    } catch (e) {
      Toast.error(e.message || String(e));
    } finally {
      if (btn) btn.disabled = false;
    }
  },

  async applyReviewDraft() {
    if (!this.detailId || !WorkflowUI.canReviewChat(this._lastDetail)) {
      Toast.info("请等待训练结束后再应用草案");
      return;
    }
    try {
      const res = await api(`/api/projects/${this.detailId}/review/apply-draft`, { method: "POST" });
      Toast.success("已应用修改草案到 Task Spec / 下一轮搜索指引");
      if (res.applied?.task_spec) {
        this._taskSpecLoaded = false;
      }
      await this.loadDetail(this.detailId, true);
    } catch (e) {
      Toast.error(e.message || String(e));
    }
  },

  renderChallenges(challenges, autoFixable, delta) {
    const box = $("hist-challenge-list");
    if (!challenges?.length) {
      box.innerHTML =
        '<p class="text-muted">暂无质疑项。进入审查阶段后，可点击「刷新质疑」生成 M5b 报告。</p>';
      return;
    }
    const fixHint = autoFixable
      ? '<p class="hint auto-fix-hint">系统检测到部分问题可自动修复 Spec。</p>'
      : "";
    const deltaBlock =
      delta && Object.keys(delta).length
        ? `<pre class="llm-trace-pre">${escapeHtml(JSON.stringify(delta, null, 2))}</pre>`
        : "";
    box.innerHTML = `${fixHint}<ul class="challenge-list">${challenges
      .map(
        (c) => `
      <li>
        <span class="sev-${escapeHtml(c.severity || "medium")}">[${escapeHtml(c.severity || "medium")}]</span>
        <strong>${escapeHtml(c.description || "")}</strong>
        ${c.suggestion ? `<p class="challenge-suggestion">${escapeHtml(c.suggestion)}</p>` : ""}
      </li>`
      )
      .join("")}</ul>${deltaBlock ? `<div class="llm-trace-block"><div class="llm-trace-heading">建议 Spec 变更</div>${deltaBlock}</div>` : ""}`;
  },

  renderSummary(d) {
    const box = $("hist-summary-body");
    const p = d?.progress || {};
    const search = p.search || {};
    const exps = p.experiments || {};
    const wf = d?.workflow_state;
    const terminal = WorkflowUI.isTerminal(d);
    if (!terminal) {
      box.innerHTML =
        '<p class="text-muted">实验尚未结束。终态为「已完成」或「已暂停」后，此处将展示总结。</p>';
      return;
    }
    const total = exps.total ?? (d.training_runs || []).length ?? 0;
    const best = search.best_primary_score;
    const bestId = search.best_experiment_id || "—";
    const used = search.budget_used ?? 0;
    const budget = search.budget_total ?? 0;
    const wfLabel = WF_LABELS[wf] || wf;
    box.innerHTML = `
      <div class="summary-grid">
        <div class="summary-stat">
          <span class="summary-label">终态</span>
          <strong>${escapeHtml(wfLabel)}</strong>
        </div>
        <div class="summary-stat">
          <span class="summary-label">实验总数</span>
          <strong>${total}</strong>
        </div>
        <div class="summary-stat">
          <span class="summary-label">搜索预算</span>
          <strong>${used} / ${budget}</strong>
        </div>
        <div class="summary-stat">
          <span class="summary-label">最优 primary_score</span>
          <strong>${best != null ? Number(best).toFixed(4) : "暂无"}</strong>
        </div>
        <div class="summary-stat">
          <span class="summary-label">最优实验 ID</span>
          <code>${escapeHtml(String(bestId))}</code>
        </div>
      </div>
      <p class="summary-text">共完成 ${total} 次训练实验，搜索预算消耗 ${used}/${budget}，最优得分 ${
        best != null ? Number(best).toFixed(4) : "暂无"
      }，终态为「${escapeHtml(wfLabel)}」。</p>`;
    DeployWizard.render($("deploy-wizard-host"), d);
  },

  renderBaselinePanel(d) {
    const p = d?.progress || {};
    const wf = d?.workflow_state || p?.workflow?.state;
    const bl = p?.baselines || d?.baselines || {};
    const items = bl.items || [];
    const panel = $("hist-baseline-panel");
    if (!panel) return;
    const show =
      wf === "baselining" ||
      p?.baseline_running ||
      d?.baseline_running ||
      (items.length > 0 && (bl.done || 0) < (bl.total || items.length));
    if (!show || !items.length) {
      panel.classList.add("hidden");
      return;
    }
    panel.classList.remove("hidden");
    const running = p?.baseline_running || d?.baseline_running;
    $("hist-baseline-summary").textContent = `Manifest 基线：已完成 ${bl.done ?? 0} / ${bl.total ?? items.length} 条${
      running ? " · 后台运行中" : ""
    }`;
    const summaryEl = $("hist-baseline-summary");
    if (summaryEl && !summaryEl.dataset.bound) {
      summaryEl.dataset.bound = "1";
      summaryEl.classList.add("link-btn");
      summaryEl.title = "点击查看 Initial Search Manifest";
      summaryEl.addEventListener("click", () => {
        if (!this.detailId) return;
        Router.goSession(this.detailId, "artifacts", "manifest");
      });
    }
    const stLabel = (st) => STATUS_LABELS[st] || (st === "pending" ? "待运行" : st || "—");
    const ul = $("hist-baseline-items");
    ul.innerHTML = items
      .map((it) => {
        let cls = "";
        if (it.done) cls = "done";
        else if (it.status === "running" || it.status === "queued") cls = "running";
        const logBtn = it.experiment_id
          ? `<button type="button" class="link-btn baseline-log-btn" data-baseline-eid="${escapeHtml(it.experiment_id)}">看日志</button>`
          : "";
        return `<li class="${cls}"><span>${escapeHtml(it.name || "baseline")}</span> <span class="baseline-st">${escapeHtml(stLabel(it.status))}</span> ${logBtn}</li>`;
      })
      .join("");
    ul.querySelectorAll(".baseline-log-btn").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const eid = btn.dataset.baselineEid;
        this._trainLogOffset = 0;
        this._activeRunId = eid;
        $("hist-recent-log").textContent = "";
        // AI Generated Start
        Router.goSession(this.detailId, "logs");
        // AI Generated End
        this.startLogPoll(eid);
        const card = $("hist-baseline-panel");
        if (card) card.scrollIntoView({ behavior: "smooth", block: "nearest" });
      });
    });
    const activeEid = this.resolveActiveRunId(p, d || {});
    const logTabActive = this.detailTab === "overview" || this.detailTab === "logs";
    if (activeEid && logTabActive && !this.logPollTimer) {
      if (activeEid !== this._activeRunId) {
        this._trainLogOffset = 0;
        $("hist-recent-log").textContent = "";
      }
      this._activeRunId = activeEid;
      this.startLogPoll(activeEid);
    } else if (!logTabActive) {
      this.stopLogPoll();
    }
  },

  renderPhaseStepper(d) {
    const box = $("phase-stepper");
    if (!box) return;
    const pending = d?.pending_task || d?.progress?.pending_task || d?.ui_state?.pending_task;
    const phases = ["propose", "modify", "execute", "training", "reflect"];
    const active = pending?.phase;
    const activeIdx = phases.indexOf(active);
    const parts = [];
    phases.forEach((p, i) => {
      let cls = "phase-step";
      if (activeIdx >= 0) {
        if (i < activeIdx) cls += " done";
        else if (i === activeIdx) cls += " active";
      }
      parts.push(`<span class="${cls}">${LOOP_PHASE_LABELS[p] || p}</span>`);
      if (i < phases.length - 1) parts.push('<span class="phase-step-arrow">→</span>');
    });
    box.innerHTML = parts.join("");
  },

  renderRunCommandBar(d) {
    const p = d?.progress || {};
    const wf = d?.workflow_state || p?.workflow?.state;
    const search = p?.search || {};
    const used = search.budget_used ?? 0;
    const total = search.budget_total ?? 50;
    const pct = total ? Math.min(100, Math.round((used / total) * 100)) : 0;
    $("rcb-wf-badge").textContent = WF_LABELS[wf] || wf || "—";
    $("rcb-budget-fill").style.width = `${pct}%`;
    $("rcb-budget-text").textContent = `${used} / ${total}`;
    const active = p?.experiments?.active ?? 0;
    $("rcb-active-count").textContent = `活跃训练 ${active}`;
    this.renderPhaseStepper(d);
    const wfState = d?.workflow_state || p?.workflow?.state;
    const bl = p?.baselines || d?.baselines || {};
    if (wfState === "baselining" || p?.baseline_running || d?.baseline_running) {
      $("rcb-round-summary").textContent = `基线实验 ${bl.done ?? 0}/${bl.total ?? 0} · ${
        active > 0 ? `${active} 个训练进行中` : "等待训练启动"
      }`;
      return;
    }
    const rounds = d?.search_rounds || [];
    const last = rounds.length ? rounds[rounds.length - 1] : null;
    const brief =
      last?.proposal_brief ||
      last?.round_summary ||
      d?.last_round_brief ||
      (active > 0 ? "训练子进程运行中…" : "");
    const roundLine = last
      ? `第 ${last.round_id ?? last.round} 轮${brief ? ` · ${brief}` : ""}`
      : brief || "尚无搜索轮次";
    $("rcb-round-summary").textContent = roundLine;
    this.updateTrainingCodeButtons(p, d);
  },

  renderTrainingBanner(d) {
    const el = $("hist-training-banner");
    if (!el) return;
    const active = d?.progress?.experiments?.active ?? 0;
    const pending = d?.pending_task || d?.progress?.pending_task;
    const mode = this.detailId ? RunController.getMode(this.detailId) : "idle";
    if (active > 0 && !pending && mode === "idle") {
      el.classList.remove("hidden");
      el.textContent = `仍有 ${active} 个训练在运行（已停止 Agent 调度，可刷新查看进度）`;
    } else {
      el.classList.add("hidden");
    }
  },

  renderProposalBrief(d) {
    const el = $("hist-proposal-brief");
    if (!el) return;
    const rounds = d?.search_rounds || [];
    const last = rounds.length ? rounds[rounds.length - 1] : null;
    const brief =
      d?.last_round_brief ||
      last?.proposal_brief ||
      last?.round_summary ||
      (d?.ui_state?.pending_task?.label && d?.pending_task ? "" : "");
    if (brief) {
      el.textContent = `本轮方向：${brief}`;
      el.classList.remove("hidden");
    } else {
      el.classList.add("hidden");
    }
  },

  renderMogGraph(d) {
    const host = $("hist-mog-graph");
    if (!host) return;
    const g = d?.experiment_graph;
    if (!g?.nodes?.length) {
      host.innerHTML = '<p class="text-muted">尚无实验节点。完成基线或内层搜索后显示谱系。</p>';
      return;
    }
    const roundNodes = g.nodes.filter((n) => n.kind === "round");
    const expNodes = g.nodes.filter((n) => n.kind !== "round");
    const edges = g.edges || [];
    const children = {};
    edges.forEach((e) => {
      if (!children[e.from]) children[e.from] = [];
      children[e.from].push(e);
    });
    let html = "";
    roundNodes.forEach((rn) => {
      html += `<div class="mog-node round">R${String(rn.label || rn.id).replace(/^R/, "")} — ${escapeHtml(rn.proposal_brief || "")}</div>`;
      (children[rn.id] || []).forEach((e) => {
        const child = expNodes.find((n) => n.id === e.to);
        if (!child) return;
        const score =
          child.primary_score != null ? Number(child.primary_score).toFixed(4) : "—";
        html += `<div class="mog-edge">└ ${escapeHtml(child.label)} · ${child.status || "—"} · ${score}</div>`;
      });
    });
    const orphan = expNodes.filter(
      (n) => !edges.some((e) => e.to === n.id && g.nodes.some((x) => x.id === e.from && x.kind === "round"))
    );
    if (orphan.length) {
      html += `<div class="mog-node round">基线 / 其它</div>`;
      orphan.slice(0, 12).forEach((n) => {
        html += `<div class="mog-edge">└ ${escapeHtml(n.label)} · ${n.status || "—"}</div>`;
      });
    }
    host.innerHTML = html || '<p class="text-muted">（空图）</p>';
  },

  renderSearchTab(d) {
    const runs = SearchRounds.assignRuns(d.training_runs || [], this.detailId, d.activity_log);
    ExperimentTable.setRows(d.training_runs || [], this.detailId, d.activity_log);
    const roundSel = $("exp-round-filter");
    if (roundSel) {
      const rounds = [...new Set(runs.map((r) => r.search_round))].sort((a, b) => a - b);
      const cur = roundSel.value;
      roundSel.innerHTML =
        '<option value="all">全部轮次</option>' +
        rounds.map((r) => `<option value="${r}">${r === 0 ? "基线" : `第 ${r} 轮`}</option>`).join("");
      if ([...roundSel.options].some((o) => o.value === cur)) roundSel.value = cur;
    }
    MetricChart.render(runs, { caption: "多实验 primary_score 对比（勾选表格行）" });
    const byStatus = d.progress?.experiments?.by_status || {};
    Charts.renderBarChart(
      $("chart-status-bar"),
      Object.entries(byStatus).map(([k, v]) => ({
        label: STATUS_LABELS[k] || k,
        value: Number(v),
        kind: k === "succeeded" ? "ok" : k.startsWith("failed") ? "fail" : "running",
      }))
    );
    this.renderMogGraph(d);
    const timeline = SearchRounds.timeline(
      this.detailId,
      d.training_runs,
      d.search_rounds
    );
    const tlBox = $("hist-search-timeline");
    if (!timeline.length) {
      tlBox.innerHTML =
        '<p class="text-muted">尚无搜索轮次。在「搜索中」阶段点击「运行内层搜索」，每成功一次记为一轮。</p>';
    } else {
      tlBox.innerHTML = timeline
        .map((r) => {
          const ids = (r.experiment_ids || []).slice(0, 6);
          const more = (r.experiment_ids || []).length - ids.length;
          const brief = r.proposal_brief || r.round_summary || r.action || "内层搜索";
          return `
        <details class="round-node" open>
          <summary>
            <span class="round-badge">第 ${r.round} 轮</span>
            <span class="text-muted">${escapeHtml(r.at || "")}</span>
            <span>${(r.experiment_ids || []).length} 条实验</span>
          </summary>
          <div class="round-body">
            <p class="round-brief">${escapeHtml(brief)}</p>
            <p class="text-muted">${escapeHtml(r.action || "内层搜索")}</p>
            <div class="round-ids">${ids.map((id) => `<code>${escapeHtml(String(id).slice(0, 10))}…</code>`).join(" ")}${
              more > 0 ? ` <span class="text-muted">+${more}</span>` : ""
            }</div>
            <div class="round-chart" id="round-chart-${r.round}"></div>
          </div>
        </details>`;
        })
        .join("");
      timeline.forEach((r) => {
        const roundRuns = runs.filter((x) => x.search_round === r.round);
        Charts.renderRoundBars($(`round-chart-${r.round}`), roundRuns);
      });
    }
    const tbody = $("hist-runs-round-tbody");
    tbody.innerHTML = "";
    if (!runs.length) {
      tbody.innerHTML = '<tr><td colspan="5" class="empty-hint">尚无训练运行</td></tr>';
    } else {
      runs.forEach((r) => {
        const tr = document.createElement("tr");
        const st = r.status || "—";
        const score = formatRunScore(r);
        tr.innerHTML = `
          <td>${r.search_round === 0 ? "基线" : `第 ${r.search_round} 轮`}</td>
          <td><code>${String(r.experiment_id || "").slice(0, 8)}…</code></td>
          <td>${r.runner_type || "—"}</td>
          <td><span class="act-status ${st}">${STATUS_LABELS[st] || st}</span></td>
          <td>${score}</td>`;
        tbody.appendChild(tr);
      });
    }
  },

  renderRunsTable(sessionId, runs) {
    if (!runs?.length) {
      ExperimentTable.setRows([], sessionId, this._lastActivityLog);
      return;
    }
    ExperimentTable.setRows(runs, sessionId, this._lastActivityLog);
  },

  // AI Generated Start
  renderAgentWorkbench(d) {
    const progress = d?.progress || {};
    const search = progress.search || {};
    const wfState = d?.workflow_state || progress.workflow?.state || "init";
    const used = search.budget_used ?? d?.budget_used ?? 0;
    const total = search.budget_total ?? d?.budget_total ?? 0;
    const score = search.best_primary_score ?? d?.best_primary_score;
    const rail = $("mission-rail-body");
    if (rail) {
      rail.innerHTML = `
        <div class="rail-run-title">${escapeHtml(d?.display_name || d?.session_id || "Run")}</div>
        <dl class="rail-meta">
          <div><dt>State</dt><dd>${escapeHtml(WF_LABELS?.[wfState] || wfState)}</dd></div>
          <div><dt>Budget</dt><dd>${escapeHtml(String(used))} / ${escapeHtml(String(total))}</dd></div>
          <div><dt>Best</dt><dd>${score != null ? Number(score).toFixed(4) : "—"}</dd></div>
        </dl>
        <div class="rail-progress"><span style="width:${total ? Math.min(100, Math.round((used / total) * 100)) : 0}%"></span></div>
        <p class="text-muted">${escapeHtml(d?.last_round_brief || "等待下一次 Agent Loop 事件。")}</p>`;
    }

    const current = progress.workflow?.current_index ?? 0;
    const nodes = [
      ["task_spec", "Task Spec"],
      ["manifest", "Manifest"],
      ["proposer", "Proposer"],
      ["modifier", "Modifier"],
      ["executor", "Executor"],
      ["training", "Training"],
      ["reflector", "Reflector"],
      ["review", "Review"],
      ["final_eval", "Final Eval"],
    ];
    const map = $("agent-map-canvas");
    if (map) {
      map.innerHTML = nodes
        .map(([key, label], idx) => {
          const cls =
            wfState === "task_review" && key === "review"
              ? "needs-review"
              : String(wfState).includes("fail") && idx >= current
              ? "failed"
              : idx < current
              ? "succeeded"
              : idx === current
              ? "running"
              : "idle";
          return `<button type="button" class="agent-node ${cls}" data-node="${key}">
            <span class="agent-node-pulse"></span>
            <strong>${label}</strong>
            <small>${cls.replace("-", " ")}</small>
          </button>`;
        })
        .join("");
    }

    this.renderActionDock(d);
  },

  renderActionDock(d) {
    const host = $("action-dock-body");
    if (!host) return;
    // AI Generated Start
    const snapPrimary = d?.actions?.primary || d?.snapshot?.actions?.primary;
    if (snapPrimary) {
      const target = snapPrimary.target_tab || "overview";
      host.innerHTML = `
        <div class="dock-primary">
          <span class="status-dot ${snapPrimary.enabled ? "running" : "review"}"></span>
          <div>
            <strong>${escapeHtml(snapPrimary.label || "等待操作")}</strong>
            <p>${escapeHtml(d?.snapshot?.mission?.state || d?.workflow_state || "")}</p>
          </div>
        </div>
        <button type="button" class="btn btn-primary btn-sm dock-action" ${snapPrimary.enabled ? "" : "disabled"} data-target="${escapeHtml(target)}">${escapeHtml(snapPrimary.label || "等待操作")}</button>
        <button type="button" class="btn btn-secondary btn-sm dock-action" data-target="artifacts">View Code</button>
        <button type="button" class="btn btn-ghost btn-sm dock-action" data-target="traces">Open Trace</button>`;
      host.querySelectorAll(".dock-action").forEach((btn) => {
        btn.addEventListener("click", () => {
          const tab = btn.dataset.target;
          if (tab === "artifacts") Router.goSession(this.detailId, "artifacts", "training-code");
          else Router.goSession(this.detailId, tab);
        });
      });
      return;
    }
    // AI Generated End
    const wfState = d?.workflow_state || d?.progress?.workflow?.state || "init";
    const isReview = wfState === "task_review" || d?.pending_task?.type === "round_review";
    const isFailed = String(wfState).includes("fail");
    const primary = isReview ? "Apply Draft & Resume" : isFailed ? "Open Recovery Logs" : "Continue Search";
    const target = isReview ? "review" : isFailed ? "logs" : "experiments";
    host.innerHTML = `
      <div class="dock-primary">
        <span class="status-dot ${isReview ? "review" : isFailed ? "failed" : "running"}"></span>
        <div>
          <strong>${escapeHtml(primary)}</strong>
          <p>${escapeHtml(WF_LABELS?.[wfState] || wfState)}</p>
        </div>
      </div>
      ${isFailed ? `<div class="recovery-card">Recovery Card：检查日志、模型代码与 Manifest / Task Spec 维度。</div>` : ""}
      <button type="button" class="btn btn-primary btn-sm dock-action" data-target="${target}">${escapeHtml(primary)}</button>
      <button type="button" class="btn btn-secondary btn-sm dock-action" data-target="artifacts">View Code</button>
      <button type="button" class="btn btn-ghost btn-sm dock-action" data-target="traces">Open Trace</button>`;
    host.querySelectorAll(".dock-action").forEach((btn) => {
      btn.addEventListener("click", () => {
        const tab = btn.dataset.target;
        if (tab === "artifacts") Router.goSession(this.detailId, "artifacts", "training-code");
        else Router.goSession(this.detailId, tab);
      });
    });
  },

  renderFailureDiagnostics(runs) {
    const host = $("exp-failure-diagnostics");
    if (!host) return;
    const failed = (runs || []).filter((r) => String(r.status || "").toLowerCase().includes("fail"));
    if (!failed.length) {
      host.innerHTML = `<div class="attention-empty">暂无失败聚合。</div>`;
      return;
    }
    const groups = new Map();
    failed.forEach((r) => {
      const msg = String(r.error || r.error_message || r.last_error || r.status_detail || "training failure");
      const sig = msg.split("\n")[0].slice(0, 72) || "training failure";
      groups.set(sig, (groups.get(sig) || 0) + 1);
    });
    host.innerHTML = `<h3>Failure Diagnosis</h3>${[...groups.entries()]
      .slice(0, 4)
      .map(([sig, count]) => `<div class="failure-row"><strong>${count}x</strong><span>${escapeHtml(sig)}</span></div>`)
      .join("")}
      <button type="button" class="btn btn-ghost btn-sm" onclick="Router.goSession('${escapeHtml(this.detailId)}','logs')">Open Logs</button>`;
  },
  // AI Generated End

  togglePoll() {
    if (this.pollTimer) {
      clearInterval(this.pollTimer);
      this.pollTimer = null;
    }
    if ($("hist-poll").checked && this.detailId) {
      this.pollTimer = setInterval(() => this.loadDetail(this.detailId, true), 3000);
    }
  },

  async loadList() {
    const data = await api("/api/sessions");
    this._lastList = data;
    this.renderList(data);
    if (Router.sessionId) {
      this.showDetail(Router.sessionId);
    } else {
      this.showListOnly();
    }
  },

  showListOnly() {
    $("history-list-view").classList.remove("hidden");
    $("history-detail-view").classList.add("hidden");
    // AI Generated Start
    const previousDetailId = this.detailId;
    if (previousDetailId) RunStore.reset(previousDetailId);
    // AI Generated End
    this.detailId = null;
    if (this.pollTimer) clearInterval(this.pollTimer);
    this.resetDetailCache();
  },

  showDetail(sessionId) {
    if (this.detailId && this.detailId !== sessionId) {
      RunController.stopJobPoll(this.detailId);
    }
    if (this.detailId !== sessionId) {
      this.resetDetailCache();
    }
    this.detailId = sessionId;
    // AI Generated Start
    RunStore.setRoute(sessionId, Router.tab || "overview", Router.artifactSub);
    // AI Generated End
    $("history-list-view").classList.add("hidden");
    $("history-detail-view").classList.remove("hidden");
    this.switchTab(Router.tab || "overview", Router.artifactSub);
    this.loadDetail(sessionId);
    this.togglePoll();
  },

  renderList(data) {
    if (!data) return;
    const items = this.listTab === "active" ? data.active || [] : data.completed || [];
    const ul = $("hist-session-list");
    ul.innerHTML = "";
    $("hist-count-active").textContent = (data.active || []).length;
    $("hist-count-done").textContent = (data.completed || []).length;
    if (!items.length) {
      ul.innerHTML = `<li class="session-card empty-hint">暂无${this.listTab === "active" ? "进行中" : "已完成"}的实验</li>`;
      return;
    }
    items.forEach((s) => {
      const li = document.createElement("li");
      const running =
        (s.experiments_active || 0) > 0 || s.pending_task || s.baseline_running;
      li.className = `session-card${running ? " is-running" : ""}`;
      const score = s.best_primary_score != null ? Number(s.best_primary_score).toFixed(4) : "—";
      const src = SOURCE_LABELS[s.source] || s.source || "";
      const task = s.current_task || {};
      const pct = task.progress_pct != null ? task.progress_pct : 0;
      const bl = s.baselines;
      const blHint =
        s.workflow_state === "baselining" && bl?.total
          ? `<span class="session-task-hint">基线 ${bl.done}/${bl.total}</span>`
          : "";
      const pendingHint =
        !blHint && s.pending_task?.label
          ? `<span class="session-task-hint">${escapeHtml(s.pending_task.label)}</span>`
          : "";
      const briefHint =
        !pendingHint && s.last_round_brief
          ? `<span class="session-task-hint">${escapeHtml(String(s.last_round_brief).slice(0, 48))}…</span>`
          : "";
      const taskHint = !pendingHint && task.label ? `<span class="session-task-hint">${escapeHtml(task.label)}</span>` : "";
      const miniBar =
        pct > 0 ? `<div class="session-mini-bar"><div style="width:${pct}%"></div></div>` : "";
      li.innerHTML = `
        <div class="session-card-head">
          <strong>${running ? '<span class="session-pulse" aria-hidden="true"></span>' : ""}${escapeHtml(s.display_name || s.session_id)}</strong>
          <span class="badge ${s.category === "completed" ? "ok" : ""}">${WF_LABELS[s.workflow_state] || s.workflow_state}</span>
        </div>
        <div class="session-card-meta">
          ${src ? `<span>${escapeHtml(src)}</span>` : ""}
          ${blHint}
          ${pendingHint}
          ${briefHint}
          ${taskHint}
          <span>训练 ${s.experiments_total} · 进行中 ${s.experiments_active}</span>
          <span>预算 ${s.budget_used}/${s.budget_total}</span>
          <span>最优 ${score}</span>
        </div>
        ${miniBar}`;
      li.addEventListener("click", () => Router.goSession(s.session_id, "overview"));
      ul.appendChild(li);
    });
  },

  async loadDetail(sessionId, silent = false) {
    if (!sessionId) return;
    try {
      // AI Generated Start
      const d = await RunStore.fetch(sessionId);
      // AI Generated End
      this._lastDetail = d;
      $("hist-detail-title").textContent = d.display_name || sessionId;
      const src = SOURCE_LABELS[d.source] || d.source || "";
      $("hist-detail-sub").textContent = [src, WF_LABELS[d.workflow_state] || d.workflow_state, sessionId]
        .filter(Boolean)
        .join(" · ");

      const p = d.progress || {};
      d.pending_task = d.pending_task || p.pending_task || d.ui_state?.pending_task;
      if (!d.pending_task) {
        TaskState.clear(sessionId);
      }
      d.workflow_state = d.workflow_state || p?.workflow?.state;

      const wf = p.workflow || {};
      StageTimeline.render($("stage-timeline-host"), d);
      this.renderAgentWorkbench(d);
      // AI Generated Start
      RunWorkbenchView.render(d);
      // AI Generated End
      const pipe = $("hist-pipeline");
      pipe.innerHTML = "";
      (wf.pipeline || []).forEach((step, i) => {
        const el = document.createElement("span");
        el.className = "wf-step";
        el.textContent = step.label;
        if (i < (wf.current_index ?? 0)) el.classList.add("done");
        if (i === wf.current_index) el.classList.add("current");
        pipe.appendChild(el);
      });

      this.renderBaselinePanel(d);
      this.renderCurrentTask(p, d);
      this.renderRunCommandBar(d);
      this.renderTrainingBanner(d);
      this.renderProposalBrief(d);
      this.renderLlmTraces(d.llm_traces || []);

      const search = p.search || {};
      const used = search.budget_used ?? 0;
      const total = search.budget_total ?? 50;
      const pct = total ? Math.min(100, Math.round((used / total) * 100)) : 0;
      $("hist-budget-bar").style.width = `${pct}%`;
      $("hist-budget-text").textContent = `${used} / ${total}`;

      const chips = $("hist-status-chips");
      chips.innerHTML = "";
      Object.entries(p.experiments?.by_status || {}).forEach(([k, v]) => {
        const c = document.createElement("span");
        c.className = `chip ${k === "succeeded" ? "ok" : k === "running" || k === "queued" ? "running" : k.startsWith("failed") ? "fail" : ""}`;
        c.textContent = `${STATUS_LABELS[k] || k}: ${v}`;
        chips.appendChild(c);
      });

      const bestHint =
        search.best_primary_score != null
          ? `${Number(search.best_primary_score).toFixed(4)}（负成本，越接近 0 越好）`
          : "暂无";
      $("hist-best").textContent = bestHint;

      this._lastActivityLog = d.activity_log || "";
      $("hist-activity-log").textContent = this._lastActivityLog || "（暂无日志）";

      this.renderRunsTable(sessionId, d.training_runs || []);
      this.renderFailureDiagnostics(d.training_runs || []);

      this.applyChallengeReport(d);
      /* Review 入口：Overview 横幅 + Review Tab，不再强制跳转 */

      RunController.reconcile(this.detailId, d);
      this.syncActionButtons(d);
      const wfState = d.workflow_state || p?.workflow?.state;
      if (wfState === "baselining" || p?.baseline_running || d?.baseline_running) {
        $("hist-poll").checked = true;
        this.togglePoll();
      }
      if (this.detailTab === "experiments") this.renderSearchTab(d);
      if (this.detailTab === "artifacts" && this._artifactSub === "summary") this.renderSummary(d);
    } catch (e) {
      if (!silent) Toast.error(e.message || String(e));
    }
  },

  async loadTaskSpec() {
    if (!this.detailId) return;
    const el = $("hist-task-spec");
    try {
      const spec = await api(`/api/projects/${this.detailId}/task_spec`);
      this._taskSpecText = JSON.stringify(spec, null, 2);
      el.textContent = this._taskSpecText;
      this._taskSpecLoaded = true;
    } catch (e) {
      el.textContent = `无法加载 Task Spec：${e.message || e}`;
    }
  },

  exportActivityLog() {
    if (!this.detailId) return;
    downloadText(`${this.detailId}-activity.log`, this._lastActivityLog || "（空）");
  },

  async runAction(taskType, apiPath, localLabel) {
    if (!this.detailId) return null;
    this.syncActionButtons({
      workflow_state: this._lastDetail?.workflow_state,
      pending_task: { label: localLabel },
    });
    try {
      const res = await RunController.post(this.detailId, taskType, apiPath, localLabel, {
        onSuccess: async (data) => {
          // AI Generated Start
          const actionResult = data?.action_result;
          if (actionResult?.visible_message) {
            Toast.info(actionResult.visible_message);
          }
          if (data?.job_id) {
            RunController.enterBackground(this.detailId, data.job_id, actionResult?.visible_message || localLabel);
          }
          // AI Generated End
          if (taskType === "advance") {
            const bl = data?.baselines;
            if (data?.baseline_running || (bl && bl.done < bl.total)) {
              Toast.info(`基线实验已启动（${bl?.done ?? 0}/${bl?.total ?? "?"}），请保持自动刷新`);
            } else if (data?.state && data?.previous && data.state !== data.previous) {
              Toast.success(`工作流：${WF_LABELS[data.previous] || data.previous} → ${WF_LABELS[data.state] || data.state}`);
            } else {
              Toast.success("工作流已推进");
            }
          }
          if (taskType === "run_search" && data?.loop) {
            const loop = data.loop;
            SearchRounds.add(this.detailId, {
              round_id: loop.round_id,
              directive_id: loop.directive_id,
              action: loop.action,
              experiment_ids: loop.experiment_ids || [],
              proposal_brief: loop.proposal_brief,
            });
          }
          if (taskType !== "advance" && !actionResult?.visible_message && !data?.job_id) Toast.success(localLabel + " 完成");
          await this.loadDetail(this.detailId);
          await this.loadList();
        },
      });
      return res;
    } catch (e) {
      Toast.error(e.message || String(e));
      await this.loadDetail(this.detailId, true);
      return null;
    }
  },

  async advance() {
    await this.runAction("advance", `/api/projects/${this.detailId}/advance`, "推进工作流");
  },

  async runSearch() {
    await this.runAction("run_search", `/api/projects/${this.detailId}/run-search`, "运行内层搜索（1 轮）");
  },

  async finishSearch() {
    if (!this.detailId) return;
    if (!confirm("结束内层搜索并进入终评？将用当前最优实验注册模型并标记实验完成。")) return;
    try {
      const res = await api(`/api/projects/${this.detailId}/finish-search`, { method: "POST" });
      RunController._setMode(this.detailId, "idle", { taskType: null, jobId: null, label: "" });
      TaskState.clear(this.detailId);
      if (res?.state && res?.previous) {
        Toast.success(`工作流：${WF_LABELS[res.previous] || res.previous} → ${WF_LABELS[res.state] || res.state}`);
      } else {
        Toast.success("已结束内层搜索");
      }
      await this.loadDetail(this.detailId);
      await this.loadList();
    } catch (e) {
      Toast.error(e.message || String(e));
    }
  },

  async stopTask() {
    if (!this.detailId) return;
    await RunController.cancel(this.detailId);
  },

  async runAutoSearch() {
    if (!this.detailId || RunController.isBusy(this.detailId)) {
      Toast.info("已有任务进行中");
      return;
    }
    const rounds = prompt("自动搜索轮数（1–20）", "5");
    if (rounds == null) return;
    const n = Math.max(1, Math.min(20, parseInt(rounds, 10) || 5));
    const label = `自动搜索（${n} 轮）`;
    const ac = await RunController.beginSubmit(this.detailId, "auto_search", label);
    if (!ac) return;
    this.syncActionButtons({
      workflow_state: this._lastDetail?.workflow_state,
      pending_task: { label },
    });
    try {
      const res = await api(`/api/projects/${this.detailId}/agent-loop/run?max_rounds=${n}`, {
        method: "POST",
        signal: ac.signal,
      });
      if (res.job_id) {
        RunController.enterBackground(this.detailId, res.job_id, label);
        Toast.info("后台自动搜索已启动");
        await this.loadDetail(this.detailId, true);
        await this.loadList();
      } else {
        RunController.endSubmit(this.detailId, true);
        await this.loadDetail(this.detailId);
      }
    } catch (e) {
      RunController.endSubmit(this.detailId, false);
      if (e.name !== "AbortError") Toast.error(e.message || String(e));
      await this.loadDetail(this.detailId, true);
    }
  },

  async loadManifestTab() {
    if (!this.detailId) return;
    const manEl = $("hist-manifest");
    const dirEl = $("hist-directive-latest");
    try {
      let payload = this._lastDetail?.manifest;
      if (!payload) {
        const man = await api(`/api/projects/${this.detailId}/manifest`);
        payload = man.manifest;
        if (this._lastDetail) this._lastDetail.manifest = payload;
      }
      manEl.textContent = JSON.stringify(payload, null, 2);
    } catch (e) {
      const hint =
        this._lastDetail?.workflow_state === "baselining"
          ? "（尚无 Manifest，请在控制台点击「推进一步」生成后再查看）"
          : "";
      manEl.textContent = `Manifest 不可用：${e.message || e}${hint}`;
    }
    try {
      const dir = await api(`/api/projects/${this.detailId}/directives/latest`);
      dirEl.textContent = JSON.stringify(dir.directive, null, 2);
    } catch (e) {
      dirEl.textContent = `尚无 SearchDirective：${e.message || e}`;
    }
    this._manifestLoaded = true;
  },

  async fetchChallenge() {
    if (!this.detailId) return;
    if (!WorkflowUI.canReviewChat(this._lastDetail)) {
      Toast.info("请等待训练结束后再刷新质疑");
      return;
    }
    try {
      const res = await RunController.post(
        this.detailId,
        "challenge",
        `/api/projects/${this.detailId}/challenge`,
        "刷新质疑"
      );
      if (!res) return;
      this._lastChallenges = res;
      this.renderChallenges(res.challenges, res.auto_fixable, res.proposed_spec_delta);
      // AI Generated Start
      Router.goSession(this.detailId, "review");
      // AI Generated End
      await this.loadDetail(this.detailId, true);
    } catch (e) {
      Toast.error(e.message || String(e));
    }
  },

  async continueSearchAfterReview() {
    if (!this.detailId) return;
    if (!WorkflowUI.roundReviewWaiting(this._lastDetail)) {
      Toast.info("当前没有待确认的轮次审查");
      return;
    }
    if (!confirm("应用修改草案（若有）并继续搜索？")) return;
    try {
      const res = await api(`/api/projects/${this.detailId}/review/continue-search`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ apply_draft: true }),
      });
      Toast.success(
        res?.round_review?.is_last_round
          ? "已提交审查意见，自动搜索将继续或结束"
          : "已确认审查，将继续后续搜索轮次"
      );
      await this.loadDetail(this.detailId, true);
      await this.loadList();
    } catch (e) {
      Toast.error(e.message || String(e));
    }
  },

  async ackReview() {
    if (!this.detailId) return;
    if (this._lastDetail?.workflow_state !== "task_review") {
      Toast.info("当前不在任务审查阶段（内层搜索中请用「继续搜索」）");
      return;
    }
    if (!confirm("确认已阅读审查意见，继续进入内层搜索？")) return;
    RunController._setMode(this.detailId, "submitting", { taskType: "ack_review", label: "确认审查" });
    try {
      const res = await api(`/api/projects/${this.detailId}/ack-review`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ apply_draft: true }),
      });
      RunController._setMode(this.detailId, "idle", { taskType: null, jobId: null, label: "" });
      TaskState.clear(this.detailId);
      this._lastChallenges = null;
      if (res?.state && res?.previous) {
        Toast.success(`工作流：${WF_LABELS[res.previous] || res.previous} → ${WF_LABELS[res.state] || res.state}`);
      } else {
        Toast.success("已进入内层搜索");
      }
      await this.loadDetail(this.detailId);
      await this.loadList();
    } catch (e) {
      RunController.endSubmit(this.detailId, false);
      Toast.error(e.message || String(e));
    }
  },

  async deleteSession() {
    if (!this.detailId) return;
    const name = $("hist-detail-title").textContent || this.detailId;
    if (!confirm(`确定删除实验「${name}」？此操作不可恢复。`)) return;
    try {
      await api(`/api/sessions/${this.detailId}`, { method: "DELETE" });
      RunController.resetSession(this.detailId);
      localStorage.removeItem(SearchRounds.key(this.detailId));
      Router.go("/runs");
      await this.loadList();
    } catch (e) {
      alert(e.message || e);
    }
  },

  lastSessionId() {
    const data = this._lastList;
    if (!data) return null;
    const active = data.active || [];
    if (active.length) return active[0].session_id;
    const done = data.completed || [];
    if (done.length) return done[0].session_id;
    return null;
  },
};

function escapeHtml(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
// AI Generated End
