// AI Generated Start
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { ProjectSnapshot } from "../../lib/types";
import { Button } from "../../components/ui";
import { useToast } from "../../hooks/useToast";
import { goWorkbench } from "../../lib/router";

export function ActionBar({ sessionId, data }: { sessionId: string; data?: ProjectSnapshot }) {
  const client = useQueryClient();
  const toast = useToast();
  const actions = data?.actions;
  const locked = actions?.locked;
  const wf = data?.mission?.workflow_state;

  const invalidate = () => client.invalidateQueries({ queryKey: ["snapshot", sessionId] });

  const run = useMutation({
    mutationFn: async (cmd: string) => {
      if (cmd === "advance") return api.advance(sessionId);
      if (cmd === "retry_baselines") return api.retryBaselines(sessionId);
      if (cmd === "run_search") return api.runSearch(sessionId);
      if (cmd === "ack_review") return api.ackReview(sessionId);
      if (cmd === "continue_search") return api.continueSearch(sessionId);
      if (cmd === "finish_search") return api.finishSearch(sessionId);
      if (cmd === "auto_search") return api.autoSearch(sessionId, 5);
      if (cmd === "cancel") {
        const job = data?.active_job?.job_id;
        if (job) return api.cancelJob(sessionId, job);
        return api.cancelTask(sessionId);
      }
      return null;
    },
    onSuccess: (_, cmd) => {
      invalidate();
      if (cmd === "ack_review" || cmd === "continue_search") goWorkbench(sessionId, "overview");
      toast.push("操作已提交", "success");
    },
    onError: (e) => toast.push(e instanceof Error ? e.message : String(e), "error"),
  });

  const primary = actions?.primary;
  const showSecondaryAdvance = actions?.can_advance && !locked && primary?.command !== "advance";
  const showSearchActions = Boolean(actions?.can_run_search);
  const searchBlockedReason = actions?.search_blocked_reason;
  const reviewRequired = Boolean(actions?.review_required);
  const inSearchPhase = wf === "searching" || wf === "optimizing";
  const showSearchBlockedHint = Boolean(searchBlockedReason) && (reviewRequired || inSearchPhase);

  return (
    <div className="flex flex-wrap items-center gap-2">
      {showSearchBlockedHint && (
        <p className="w-full rounded-2xl border border-amber-200/80 bg-amber-50/90 px-3 py-2 text-xs text-amber-900/90">
          {searchBlockedReason}
          {" "}
          <button
            type="button"
            className="font-semibold underline"
            onClick={() => goWorkbench(sessionId, "review")}
          >
            前往 Review
          </button>
        </p>
      )}
      {!showSearchActions && (
        <Button
          disabled={!primary?.enabled || run.isPending}
          onClick={() => {
            if (primary?.command) {
              run.mutate(primary.command);
              return;
            }
            if (primary?.target_tab) goWorkbench(sessionId, primary.target_tab);
          }}
        >
          {run.isPending ? "处理中…" : primary?.label || "等待操作"}
        </Button>
      )}
      {showSecondaryAdvance && (
        <Button variant="secondary" disabled={run.isPending} onClick={() => run.mutate("advance")}>
          推进工作流
        </Button>
      )}
      {showSearchActions && !locked && (
        <>
          <Button variant="secondary" disabled={run.isPending} onClick={() => run.mutate("run_search")}>
            运行 1 轮搜索
          </Button>
          <Button variant="ghost" disabled={run.isPending} onClick={() => run.mutate("auto_search")}>
            运行 5 轮搜索
          </Button>
          <Button variant="ghost" disabled={run.isPending} onClick={() => run.mutate("finish_search")}>
            结束搜索
          </Button>
        </>
      )}
      {locked && (
        <Button variant="ghost" disabled={run.isPending} onClick={() => run.mutate("cancel")}>
          停止任务
        </Button>
      )}
    </div>
  );
}
// AI Generated End
