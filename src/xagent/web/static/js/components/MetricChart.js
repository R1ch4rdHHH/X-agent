// AI Generated Start
const MetricChart = {
  _chart: null,
  _selectedIds: new Set(),

  init(hostId) {
    this.host = $(hostId);
    if (!this.host) return;
    this.host.classList.add("metric-chart-host");
  },

  setSelected(ids) {
    this._selectedIds = new Set(ids || []);
    if (this._lastRuns) this.render(this._lastRuns, this._opts);
  },

  render(runs, opts = {}) {
    this._lastRuns = runs || [];
    this._opts = opts;
    if (!this.host) return;
    const mode = opts.xMode || $("exp-chart-xmode")?.value || "time";
    const roundFilter = $("exp-round-filter")?.value || "all";

    let filtered = this._lastRuns.filter((r) => r.status === "succeeded" && r.primary_score != null);
    if (roundFilter !== "all") {
      const rn = parseInt(roundFilter, 10);
      filtered = filtered.filter((r) => Number(r.search_round) === rn);
    }
    if (this._selectedIds.size) {
      filtered = filtered.filter((r) => this._selectedIds.has(r.experiment_id));
    }
    filtered.sort((a, b) => String(a.created_at).localeCompare(String(b.created_at)));

    if (typeof echarts === "undefined") {
      Charts.renderLineChart(
        this.host,
        filtered.map((r, i) => ({ x: i + 1, y: Number(r.primary_score) })),
        { caption: opts.caption || "primary_score（ECharts 未加载，回退 SVG）" }
      );
      return;
    }

    if (!this._chart) {
      this.host.innerHTML = '<div id="metric-echart-inner" style="width:100%;height:280px"></div>';
      this._chart = echarts.init($("metric-echart-inner"), null, { renderer: "canvas" });
      window.addEventListener("resize", () => this._chart?.resize());
    }

    const seriesMap = {};
    filtered.forEach((r) => {
      const key = this._selectedIds.size ? String(r.experiment_id).slice(0, 8) : "primary_score";
      if (!seriesMap[key]) seriesMap[key] = [];
      const x =
        mode === "round"
          ? `R${r.search_round ?? 0}`
          : mode === "index"
            ? seriesMap[key].length + 1
            : String(r.created_at || "").slice(11, 19) || String(seriesMap[key].length + 1);
      seriesMap[key].push([x, Number(r.primary_score)]);
    });

    const series = Object.entries(seriesMap).map(([name, data]) => ({
      name,
      type: "line",
      smooth: true,
      symbolSize: 6,
      data,
    }));

    this._chart.setOption(
      {
        tooltip: { trigger: "axis" },
        legend: { top: 0, type: "scroll" },
        grid: { left: 48, right: 16, top: 36, bottom: 32 },
        xAxis: { type: "category" },
        yAxis: { type: "value", scale: true },
        series,
        dataZoom: [{ type: "inside" }, { type: "slider", height: 18 }],
      },
      true
    );
  },

  dispose() {
    if (this._chart) {
      this._chart.dispose();
      this._chart = null;
    }
  },
};
// AI Generated End
