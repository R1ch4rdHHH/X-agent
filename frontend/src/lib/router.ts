// AI Generated Start
import type { AppRoute, ArtifactSubTab, WorkbenchTab } from "./types";

const TABS = new Set<WorkbenchTab>(["overview", "experiments", "review", "artifacts", "logs", "traces"]);
const ARTIFACTS = new Set<ArtifactSubTab>(["training-code", "summary", "manifest", "baselines", "config"]);

const TAB_LEGACY: Record<string, { tab: WorkbenchTab; artifact?: ArtifactSubTab }> = {
  console: { tab: "overview" },
  search: { tab: "experiments" },
  llm: { tab: "traces" },
  "training-code": { tab: "artifacts", artifact: "training-code" },
  summary: { tab: "artifacts", artifact: "summary" },
  manifest: { tab: "artifacts", artifact: "manifest" },
  config: { tab: "artifacts", artifact: "config" },
};

function resolveTab(raw: string | null): { tab: WorkbenchTab; artifactSub?: ArtifactSubTab } {
  const legacy = raw ? TAB_LEGACY[raw] : undefined;
  if (legacy) return { tab: legacy.tab, artifactSub: legacy.artifact };
  const tab = TABS.has(raw as WorkbenchTab) ? (raw as WorkbenchTab) : "overview";
  return { tab };
}

export function parseRoute(hash = window.location.hash): AppRoute {
  const clean = hash.replace(/^#/, "") || "/launch";
  const [path, query = ""] = clean.split("?");
  const params = new URLSearchParams(query);
  const parts = path.split("/").filter(Boolean);
  const root = parts[0] || "launch";

  if (root === "launch" || root === "mission-control") return { name: "launch" };
  if (root === "dashboard" || root === "command-center") return { name: "dashboard" };
  if (root === "projects" && parts[1] === "new") {
    return { name: "create-run", datasourceId: params.get("ds") || undefined };
  }
  if (root === "projects" || root === "workspace") return { name: "projects" };
  if (root === "data") return { name: "data" };
  if (root === "settings") return { name: "settings" };
  if (root === "model-zoo") return { name: "model-zoo" };

  if (root === "history" || root === "runs" || root === "reasoning") {
    const sessionId = parts[1] || "";
    if (!sessionId) return { name: "projects" };
    let tabRaw = params.get("tab") || (root === "reasoning" ? "traces" : "overview");
    const { tab, artifactSub: legacyArt } = resolveTab(tabRaw);
    const artifactParam = params.get("artifact") as ArtifactSubTab | null;
    const artifactSub =
      artifactParam && ARTIFACTS.has(artifactParam)
        ? artifactParam
        : legacyArt;
    const runParam = params.get("run") || params.get("experiment") || undefined;
    const focusRaw = params.get("focus");
    const artifactFocus = focusRaw === "structure" || focusRaw === "code" ? focusRaw : undefined;
    return { name: "workbench", sessionId, tab, artifactSub, activeRunId: runParam || undefined, artifactFocus };
  }

  return { name: "launch" };
}

export function go(path: string) {
  window.location.hash = path.startsWith("#") ? path : `#${path}`;
}

export function goWorkbench(
  sessionId: string,
  tab: WorkbenchTab = "overview",
  artifactSub?: ArtifactSubTab,
  activeRunId?: string,
  artifactFocus?: "code" | "structure",
) {
  let q = `tab=${encodeURIComponent(tab)}`;
  if (artifactSub) q += `&artifact=${encodeURIComponent(artifactSub)}`;
  if (activeRunId) q += `&run=${encodeURIComponent(activeRunId)}`;
  if (artifactFocus) q += `&focus=${encodeURIComponent(artifactFocus)}`;
  go(`/runs/${sessionId}?${q}`);
}
// AI Generated End
