// AI Generated Start
/** Persist per-session task lock in localStorage (survives refresh). */
const TaskState = {
  key(sessionId) {
    return `xagent:ui:${sessionId}`;
  },

  load(sessionId) {
    try {
      const raw = localStorage.getItem(this.key(sessionId));
      return raw ? JSON.parse(raw) : {};
    } catch {
      return {};
    }
  },

  save(sessionId, patch) {
    const prev = this.load(sessionId);
    localStorage.setItem(this.key(sessionId), JSON.stringify({ ...prev, ...patch, updatedAt: Date.now() }));
  },

  setPending(sessionId, taskType, label, extra = {}) {
    this.save(sessionId, {
      pending: { type: taskType, label, since: Date.now(), ...extra },
      mode: extra.mode || "submitting",
      jobId: extra.jobId || null,
      taskType,
    });
  },

  clear(sessionId) {
    localStorage.removeItem(this.key(sessionId));
  },

  clearPending(sessionId) {
    this.clear(sessionId);
  },

  isPending(sessionId) {
    const s = this.load(sessionId);
    return Boolean(s.pending) || ["submitting", "polling", "background", "cancelling"].includes(s.mode);
  },
};
// AI Generated End
