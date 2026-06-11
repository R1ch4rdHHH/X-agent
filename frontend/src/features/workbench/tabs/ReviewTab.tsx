// AI Generated Start
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../../../lib/api";
import type { ProjectSnapshot } from "../../../lib/types";
import { Button } from "../../../components/ui";
import { useToast } from "../../../hooks/useToast";
import { cn } from "../../../lib/cn";
import { goWorkbench } from "../../../lib/router";
import { TabPanel } from "../TabPanel";

export function ReviewTab({
  sessionId,
  data,
  embedded,
}: {
  sessionId: string;
  data?: ProjectSnapshot;
  embedded?: boolean;
}) {
  const toast = useToast();
  const client = useQueryClient();
  const [message, setMessage] = useState("");
  const canReview = data?.actions?.can_review || data?.mission?.workflow_state === "task_review";
  const wf = data?.mission?.workflow_state;
  const roundWaiting = Boolean(data?.session?.review?.round_review_waiting);
  const showAckReview = wf === "task_review" || wf === "searching" || wf === "optimizing";
  const locked = Boolean(data?.actions?.locked);

  const review = useQuery({
    queryKey: ["review-session", sessionId],
    queryFn: () => api.reviewSession(sessionId),
    enabled: !!canReview,
  });

  const challenge = useQuery({
    queryKey: ["challenge", sessionId],
    queryFn: () => api.challengeLatest(sessionId),
    enabled: data?.mission?.workflow_state === "task_review",
  });

  const invalidate = () => {
    client.invalidateQueries({ queryKey: ["review-session", sessionId] });
    client.invalidateQueries({ queryKey: ["snapshot", sessionId] });
  };

  const chat = useMutation({
    mutationFn: () => api.reviewChat(sessionId, message),
    onSuccess: () => {
      setMessage("");
      invalidate();
    },
    onError: (e) => toast.push(e instanceof Error ? e.message : String(e), "error"),
  });

  const applyDraft = useMutation({
    mutationFn: () => api.applyReviewDraft(sessionId),
    onSuccess: () => {
      toast.push("已应用修改草案（未启动搜索）", "success");
      invalidate();
    },
    onError: (e) => toast.push(e instanceof Error ? e.message : String(e), "error"),
  });

  const ackReview = useMutation({
    mutationFn: () => {
      if (wf === "task_review") return api.ackReview(sessionId);
      return api.confirmReview(sessionId);
    },
    onSuccess: () => {
      toast.push(
        wf === "task_review"
          ? "审查已确认，请到 Overview 手动运行搜索"
          : "审查已确认，请到 Overview 运行下一轮搜索",
        "success",
      );
      invalidate();
      goWorkbench(sessionId, "overview");
    },
    onError: (e) => toast.push(e instanceof Error ? e.message : String(e), "error"),
  });

  const refreshChallenge = useMutation({
    mutationFn: () => api.challengeRefresh(sessionId),
    onSuccess: () => client.invalidateQueries({ queryKey: ["challenge", sessionId] }),
    onError: (e) => toast.push(e instanceof Error ? e.message : String(e), "error"),
  });

  const messages = review.data?.session?.messages || [];
  const draft = review.data?.session?.draft;
  const challenges = (challenge.data?.challenges || []) as Array<{ severity?: string; description?: string }>;
  const busy = chat.isPending || applyDraft.isPending || ackReview.isPending;

  return (
    <div
      className={cn(
        "grid min-w-0 max-w-full gap-4",
        embedded ? "min-h-[20rem] lg:grid-cols-2" : "lg:grid-cols-2",
      )}
    >
      <TabPanel embedded={embedded} className={cn(embedded ? "min-h-0 min-w-0 overflow-y-auto pb-4" : "min-w-0")}>
        <p className="mb-3 text-xs leading-relaxed text-coffee-700/70">
          <strong className="text-coffee-900">应用草案</strong>：只写入 Task Spec / 搜索指引，不启动训练。
          {showAckReview && (
            <>
              {" "}
              <strong className="text-coffee-900">确认审查</strong>：
              {wf === "task_review"
                ? "基线后首次确认审查（不自动启动搜索）。"
                : "确认当前轮次审查完成（不自动启动搜索）；随后请到 Overview 运行下一轮或 5 轮搜索。"}
            </>
          )}
        </p>
        <div className="flex flex-wrap gap-2">
          <Button disabled={!canReview || busy} onClick={() => chat.mutate()}>
            发送
          </Button>
          <Button variant="secondary" disabled={!canReview || busy} onClick={() => applyDraft.mutate()}>
            应用草案
          </Button>
          {showAckReview && (
            <Button variant="ghost" disabled={!canReview || busy} onClick={() => ackReview.mutate()}>
              确认审查
            </Button>
          )}
        </div>
        {locked && roundWaiting && (
          <p className="mt-2 text-xs text-amber-800/90">
            当前为轮次审查检查点，请先确认审查后再回到 Overview 继续搜索。
          </p>
        )}
        <div className="mt-4 max-h-80 overflow-auto rounded-3xl border border-coffee-900/10 bg-white/50 p-4">
          {!messages.length ? (
            <p className="text-sm text-coffee-700/65">暂无对话。发送消息与审查助手讨论修改方案。</p>
          ) : (
            messages.map((m, i) => (
              <div key={i} className={`mb-3 rounded-2xl px-3 py-2 text-sm ${m.role === "user" ? "bg-ginger-100 ml-8" : "bg-coffee-900/5 mr-8"}`}>
                <p className="text-xs font-semibold text-coffee-700/55">{m.role === "user" ? "你" : "审查助手"}</p>
                <p className="mt-1 whitespace-pre-wrap">{m.content}</p>
              </div>
            ))
          )}
        </div>
        <textarea
          className="mt-3 min-h-24 w-full resize-none rounded-3xl border border-coffee-900/12 p-4 text-sm outline-none focus:border-ginger-500"
          placeholder="输入审查意见…"
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          disabled={!canReview}
        />
      </TabPanel>

      <div className="grid gap-4">
        <TabPanel embedded={embedded}>
          <h4 className="font-semibold">修改草案</h4>
          <pre className="mt-3 max-h-64 overflow-auto rounded-3xl bg-coffee-900 p-4 font-mono text-xs text-ginger-100">
            {draft && Object.keys(draft).length ? JSON.stringify(draft, null, 2) : "（尚无草案，请先对话）"}
          </pre>
        </TabPanel>
        <TabPanel embedded={embedded}>
          <div className="flex items-center justify-between gap-2">
            <h4 className="font-semibold">M5b 质疑报告</h4>
            <Button variant="ghost" className="!px-3 !py-1.5 text-xs" disabled={refreshChallenge.isPending} onClick={() => refreshChallenge.mutate()}>
              刷新质疑
            </Button>
          </div>
          {!challenges.length ? (
            <p className="mt-3 text-sm text-coffee-700/65">暂无质疑项。进入审查阶段后可刷新生成报告。</p>
          ) : (
            <ul className="mt-3 grid gap-2 text-sm">
              {challenges.map((c, i) => (
                <li key={i} className="rounded-2xl border border-coffee-900/10 px-3 py-2">
                  <span className="font-semibold text-rust-500">[{c.severity}]</span> {c.description}
                </li>
              ))}
            </ul>
          )}
          {challenge.data?.delta != null && (
            <pre className="mt-3 max-h-40 min-w-0 overflow-auto whitespace-pre-wrap break-words rounded-2xl bg-coffee-900/5 p-3 font-mono text-xs">
              {JSON.stringify(challenge.data.delta, null, 2)}
            </pre>
          )}
        </TabPanel>
      </div>
    </div>
  );
}
// AI Generated End
