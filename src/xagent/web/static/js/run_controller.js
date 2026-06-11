// AI Generated Start
/**
 * Per-session task FSM: debounce clicks, background job poll, cancel.
 * Backend SSOT: pending_task, progress, M10 active experiments.
 */
const RunController = {
  _sessions: {},

  _ensure(sessionId) {
    if (!this._sessions[sessionId]) {
      this._sessions[sessionId] = {
        mode: "idle",
        taskType: null,
        jobId: null,
        abort: null,
        jobPoll: null,
        label: "",
      };
    }
    return this._sessions[sessionId];
  },

  resetSession(sessionId) {
    this.stopJobPoll(sessionId);
    this.abortFetch(sessionId);
    delete this._sessions[sessionId];
    TaskState.clear(sessionId);
  },

  getMode(sessionId) {
    return this._ensure(sessionId).mode;
  },

  abortFetch(sessionId) {
    const s = this._ensure(sessionId);
    if (s.abort) {
      try {
        s.abort.abort();
      } catch {
        /* ignore */
      }
      s.abort = null;
    }
  },

  stopJobPoll(sessionId) {
    const s = this._ensure(sessionId);
    if (s.jobPoll) {
      clearInterval(s.jobPoll);
      s.jobPoll = null;
    }
  },

  isBusy(sessionId) {
    const m = this.getMode(sessionId);
    return m === "submitting" || m === "polling" || m === "background" || m === "cancelling";
  },

  isLocked(sessionId, detail) {
    const pending = detail?.pending_task || detail?.progress?.pending_task || detail?.ui_state?.pending_task;
    const active = detail?.progress?.experiments?.active ?? detail?.experiments_active ?? 0;
    const baselineRunning = detail?.progress?.baseline_running || detail?.baseline_running;
    const bl = detail?.progress?.baselines || detail?.baselines;
    const blDone =
      bl && (bl.total || 0) > 0 && (bl.done || 0) >= (bl.total || 0) && active === 0;
    if (
      pending &&
      (pending.type === "baselining" || pending.phase === "baselining") &&
      !baselineRunning &&
      active === 0 &&
      !blDone
    ) {
      return false;
    }
    if (this.isBusy(sessionId)) return true;
    if (pending) return true;
    if (active > 0 && this.getMode(sessionId) !== "idle") return true;
    if (active > 0 && pending) return true;
    return false;
  },

  hasActiveTraining(detail) {
    return (detail?.progress?.experiments?.active ?? 0) > 0;
  },

  _persist(sessionId) {
    const s = this._ensure(sessionId);
    TaskState.save(sessionId, {
      mode: s.mode,
      taskType: s.taskType,
      jobId: s.jobId,
      label: s.label,
    });
  },

  _setMode(sessionId, mode, patch = {}) {
    const s = this._ensure(sessionId);
    s.mode = mode;
    Object.assign(s, patch);
    this._persist(sessionId);
  },

  reconcile(sessionId, detail) {
    if (!sessionId || !detail) return;
    const saved = TaskState.load(sessionId);
    const pending = detail.pending_task || detail.progress?.pending_task || detail.ui_state?.pending_task;
    const jobId = pending?.job_id || saved.jobId;

    if (jobId && (pending || saved.mode === "background")) {
      this._setMode(sessionId, "background", {
        jobId,
        taskType: pending?.type || saved.taskType || "auto_search",
        label: pending?.label || saved.label || "",
      });
      this.startJobPoll(sessionId, jobId);
      return;
    }

    const bl = detail.progress?.baselines || detail.baselines;
    const active = detail.progress?.experiments?.active ?? detail.experiments_active ?? 0;
    const baselineRunning = detail.progress?.baseline_running || detail.baseline_running;
    const blDone =
      bl && (bl.total || 0) > 0 && (bl.done || 0) >= (bl.total || 0) && active === 0;
    if (
      pending &&
      blDone &&
      (pending.type === "baselining" || pending.phase === "baselining")
    ) {
      this._setMode(sessionId, "idle", { taskType: null, jobId: null, label: "" });
      TaskState.clear(sessionId);
      return;
    }

    if (
      pending &&
      (pending.type === "baselining" || pending.phase === "baselining") &&
      !baselineRunning &&
      active === 0 &&
      !blDone
    ) {
      this._setMode(sessionId, "idle", { taskType: null, jobId: null, label: "" });
      TaskState.clear(sessionId);
      return;
    }

    if (pending && !this.isBusy(sessionId)) {
      this._setMode(sessionId, "polling", {
        taskType: pending.type,
        label: pending.label || "",
        jobId: null,
      });
      return;
    }

    if (!pending) {
      if (saved.mode === "polling" || saved.mode === "submitting") {
        this._setMode(sessionId, "idle", { taskType: null, jobId: null, label: "" });
        TaskState.clear(sessionId);
        return;
      }
      if (!this.isBusy(sessionId)) {
        this._setMode(sessionId, "idle", { taskType: null, jobId: null, label: "" });
        TaskState.clear(sessionId);
      }
    }
  },

  async beginSubmit(sessionId, taskType, label) {
    if (this.isBusy(sessionId)) {
      Toast.info("已有任务进行中，请稍候或点击停止");
      return false;
    }
    const ac = new AbortController();
    this._setMode(sessionId, "submitting", {
      taskType,
      label,
      abort: ac,
      jobId: null,
    });
    TaskState.setPending(sessionId, taskType, label, { mode: "submitting" });
    return ac;
  },

  endSubmit(sessionId, ok = true) {
    const s = this._ensure(sessionId);
    s.abort = null;
    if (!ok) {
      this._setMode(sessionId, "idle", { taskType: null, label: "" });
      TaskState.clear(sessionId);
      return;
    }
    if (s.mode === "submitting") {
      this._setMode(sessionId, "polling", {});
    }
  },

  enterBackground(sessionId, jobId, label) {
    this.abortFetch(sessionId);
    this._setMode(sessionId, "background", { jobId, label, taskType: "auto_search" });
    TaskState.setPending(sessionId, "auto_search", label, { mode: "background", jobId });
    this.startJobPoll(sessionId, jobId);
  },

  startJobPoll(sessionId, jobId) {
    this.stopJobPoll(sessionId);
    const s = this._ensure(sessionId);
    s.jobId = jobId;
    const tick = async () => {
      if (!sessionId || s.jobId !== jobId) return;
      try {
        const job = await api(`/api/projects/${sessionId}/agent-loop/jobs/${jobId}`);
        if (["completed", "failed", "cancelled"].includes(job.status)) {
          this.stopJobPoll(sessionId);
          this._setMode(sessionId, "idle", { taskType: null, jobId: null, label: "" });
          TaskState.clear(sessionId);
          if (typeof History !== "undefined" && History.detailId === sessionId) {
            await History.loadDetail(sessionId, true);
            await History.loadList();
          }
          if (job.status === "failed") Toast.error(job.error || "自动搜索失败");
          else if (job.status === "cancelled") Toast.info("已停止自动搜索");
          else Toast.success(`自动搜索完成（${(job.rounds || []).length} 轮）`);
        } else if (typeof History !== "undefined" && History.detailId === sessionId) {
          await History.loadDetail(sessionId, true);
        }
      } catch {
        /* ignore transient */
      }
    };
    tick();
    s.jobPoll = setInterval(tick, 2500);
  },

  async cancel(sessionId) {
    const s = this._ensure(sessionId);
    this._setMode(sessionId, "cancelling", {});
    this.abortFetch(sessionId);
    this.stopJobPoll(sessionId);
    try {
      if (s.jobId) {
        await api(`/api/projects/${sessionId}/agent-loop/jobs/${s.jobId}/cancel`, { method: "POST" });
      } else {
        const res = await api(`/api/projects/${sessionId}/tasks/cancel`, { method: "POST" });
        if (res.experiments_still_active > 0) {
          Toast.info("Agent 任务已停止；部分训练子进程可能仍在运行");
        } else {
          Toast.success("已停止，可重新开始");
        }
      }
    } catch (e) {
      Toast.error(e.message || "停止失败");
    } finally {
      this._setMode(sessionId, "idle", { taskType: null, jobId: null, label: "" });
      TaskState.clear(sessionId);
      if (typeof History !== "undefined" && History.detailId === sessionId) {
        await History.loadDetail(sessionId, true);
        await History.loadList();
      }
    }
  },

  async post(sessionId, taskType, path, label, handlers = {}) {
    const ac = await this.beginSubmit(sessionId, taskType, label);
    if (!ac) return null;
    try {
      const res = await api(path, { method: "POST", signal: ac.signal });
      this.endSubmit(sessionId, true);
      if (handlers.onSuccess) {
        await handlers.onSuccess(res);
      } else {
        TaskState.clear(sessionId);
        this._setMode(sessionId, "idle", { taskType: null, jobId: null, label: "" });
      }
      return res;
    } catch (e) {
      this.endSubmit(sessionId, false);
      if (e.name === "AbortError") {
        Toast.info("请求已取消");
        return null;
      }
      if (String(e.message || "").includes("409") || String(e.message).includes("进行中")) {
        this.reconcile(sessionId, { pending_task: { label } });
        Toast.info("服务器已有任务进行中，已同步状态");
        if (typeof History !== "undefined" && History.detailId === sessionId) {
          await History.loadDetail(sessionId, true);
        }
        return null;
      }
      throw e;
    }
  },
};
// AI Generated End
