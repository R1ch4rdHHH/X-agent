// AI Generated Start
/**
 * Single per-run client state. History remains the compatibility shell, while
 * this store owns snapshots, current tab, optimistic command state and poll ids.
 */
const RunStore = {
  _runs: {},

  ensure(sessionId) {
    if (!this._runs[sessionId]) {
      this._runs[sessionId] = {
        snapshot: null,
        detail: null,
        tab: "overview",
        artifactSub: "training-code",
        command: null,
        polls: {},
      };
    }
    return this._runs[sessionId];
  },

  setRoute(sessionId, tab, artifactSub) {
    const run = this.ensure(sessionId);
    run.tab = tab || "overview";
    run.artifactSub = artifactSub || run.artifactSub || "training-code";
    return run;
  },

  async fetch(sessionId) {
    const detail = await UiStore.fetchSession(sessionId);
    const run = this.ensure(sessionId);
    run.detail = detail;
    run.snapshot = detail?.snapshot || UiStore.getSnapshot(sessionId) || null;
    return detail;
  },

  setCommand(sessionId, command) {
    const run = this.ensure(sessionId);
    run.command = command || null;
    return run.command;
  },

  clearCommand(sessionId) {
    return this.setCommand(sessionId, null);
  },

  setPoll(sessionId, key, handle) {
    const run = this.ensure(sessionId);
    if (run.polls[key]) clearInterval(run.polls[key]);
    run.polls[key] = handle;
  },

  clearPoll(sessionId, key) {
    const run = this.ensure(sessionId);
    if (run.polls[key]) clearInterval(run.polls[key]);
    delete run.polls[key];
  },

  reset(sessionId) {
    const run = this._runs[sessionId];
    if (run?.polls) {
      Object.values(run.polls).forEach((handle) => clearInterval(handle));
    }
    delete this._runs[sessionId];
  },
};
// AI Generated End
