// AI Generated Start
import { useEffect, useState, type ReactNode } from "react";
import { AppShell } from "./layout/AppShell";
import { MissionControl } from "./components/MissionControl";
import { CreateRunWizard } from "./components/CreateRunWizard";
import { RunWorkbench } from "./features/workbench/RunWorkbench";
import { CommandCenterPage } from "./pages/CommandCenterPage";
import { ProjectsPage } from "./pages/ProjectsPage";
import { DataVaultPage } from "./pages/DataVaultPage";
import { SettingsPage } from "./pages/SettingsPage";
import { ModelZooPage } from "./pages/ModelZooPage";
import { parseRoute } from "./lib/router";
import type { AppRoute } from "./lib/types";

export function App() {
  const [route, setRoute] = useState<AppRoute>(() => parseRoute());

  useEffect(() => {
    const onHashChange = () => setRoute(parseRoute());
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  let page: ReactNode;
  if (route.name === "create-run") {
    page = <CreateRunWizard datasourceId={route.datasourceId} />;
  } else if (route.name === "workbench") {
    page = (
      <RunWorkbench
        sessionId={route.sessionId}
        tab={route.tab}
        artifactSub={route.artifactSub}
        activeRunId={route.activeRunId}
        artifactFocus={route.artifactFocus}
      />
    );
  } else if (route.name === "dashboard") {
    page = <CommandCenterPage />;
  } else if (route.name === "projects") {
    page = <ProjectsPage />;
  } else if (route.name === "data") {
    page = <DataVaultPage />;
  } else if (route.name === "settings") {
    page = <SettingsPage />;
  } else if (route.name === "model-zoo") {
    page = <ModelZooPage />;
  } else {
    page = <MissionControl />;
  }

  if (route.name === "create-run" || route.name === "workbench") {
    return page;
  }

  return <AppShell route={route}>{page}</AppShell>;
}
// AI Generated End
