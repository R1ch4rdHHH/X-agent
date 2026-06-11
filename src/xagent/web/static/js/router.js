// AI Generated Start
const Router = {
  route: "launch",
  sessionId: null,
  tab: "overview",
  artifactSub: null,

  /** Legacy tab names in URLs still resolve in History.switchTab */
  TAB_LEGACY: {
    console: "overview",
    search: "experiments",
    llm: "traces",
    "training-code": "artifacts",
    summary: "artifacts",
    manifest: "artifacts",
    config: "artifacts",
  },

  parse() {
    const raw = (location.hash || "#/launch").replace(/^#/, "");
    const qIdx = raw.indexOf("?");
    const pathPart = qIdx >= 0 ? raw.slice(0, qIdx) : raw;
    const queryPart = qIdx >= 0 ? raw.slice(qIdx + 1) : "";
    const params = new URLSearchParams(queryPart);
    let tab = params.get("tab") || "overview";
    this.artifactSub = params.get("artifact") || null;

    const parts = pathPart.split("/").filter(Boolean);
    const root = parts[0] || "launch";

    if (root === "launch") {
      this.route = "launch";
      this.sessionId = null;
    } else if (root === "workspace" || (root === "projects" && parts[1] === "new")) {
      this.route = "projects-new";
      this.sessionId = null;
    } else if (root === "projects") {
      this.route = "projects";
      this.sessionId = null;
    } else if (root === "history" || root === "runs") {
      this.route = "runs";
      this.sessionId = parts[1] || null;
    } else if (root === "reasoning") {
      this.route = "runs";
      this.sessionId = parts[1] || null;
      tab = "traces";
    } else if (root === "model-zoo") {
      this.route = "model-zoo";
      this.sessionId = null;
    } else if (root === "command-center") {
      this.route = "dashboard";
      this.sessionId = null;
    } else if (["dashboard", "data", "settings"].includes(root)) {
      this.route = root;
      this.sessionId = null;
    } else {
      this.route = "launch";
      this.sessionId = null;
    }

    if (this.TAB_LEGACY[tab]) {
      const mapped = this.TAB_LEGACY[tab];
      if (mapped === "artifacts" && !this.artifactSub) {
        this.artifactSub = tab;
      }
      tab = mapped;
    }
    this.tab = tab;
  },

  go(path) {
    location.hash = path.startsWith("#") ? path : `#${path}`;
  },

  goSession(sessionId, tab, artifactSub) {
    const raw = tab || "overview";
    let main = raw;
    let art = artifactSub || null;
    if (this.TAB_LEGACY[raw] && raw !== "artifacts") {
      const mapped = this.TAB_LEGACY[raw];
      if (mapped === "artifacts") {
        main = "artifacts";
        art = art || raw;
      } else {
        main = mapped;
      }
    }
    let q = `tab=${encodeURIComponent(main)}`;
    if (art) q += `&artifact=${encodeURIComponent(art)}`;
    this.go(`/runs/${sessionId}?${q}`);
  },

  onChange(fn) {
    window.addEventListener("hashchange", fn);
  },
};
// AI Generated End
