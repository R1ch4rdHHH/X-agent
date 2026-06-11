// AI Generated Start
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import {
  Activity,
  ArrowRight,
  Calendar,
  Copy,
  FileText,
  FlaskConical,
  MessageSquareText,
  MoreHorizontal,
  Paperclip,
  ScrollText,
  Share2,
  Tag,
  TerminalSquare,
  Trash2,
  Waypoints,
  X,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { AppShell } from "../../layout/AppShell";
import {
  AttachmentCard,
  DetailPageLayout,
  DetailSection,
  DetailTable,
  DetailTableCell,
  DetailTableRow,
  MetaInfoGrid,
  MetaInfoItem,
} from "../../components/layout/DetailPageLayout";
import { Button, StatusPill } from "../../components/ui";
import { useToast } from "../../hooks/useToast";
import { useUiSnapshotEvents } from "../../hooks/useUiSnapshotEvents";
import { api } from "../../lib/api";
import type { ProjectSnapshot } from "../../lib/types";
import { formatScore } from "../../lib/format";
import { WF_LABELS } from "../../lib/labels";
import { cn } from "../../lib/cn";
import { go, goWorkbench } from "../../lib/router";
import type { AppRoute, ArtifactSubTab, WorkbenchTab } from "../../lib/types";
import { ActionBar } from "./ActionBar";
import { SearchMissionTracker } from "./SearchMissionTracker";
import { OverviewTab } from "./tabs/OverviewTab";
import { ExperimentsTab } from "./tabs/ExperimentsTab";
import { ReviewTab } from "./tabs/ReviewTab";
import { ArtifactsTab } from "./tabs/ArtifactsTab";
import { LogsTab } from "./tabs/LogsTab";
import { TracesTab } from "./tabs/TracesTab";

const tabs: Array<{ id: WorkbenchTab; label: string; icon: typeof Activity }> = [
  { id: "overview", label: "Overview", icon: Activity },
  { id: "experiments", label: "Experiments", icon: FlaskConical },
  { id: "review", label: "Review", icon: MessageSquareText },
  { id: "artifacts", label: "Artifacts", icon: ScrollText },
  { id: "logs", label: "Logs", icon: TerminalSquare },
  { id: "traces", label: "Traces", icon: Waypoints },
];

function statusTone(status?: string) {
  if (status === "blocked" || status === "review_needed" || status === "task_review") return "review";
  if (status === "done" || status === "completed") return "done";
  if (status === "running" || status === "queued") return "running";
  return "idle";
}

function sectionStatusLabel(status: string) {
  if (status === "done") return "Completed";
  if (status === "running" || status === "current") return "In Progress";
  return "Pending";
}

export function RunWorkbench({
  sessionId,
  tab,
  artifactSub = "config",
  activeRunId: routeRunId,
  artifactFocus,
}: {
  sessionId: string;
  tab: WorkbenchTab;
  artifactSub?: ArtifactSubTab;
  activeRunId?: string;
  artifactFocus?: "code" | "structure";
}) {
  const toast = useToast();
  const client = useQueryClient();
  const [activeRunId, setActiveRunId] = useState<string | null>(routeRunId || null);

  useEffect(() => {
    if (routeRunId) setActiveRunId(routeRunId);
  }, [routeRunId]);

  const onSnapshotRevision = useCallback(
    () => {
      void client.invalidateQueries({ queryKey: ["snapshot", sessionId] });
    },
    [client, sessionId],
  );
  useUiSnapshotEvents(sessionId, onSnapshotRevision);

  const snapshot = useQuery({
    queryKey: ["snapshot", sessionId],
    queryFn: async () => {
      const prev = client.getQueryData<ProjectSnapshot>(["snapshot", sessionId]);
      const res = await api.snapshot(sessionId, { mode: "poll", revision: prev?.revision });
      if (res && typeof res === "object" && "notModified" in res && res.notModified && prev) {
        return prev;
      }
      return res as ProjectSnapshot;
    },
    placeholderData: (prev) => prev,
    retry: 2,
    refetchInterval: (q) => {
      const d = q.state.data;
      const llmBusy = d?.session?.pending_task?.phase === "llm";
      if (llmBusy) return 5000;
      if (d?.actions?.locked) return 2500;
      return 6000;
    },
  });
  const data = snapshot.data;
  const snapshotLoading = snapshot.isLoading && !data;
  const snapshotError = snapshot.isError && !data;

  const cancelTask = useMutation({
    mutationFn: async () => {
      const job = data?.active_job?.job_id;
      if (job) return api.cancelJob(sessionId, job);
      return api.cancelTask(sessionId);
    },
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ["snapshot", sessionId] });
      toast.push("已请求停止任务", "success");
    },
    onError: (e) => toast.push(e instanceof Error ? e.message : String(e), "error"),
  });
  const missionName = data?.mission?.display_name || data?.session?.display_name || sessionId;
  const wf = data?.mission?.workflow_state || "loading";
  const wfLabel = WF_LABELS[wf] || wf;
  const artifacts = data?.artifacts || {};
  const artifactCount = Object.values(artifacts).filter(Boolean).length;

  const del = useMutation({
    mutationFn: () => api.deleteSession(sessionId),
    onSuccess: () => {
      toast.push("已删除会话", "success");
      client.invalidateQueries({ queryKey: ["sessions", "list"] });
      client.invalidateQueries({ queryKey: ["sessions", "sidebar"] });
      go("/projects");
    },
    onError: (e) => toast.push(e instanceof Error ? e.message : String(e), "error"),
  });

  const route: AppRoute = {
    name: "workbench",
    sessionId,
    tab,
    artifactSub,
    activeRunId: activeRunId || undefined,
    artifactFocus,
  };
  const activityPreview = String(data?.session?.activity_log || "")
    .split("\n")
    .filter(Boolean)
    .slice(-3)
    .join(" · ");

  return (
    <AppShell route={route}>
      <div className="p-4 md:p-8">
        <DetailPageLayout
          breadcrumbs={[
            { label: "Runs", onClick: () => go("/projects") },
            { label: missionName },
          ]}
          title={missionName}
          headerActions={
            <>
              <Button variant="ghost" className="!px-2.5 !py-2" title="分享" onClick={() => toast.push("链接已复制到剪贴板", "success")}>
                <Share2 className="h-4 w-4" />
              </Button>
              <Button
                variant="ghost"
                className="!px-2.5 !py-2"
                title="复制 ID"
                onClick={() => navigator.clipboard.writeText(sessionId).then(() => toast.push("已复制 ID", "success"))}
              >
                <Copy className="h-4 w-4" />
              </Button>
              <Button variant="ghost" className="!px-2.5 !py-2 text-rust-500" title="删除" disabled={del.isPending} onClick={() => del.mutate()}>
                <Trash2 className="h-4 w-4" />
              </Button>
              <Button variant="ghost" className="!px-2.5 !py-2" title="返回列表" onClick={() => go("/projects")}>
                <X className="h-4 w-4" />
              </Button>
            </>
          }
        >
          {snapshotLoading && (
            <p className="rounded-2xl border border-coffee-900/10 bg-white/60 px-4 py-3 text-sm text-coffee-700/70">正在加载任务数据…</p>
          )}
          {snapshotError && (
            <div className="rounded-2xl border border-rust-500/25 bg-rust-500/10 px-4 py-3 text-sm text-rust-700">
              <p className="font-semibold">暂时无法加载完整快照</p>
              <p className="mt-1 text-coffee-800/80">
                {snapshot.error instanceof Error ? snapshot.error.message : "请确认 Web 服务已启动且项目仍存在。"}
              </p>
              <Button variant="ghost" className="mt-2 !px-3 !py-1.5 text-xs" onClick={() => snapshot.refetch()}>
                重试
              </Button>
            </div>
          )}

          <MetaInfoGrid>
            <MetaInfoItem icon={MoreHorizontal} label="Status">
              <StatusPill tone={statusTone(data?.mission?.state)}>
                {(data?.mission?.state === "running" || data?.actions?.locked) && (
                  <span className="mr-1.5 inline-block h-2 w-2 animate-pulse rounded-full bg-current" />
                )}
                {data?.actions?.primary?.label || wfLabel}
              </StatusPill>
            </MetaInfoItem>
            <MetaInfoItem icon={Tag} label="Workflow">
              <span className="font-medium">{wfLabel}</span>
            </MetaInfoItem>
            <MetaInfoItem icon={Calendar} label="Budget">
              <span className="flex items-center gap-2 font-medium">
                {data?.mission?.budget_used || 0}
                <ArrowRight className="h-4 w-4 text-coffee-700/45" />
                {data?.mission?.budget_total || 0}
              </span>
            </MetaInfoItem>
            <MetaInfoItem icon={FlaskConical} label="Best Score">
              <span className="font-medium">{formatScore(data?.mission?.best_primary_score)}</span>
            </MetaInfoItem>
            <MetaInfoItem icon={Activity} label="Active Experiments">
              <span className="font-medium">{data?.mission?.active_experiments ?? 0}</span>
            </MetaInfoItem>
            <MetaInfoItem icon={FileText} label="Session" className="md:col-span-2">
              <code className="rounded-lg bg-coffee-900/5 px-2 py-1 text-xs">{sessionId}</code>
            </MetaInfoItem>
            {activityPreview && (
              <MetaInfoItem icon={FileText} label="Description" className="md:col-span-2 lg:col-span-3">
                <p className="text-coffee-800/80">{activityPreview}</p>
              </MetaInfoItem>
            )}
          </MetaInfoGrid>

          <DetailSection title="Actions">
            <ActionBar sessionId={sessionId} data={data} />
          </DetailSection>

          <SearchMissionTracker
            sessionId={sessionId}
            data={data}
            onStop={() => cancelTask.mutate()}
            onActiveRunChange={setActiveRunId}
          />

          <DetailSection title="Pipeline Progress" badge={(data?.sections || []).length}>
            <DetailTable columns={["No", "Stage", "Status", "Progress"]}>
              {(data?.sections || []).map((section, index) => (
                <DetailTableRow key={section.id}>
                  <DetailTableCell className="text-coffee-700/55">{index + 1}</DetailTableCell>
                  <DetailTableCell className="font-medium">{section.label}</DetailTableCell>
                  <DetailTableCell>
                    <StatusPill tone={statusTone(section.status)}>{sectionStatusLabel(section.status)}</StatusPill>
                  </DetailTableCell>
                  <DetailTableCell align="right" className="text-coffee-700/65">
                    {section.message || (section.progress_pct != null ? `${section.progress_pct}%` : "—")}
                  </DetailTableCell>
                </DetailTableRow>
              ))}
            </DetailTable>
          </DetailSection>

          <DetailSection
            title="Artifacts"
            icon={Paperclip}
            badge={artifactCount}
            action={
              <Button variant="ghost" className="text-sm" onClick={() => goWorkbench(sessionId, "artifacts", "training-code")}>
                查看全部
              </Button>
            }
          >
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <AttachmentCard
                icon={ScrollText}
                name="Task Spec"
                meta={artifacts.task_spec ? "已就绪" : "待生成"}
                onClick={() => goWorkbench(sessionId, "artifacts", "config")}
              />
              <AttachmentCard
                icon={FileText}
                name="Manifest"
                meta={artifacts.manifest ? "已就绪" : "待生成"}
                onClick={() => goWorkbench(sessionId, "artifacts", "manifest")}
              />
              <AttachmentCard
                icon={TerminalSquare}
                name="Training Code"
                meta="代码产物"
                onClick={() => goWorkbench(sessionId, "artifacts", "training-code")}
              />
              <AttachmentCard
                icon={MessageSquareText}
                name="Summary"
                meta={artifacts.summary ? "已就绪" : "待生成"}
                onClick={() => goWorkbench(sessionId, "artifacts", "summary")}
              />
            </div>
          </DetailSection>

          <DetailSection title="Workspace">
            <div className="mb-4 flex flex-wrap gap-2">
              {tabs.map((item) => {
                const Icon = item.icon;
                const active = tab === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    className={cn(
                      "inline-flex items-center gap-2 rounded-full border px-4 py-2 text-sm font-semibold transition",
                      active
                        ? "border-coffee-900 bg-coffee-900 text-ginger-100"
                        : "border-coffee-900/12 bg-white/50 text-coffee-800 hover:bg-ginger-100/60",
                    )}
                    onClick={() => goWorkbench(sessionId, item.id, item.id === "artifacts" ? artifactSub : undefined)}
                  >
                    <Icon className="h-4 w-4" />
                    {item.label}
                  </button>
                );
              })}
            </div>
            <AnimatePresence mode="wait">
              <motion.div
                key={`${tab}-${artifactSub}`}
                className="relative z-10 min-w-0 max-w-full"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6 }}
              >
                {tab === "overview" && <OverviewTab sessionId={sessionId} data={data} embedded />}
                {tab === "experiments" && (
                  <ExperimentsTab
                    sessionId={sessionId}
                    data={data}
                    embedded
                    onOpenRunLogs={(id) => {
                      setActiveRunId(id);
                      goWorkbench(sessionId, "logs");
                    }}
                  />
                )}
                {tab === "review" && <ReviewTab sessionId={sessionId} data={data} embedded />}
                {tab === "artifacts" && (
                  <ArtifactsTab
                    sessionId={sessionId}
                    data={data}
                    subTab={artifactSub}
                    activeRunId={activeRunId}
                    artifactFocus={artifactFocus}
                    onSelectRun={setActiveRunId}
                    embedded
                  />
                )}
                {tab === "logs" && (
                  <LogsTab
                    sessionId={sessionId}
                    data={data}
                    activeRunId={activeRunId}
                    onSelectRun={setActiveRunId}
                    embedded
                    isActiveTab={tab === "logs"}
                  />
                )}
                {tab === "traces" && (
                  <TracesTab sessionId={sessionId} embedded isActiveTab={tab === "traces"} />
                )}
              </motion.div>
            </AnimatePresence>
          </DetailSection>

          <DetailSection title="Event Stream" badge={(data?.events || []).length}>
            <DetailTable columns={["Time", "Message", "Kind"]}>
              {(data?.events || []).slice(0, 12).map((event) => (
                <DetailTableRow key={event.event_id || event.ts}>
                  <DetailTableCell className="font-mono text-xs text-coffee-700/55">{event.ts || "—"}</DetailTableCell>
                  <DetailTableCell className="font-medium">{event.message || "—"}</DetailTableCell>
                  <DetailTableCell align="right" className="text-coffee-700/65">{event.kind || "—"}</DetailTableCell>
                </DetailTableRow>
              ))}
            </DetailTable>
          </DetailSection>
        </DetailPageLayout>
      </div>
    </AppShell>
  );
}
// AI Generated End
