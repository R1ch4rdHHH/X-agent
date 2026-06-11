// AI Generated Start
/** Client-side UI state: log offsets, pinned runs, sidebar width, snapshot preference. */
const UiStore = {
  useSnapshot: true,
  useWebSocket: true,
  lastSnapshots: {},

  logOffsetKey(projectId, runId) {
    return `xagent:log:${projectId}:${runId}`;
  },

  getLogOffset(projectId, runId) {
    try {
      return parseInt(sessionStorage.getItem(this.logOffsetKey(projectId, runId)) || "0", 10) || 0;
    } catch {
      return 0;
    }
  },

  setLogOffset(projectId, runId, offset) {
    try {
      sessionStorage.setItem(this.logOffsetKey(projectId, runId), String(offset || 0));
    } catch {
      /* ignore */
    }
  },

  getPinnedRuns() {
    try {
      const raw = localStorage.getItem("xagent:pinned_runs");
      const arr = raw ? JSON.parse(raw) : [];
      return Array.isArray(arr) ? arr.slice(0, 3) : [];
    } catch {
      return [];
    }
  },

  pinRun(sessionId) {
    const pins = this.getPinnedRuns().filter((id) => id !== sessionId);
    pins.unshift(sessionId);
    localStorage.setItem("xagent:pinned_runs", JSON.stringify(pins.slice(0, 3)));
    RunSidebar?.render?.();
  },

  unpinRun(sessionId) {
    const pins = this.getPinnedRuns().filter((id) => id !== sessionId);
    localStorage.setItem("xagent:pinned_runs", JSON.stringify(pins));
    RunSidebar?.render?.();
  },

  getRunSidebarWidth() {
    const w = parseInt(localStorage.getItem("xagent:run_sidebar_w") || "280", 10);
    return Math.min(420, Math.max(240, w || 280));
  },

  setRunSidebarWidth(px) {
    localStorage.setItem("xagent:run_sidebar_w", String(px));
  },

  async fetchSession(projectId) {
    if (this.useSnapshot) {
      try {
        const snap = await api(`/api/projects/${projectId}/ui-snapshot`);
        this.lastSnapshots[projectId] = snap;
        if (snap.session) {
          snap.session.snapshot = snap;
          snap.session.sections = snap.sections || [];
          snap.session.actions = snap.actions || {};
          snap.session.attention_queue = snap.attention_queue || [];
          snap.session.events = snap.events || [];
          snap.session.failure_diagnostics = snap.failure_diagnostics || [];
          return snap.session;
        }
        return snap;
      } catch {
        /* fallback */
      }
    }
    return api(`/api/sessions/${projectId}`);
  },

  getSnapshot(projectId) {
    return this.lastSnapshots[projectId] || null;
  },
};
// AI Generated End
