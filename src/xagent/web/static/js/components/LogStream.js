// AI Generated Start
const LogStream = {
  _ws: null,

  stop() {
    if (this._ws) {
      this._ws.close();
      this._ws = null;
    }
  },

  start(projectId, runId, onChunk) {
    this.stop();
    if (!UiStore.useWebSocket || !projectId || !runId) return false;
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    const url = `${proto}//${location.host}/ws/projects/${projectId}/runs/${runId}/logs`;
    try {
      this._ws = new WebSocket(url);
      this._ws.onmessage = (ev) => {
        try {
          const data = JSON.parse(ev.data);
          onChunk?.(data);
          if (data.offset != null) UiStore.setLogOffset(projectId, runId, data.offset);
          if (data.done) this.stop();
        } catch {
          /* ignore */
        }
      };
      this._ws.onerror = () => this.stop();
      return true;
    } catch {
      return false;
    }
  },
};
// AI Generated End
