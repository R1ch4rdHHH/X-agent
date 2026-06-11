// AI Generated Start
import { useQuery } from "@tanstack/react-query";
import { Activity, AlertTriangle, Calendar, FlaskConical, TrendingUp } from "lucide-react";
import {
  DetailPageLayout,
  DetailSection,
  DetailTable,
  DetailTableCell,
  DetailTableRow,
  MetaInfoGrid,
  MetaInfoItem,
} from "../components/layout/DetailPageLayout";
import { Button, StatusPill } from "../components/ui";
import { api } from "../lib/api";
import { formatScore } from "../lib/format";
import { WF_LABELS } from "../lib/labels";
import { go, goWorkbench } from "../lib/router";
import type { SessionSummary } from "../lib/types";

export function CommandCenterPage() {
  const { data, refetch, isFetching } = useQuery({
    queryKey: ["sessions", "list"],
    queryFn: api.sessions,
    refetchInterval: 30000,
    staleTime: 15000,
  });
  const active = data?.active || [];
  const completed = data?.completed || [];
  const all = [...active, ...completed];
  const running = active.filter((s) => (s.experiments_active || 0) > 0 || s.pending_task || s.baseline_running).length;
  const review = all.filter((s) => s.workflow_state === "task_review").length;
  const failed = all.filter((s) => String(s.workflow_state || "").includes("fail")).length;
  const bestScore = all.reduce<number | null>((acc, s) => {
    if (s.best_primary_score == null) return acc;
    const v = Number(s.best_primary_score);
    if (!Number.isFinite(v)) return acc;
    return acc == null || v > acc ? v : acc;
  }, null);
  const attention = all.filter((s) => s.workflow_state === "task_review" || s.pending_task?.type === "round_review");
  const recent = [...all].sort((a, b) => String(b.updated_at || "").localeCompare(String(a.updated_at || ""))).slice(0, 12);

  return (
    <div className="p-4 md:p-8">
      <DetailPageLayout
        breadcrumbs={[{ label: "Home", onClick: () => go("/") }, { label: "Command Center" }]}
        title="Command Center"
        headerActions={
          <Button variant="ghost" className="!px-2.5 !py-2" onClick={() => refetch()} disabled={isFetching}>
            刷新
          </Button>
        }
      >
        <p className="text-sm text-coffee-700/65">{isFetching ? "刷新中…" : `${all.length} missions · ${running} active`}</p>

        <MetaInfoGrid>
          <MetaInfoItem icon={Activity} label="Active">
            <span className="font-medium">{active.length}</span>
          </MetaInfoItem>
          <MetaInfoItem icon={FlaskConical} label="Running">
            <span className="font-medium">{running}</span>
          </MetaInfoItem>
          <MetaInfoItem icon={AlertTriangle} label="Review">
            <span className="font-medium">{review}</span>
          </MetaInfoItem>
          <MetaInfoItem icon={Calendar} label="Failed">
            <span className="font-medium">{failed}</span>
          </MetaInfoItem>
          <MetaInfoItem icon={TrendingUp} label="Best Score">
            <span className="font-medium">{typeof bestScore === "number" ? bestScore.toFixed(4) : "—"}</span>
          </MetaInfoItem>
        </MetaInfoGrid>

        <DetailSection title="Attention Queue" badge={attention.length}>
          {!attention.length ? (
            <p className="text-sm text-coffee-700/65">No blocking issues. Agent loop is clear.</p>
          ) : (
            <ul className="grid gap-2">
              {attention.map((s) => (
                <li key={s.session_id}>
                  <button
                    type="button"
                    className="w-full rounded-2xl border border-rust-500/20 bg-rust-500/5 px-4 py-3 text-left transition hover:bg-rust-500/10"
                    onClick={() => goWorkbench(s.session_id, "review")}
                  >
                    <strong>{s.display_name || s.session_id}</strong>
                    <span className="ml-2 text-sm text-coffee-700/65">{WF_LABELS[s.workflow_state || ""] || s.workflow_state}</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </DetailSection>

        <DetailSection title="Recent Missions" badge={recent.length}>
          <DetailTable columns={["Mission", "Status", "Budget", "Best"]}>
            {recent.map((run) => (
              <MissionRow key={run.session_id} run={run} />
            ))}
          </DetailTable>
        </DetailSection>
      </DetailPageLayout>
    </div>
  );
}

function MissionRow({ run }: { run: SessionSummary }) {
  return (
    <DetailTableRow onClick={() => goWorkbench(run.session_id)}>
      <DetailTableCell className="font-medium">{run.display_name || run.session_id}</DetailTableCell>
      <DetailTableCell>
        <StatusPill tone={run.workflow_state === "task_review" ? "review" : run.pending_task ? "running" : "idle"}>
          {run.pending_task?.label || WF_LABELS[run.workflow_state || ""] || run.workflow_state}
        </StatusPill>
      </DetailTableCell>
      <DetailTableCell>
        {run.budget_used || 0}/{run.budget_total || 0}
      </DetailTableCell>
      <DetailTableCell align="right">{formatScore(run.best_primary_score)}</DetailTableCell>
    </DetailTableRow>
  );
}
// AI Generated End
