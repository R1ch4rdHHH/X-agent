// AI Generated Start
import clsx from "clsx";
import { Moon, Sun } from "lucide-react";
import { useEffect, useState, type PropsWithChildren } from "react";
import { PAGE_META } from "../lib/labels";
import type { AppRoute } from "../lib/types";
import { go, goWorkbench } from "../lib/router";
import { api } from "../lib/api";
import { useQuery } from "@tanstack/react-query";
import { CommandPalette } from "../components/CommandPalette";

const NAV: Array<{ route: AppRoute["name"] | "projects-new"; label: string; path: string }> = [
  { route: "launch", label: "Launch", path: "/launch" },
  { route: "dashboard", label: "Command Center", path: "/dashboard" },
  { route: "projects", label: "Projects", path: "/projects" },
  { route: "projects-new", label: "新建 Run", path: "/projects/new" },
  { route: "workbench", label: "Workbench", path: "/runs" },
  { route: "model-zoo", label: "Model Foundry", path: "/model-zoo" },
  { route: "data", label: "Data Vault", path: "/data" },
  { route: "settings", label: "设置", path: "/settings" },
];

function navActive(route: AppRoute, item: (typeof NAV)[number]) {
  if (item.route === "launch" && route.name === "launch") return true;
  if (item.route === "dashboard" && route.name === "dashboard") return true;
  if (item.route === "projects" && (route.name === "projects" || route.name === "create-run")) return true;
  if (item.route === "projects-new" && route.name === "create-run") return true;
  if (item.route === "workbench" && route.name === "workbench") return true;
  if (item.route === "data" && route.name === "data") return true;
  if (item.route === "settings" && route.name === "settings") return true;
  if (item.route === "model-zoo" && route.name === "model-zoo") return true;
  return false;
}

function metaKey(route: AppRoute): string {
  if (route.name === "create-run") return "projects-new";
  if (route.name === "workbench") return "runs";
  return route.name;
}

export function AppShell({ route, children }: PropsWithChildren<{ route: AppRoute }>) {
  const [dark, setDark] = useState(() => document.documentElement.dataset.theme !== "light");
  const sessions = useQuery({
    queryKey: ["sessions", "sidebar"],
    queryFn: api.sessions,
    refetchInterval: 30000,
    staleTime: 15000,
  });
  const meta = PAGE_META[metaKey(route)] || PAGE_META.launch;
  const sessionId = route.name === "workbench" ? route.sessionId : null;

  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
  }, [dark]);

  return (
    <div className="relative grid h-screen overflow-hidden lg:grid-cols-[10.5rem_minmax(0,1fr)]">
      <aside className="scrollbar-soft relative flex h-screen min-h-0 flex-col overflow-y-auto bg-coffee-900 px-3 py-4 text-cream-50 shadow-ginger">
        <div className="mb-6 flex items-center gap-2.5">
          <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-ginger-400 font-display text-base font-bold text-coffee-900">X</span>
          <div className="min-w-0">
            <div className="truncate font-display text-sm font-bold">X-Agent</div>
            <div className="truncate text-[10px] text-ginger-200/80">建模智能体</div>
          </div>
        </div>
        <nav className="grid flex-1 gap-0.5">
          {NAV.map((item) => (
            <button
              key={item.path}
              type="button"
              className={clsx(
                "rounded-xl px-2.5 py-2 text-left text-xs font-semibold leading-snug transition",
                navActive(route, item)
                  ? "bg-ginger-400 text-coffee-900 shadow-ginger"
                  : "text-ginger-100/75 hover:bg-cream-50/10 hover:text-cream-50",
              )}
              onClick={() => {
                if (item.route === "workbench") {
                  const all = [...(sessions.data?.active || []), ...(sessions.data?.completed || [])];
                  if (all[0]) goWorkbench(all[0].session_id);
                  else go("/projects");
                  return;
                }
                go(item.path);
              }}
            >
              {item.label}
            </button>
          ))}
        </nav>
        <p className="mt-6 text-xs text-ginger-200/50">AutoML · 因果 · Model Zoo</p>
      </aside>

      <div className="flex min-h-0 flex-col overflow-hidden">
        <header className="flex shrink-0 flex-wrap items-center justify-between gap-4 border-b border-coffee-900/10 bg-cream-50/85 px-6 py-4 backdrop-blur-md">
          <div>
            <h1 className="font-display text-2xl font-bold tracking-display text-coffee-900">{meta.title}</h1>
            <p className="text-sm text-coffee-700">{meta.desc}</p>
            {sessionId && (
              <p className="mt-1 font-mono text-xs text-coffee-700/50">
                Run / <button className="underline" onClick={() => goWorkbench(sessionId)}>{sessionId}</button>
              </p>
            )}
          </div>
          <div className="flex items-center gap-2">
            {route.name === "workbench" && sessionId && (
              <select
                className="rounded-2xl border border-coffee-900/12 bg-white/70 px-3 py-2 text-sm"
                value={sessionId}
                onChange={(e) => goWorkbench(e.target.value, route.tab, route.artifactSub)}
              >
                {[...(sessions.data?.active || []), ...(sessions.data?.completed || [])].map((s) => (
                  <option key={s.session_id} value={s.session_id}>
                    {s.display_name || s.session_id}
                  </option>
                ))}
              </select>
            )}
            <button
              type="button"
              className="rounded-full border border-coffee-900/12 p-2.5 text-coffee-900 hover:bg-coffee-900/5"
              onClick={() => setDark((v) => !v)}
              aria-label="切换主题"
            >
              {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </header>
        <main
          className={clsx(
            "min-h-0 flex-1 overflow-x-hidden",
            route.name === "launch" ? "overflow-hidden" : "scrollbar-soft overflow-y-auto",
          )}
        >
          <div className={route.name === "launch" ? "h-full min-h-0" : undefined}>{children}</div>
        </main>
      </div>
      <CommandPalette />
    </div>
  );
}
// AI Generated End
