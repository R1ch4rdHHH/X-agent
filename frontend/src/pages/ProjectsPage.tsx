// AI Generated Start
import { useQuery } from "@tanstack/react-query";
import { Activity, Calendar, FlaskConical, Plus } from "lucide-react";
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

export function ProjectsPage() {
  const { data, refetch, isFetching } = useQuery({
    queryKey: ["sessions", "list"],
    queryFn: api.sessions,
    refetchInterval: 30000,
    staleTime: 15000,
  });
  const active = data?.active || [];
  const completed = data?.completed || [];
  const all = [...active, ...completed].sort((a, b) => String(b.updated_at || "").localeCompare(String(a.updated_at || "")));

  return (
    <div className="p-4 md:p-8">
      <DetailPageLayout
        breadcrumbs={[{ label: "Home", onClick: () => go("/") }, { label: "Runs" }]}
        title="Runs"
        headerActions={
          <>
            <Button variant="ghost" className="!px-2.5 !py-2" onClick={() => refetch()} disabled={isFetching}>
              刷新
            </Button>
            <Button className="!px-3 !py-2" onClick={() => go("/projects/new")}>
              <Plus className="mr-1.5 inline h-4 w-4" />
              新建 Run
            </Button>
          </>
        }
      >
        <MetaInfoGrid>
          <MetaInfoItem icon={Activity} label="Total">
            <span className="font-medium">{all.length}</span>
          </MetaInfoItem>
          <MetaInfoItem icon={FlaskConical} label="Active">
            <span className="font-medium">{active.length}</span>
          </MetaInfoItem>
          <MetaInfoItem icon={Calendar} label="Completed">
            <span className="font-medium">{completed.length}</span>
          </MetaInfoItem>
        </MetaInfoGrid>

        <DetailSection title="Task List" badge={all.length}>
          {!all.length ? (
            <p className="rounded-2xl border border-dashed border-coffee-900/15 bg-white/40 px-6 py-10 text-center text-coffee-700/65">
              暂无项目，点击「新建 Run」开始。
            </p>
          ) : (
            <DetailTable columns={["Mission", "Workflow", "Budget", "Best", "Updated"]}>
              {all.map((s) => (
                <DetailTableRow key={s.session_id} onClick={() => goWorkbench(s.session_id)}>
                  <DetailTableCell>
                    <p className="font-medium">{s.display_name || s.session_id}</p>
                    <p className="mt-0.5 font-mono text-xs text-coffee-700/50">{s.session_id}</p>
                  </DetailTableCell>
                  <DetailTableCell>
                    <StatusPill>{WF_LABELS[s.workflow_state || ""] || s.workflow_state}</StatusPill>
                  </DetailTableCell>
                  <DetailTableCell>
                    {s.budget_used}/{s.budget_total}
                  </DetailTableCell>
                  <DetailTableCell>{formatScore(s.best_primary_score)}</DetailTableCell>
                  <DetailTableCell align="right" className="text-coffee-700/60">
                    {s.updated_at || "—"}
                  </DetailTableCell>
                </DetailTableRow>
              ))}
            </DetailTable>
          )}
        </DetailSection>
      </DetailPageLayout>
    </div>
  );
}
// AI Generated End
