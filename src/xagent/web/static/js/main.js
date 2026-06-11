// AI Generated Start
const PAGE_META = {
  // AI Generated Start
  launch: { title: "Mission Control", desc: "新建、恢复与处理异常 Run" },
  // AI Generated End
  dashboard: { title: "Command Center", desc: "任务态势屏、异常队列与最近产物" },
  projects: { title: "Projects", desc: "全部实验会话" },
  "projects-new": { title: "新建 Run", desc: "创建实验会话、确认意图与 Task Spec" },
  runs: { title: "Run Workbench", desc: "Agent Map、Action Dock 与 Console Drawer" },
  data: { title: "Data Vault", desc: "数据资产、数据探针与 Feature Pipeline" },
  settings: { title: "设置", desc: "服务配置（脱敏只读）" },
  "model-zoo": { title: "Model Foundry", desc: "模板、积木、Spec Preview 与变异算子" },
};

function syncNav() {
  const route = Router.route;
  document.querySelectorAll(".nav-item[data-route]").forEach((el) => {
    const r = el.dataset.route;
    let on = false;
    if (r === "launch" && route === "launch") on = true;
    if (r === "dashboard" && route === "dashboard") on = true;
    if (r === "projects" && (route === "projects" || route === "projects-new")) on = true;
    if (r === "runs" && route === "runs") on = true;
    if (r === "data" && route === "data") on = true;
    if (r === "settings" && route === "settings") on = true;
    if (r === "model-zoo" && route === "model-zoo") on = true;
    el.classList.toggle("active", on);
  });

  document.querySelectorAll(".page").forEach((p) => p.classList.add("hidden"));
  document.body.dataset.route = route;
  const meta = PAGE_META[route] || PAGE_META.dashboard;
  $("topbar-title").textContent = meta.title;
  $("topbar-desc").textContent = meta.desc;

  const runCtx = $("topbar-run-context");
  if (runCtx) {
    const show = route === "runs" && Router.sessionId;
    runCtx.classList.toggle("hidden", !show);
    if (show) TopbarRuns.syncSelect(Router.sessionId);
  }

  const crumb = $("topbar-breadcrumb");
  if (crumb) {
    if (route === "runs" && Router.sessionId) {
      crumb.classList.remove("hidden");
      crumb.innerHTML = `<a href="#/runs">Runs</a><span class="breadcrumb-sep">/</span><span>${escapeHtml(Router.sessionId)}</span>`;
    } else {
      crumb.classList.add("hidden");
      crumb.innerHTML = "";
    }
  }

  if (route === "launch") {
    $("page-launch").classList.remove("hidden");
    Dashboard.load();
  } else if (route === "dashboard") {
    $("page-dashboard").classList.remove("hidden");
    Dashboard.load();
  } else if (route === "projects") {
    $("page-projects-list").classList.remove("hidden");
    ProjectsList.load();
  } else if (route === "projects-new") {
    $("page-workspace").classList.remove("hidden");
  } else if (route === "runs") {
    $("page-history").classList.remove("hidden");
    // AI Generated Start
    if (Router.sessionId && History.detailId === Router.sessionId) {
      RunStore.setRoute(Router.sessionId, Router.tab || "overview", Router.artifactSub);
    } else {
      History.loadList();
    }
    // AI Generated End
  } else if (route === "data") {
    $("page-data").classList.remove("hidden");
    DataPage.load();
  } else if (route === "settings") {
    $("page-settings").classList.remove("hidden");
    SettingsPage.load();
  } else if (route === "model-zoo") {
    $("page-model-zoo").classList.remove("hidden");
    ModelZooPage.load();
  }
}

const TopbarRuns = {
  async syncSelect(currentId) {
    const sel = $("topbar-run-select");
    if (!sel) return;
    try {
      const data = await api("/api/sessions");
      const all = [...(data.active || []), ...(data.completed || [])];
      sel.innerHTML = all
        .map(
          (s) =>
            `<option value="${escapeHtml(s.session_id)}"${s.session_id === currentId ? " selected" : ""}>${escapeHtml(s.display_name || s.session_id)}</option>`
        )
        .join("");
      if (!all.length) sel.innerHTML = `<option value="">暂无 Run</option>`;
    } catch {
      /* ignore */
    }
  },
};

document.querySelectorAll(".nav-item[data-route]").forEach((el) => {
  el.addEventListener("click", () => {
    if (el.disabled) return;
    const route = el.dataset.route;
    if (route === "dashboard") Router.go("/dashboard");
    else if (route === "launch") Router.go("/launch");
    else if (route === "projects") Router.go("/projects");
    else if (route === "runs") Router.go("/runs");
    else if (route === "data") Router.go("/data");
    else if (route === "settings") Router.go("/settings");
    else if (route === "model-zoo") Router.go("/model-zoo");
  });
});

$("topbar-run-select")?.addEventListener("change", (e) => {
  const id = e.target.value;
  if (id) Router.goSession(id, Router.tab || "overview");
});

Router.onChange(() => {
  Router.parse();
  syncNav();
  if (Router.route === "runs" && Router.sessionId && History.detailId === Router.sessionId) {
    History.switchTab(Router.tab || "overview", Router.artifactSub);
  }
});

function init() {
  try {
    Router.parse();
    CommandPalette.init();
    ChatReviewDrawer.init();
    RunSidebar.init();
    Dashboard.init();
    ProjectsList.init();
    DataPage.init();
    SettingsPage.init();
    ModelZooPage.init();
    Workspace.init();
    History.init();
    syncNav();
    if (!location.hash || location.hash === "#") Router.go("/launch");
  } catch (err) {
    console.error(err);
    const el = document.getElementById("ws-create-status");
    if (el) el.textContent = `页面初始化失败：${err.message || err}`;
  }
}

init();
// AI Generated End
