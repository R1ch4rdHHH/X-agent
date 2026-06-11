// AI Generated Start
import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../../../lib/api";
import type { ArtifactSubTab, ProjectSnapshot, SearchSummaryDoc, TrainingRun } from "../../../lib/types";
import { goWorkbench } from "../../../lib/router";
import { resolveSearchSummaryDoc, summaryMarkdown } from "../../../lib/searchSummary";
import { formatTrainingCodeForDisplay, trainingCodeLinks } from "../../../lib/trainingCode";
import { shortId } from "../../../lib/format";
import { Button } from "../../../components/ui";
import { useToast } from "../../../hooks/useToast";
import { TabPanel } from "../TabPanel";

const SUBTABS: Array<{ id: ArtifactSubTab; label: string }> = [
  { id: "config", label: "Task Spec" },
  { id: "manifest", label: "Manifest" },
  { id: "baselines", label: "Baselines" },
  { id: "training-code", label: "训练代码" },
  { id: "summary", label: "总结" },
];

export function ArtifactsTab({
  sessionId,
  data,
  subTab,
  activeRunId,
  artifactFocus,
  onSelectRun,
  embedded,
}: {
  sessionId: string;
  data?: ProjectSnapshot;
  subTab: ArtifactSubTab;
  activeRunId?: string | null;
  artifactFocus?: "code" | "structure";
  onSelectRun?: (runId: string | null) => void;
  embedded?: boolean;
}) {
  const toast = useToast();
  const client = useQueryClient();
  const session = data?.session;
  const [generatedSummary, setGeneratedSummary] = useState<SearchSummaryDoc | null>(null);
  const runs = (session?.training_runs || []) as TrainingRun[];
  const [selectedRun, setSelectedRun] = useState(activeRunId || "");
  const [codeFile, setCodeFile] = useState<string>("model.py");

  useEffect(() => {
    if (activeRunId) setSelectedRun(activeRunId);
  }, [activeRunId]);

  useEffect(() => {
    if (artifactFocus === "structure") setCodeFile("model_structure.txt");
    else if (artifactFocus === "code") setCodeFile("model.py");
  }, [artifactFocus, selectedRun]);

  const effectiveRun =
    selectedRun ||
    runs.find((r) => r.status === "succeeded")?.experiment_id ||
    runs[0]?.experiment_id ||
    "";

  const taskSpec = useQuery({
    queryKey: ["task-spec", sessionId],
    queryFn: () => api.taskSpec(sessionId),
    enabled: subTab === "config",
  });
  const datasetContract = useQuery({
    queryKey: ["dataset-contract", sessionId],
    queryFn: () => api.datasetContract(sessionId),
    enabled: subTab === "config",
    retry: false,
  });
  const validateDataset = useMutation({
    mutationFn: () => api.validateDatasetContract(sessionId),
    onSuccess: (res) => {
      if (res.ok) toast.push("数据契约试跑通过", "success");
      else toast.push(String(res.error || "试跑失败"), "error");
    },
    onError: (e) => toast.push(e instanceof Error ? e.message : String(e), "error"),
  });
  const manifest = useQuery({
    queryKey: ["manifest", sessionId],
    queryFn: () => api.manifest(sessionId),
    enabled: subTab === "manifest",
  });
  const baselines = useQuery({
    queryKey: ["baselines", sessionId],
    queryFn: () => api.baselines(sessionId),
    enabled: subTab === "baselines",
    retry: false,
  });
  const trainingCode = useQuery({
    queryKey: ["training-code", sessionId, effectiveRun],
    queryFn: () => api.trainingCode(sessionId, effectiveRun),
    enabled: subTab === "training-code" && !!effectiveRun,
  });
  const searchSummary = useQuery({
    queryKey: ["search-summary", sessionId],
    queryFn: () => api.searchSummary(sessionId),
    enabled: subTab === "summary",
    retry: 1,
  });

  const regenSummary = useMutation({
    mutationFn: () => api.generateSearchSummary(sessionId),
    onSuccess: (res) => {
      const doc = resolveSearchSummaryDoc(res);
      if (doc) {
        setGeneratedSummary(doc);
        client.setQueryData(["search-summary", sessionId], res);
      }
      client.invalidateQueries({ queryKey: ["search-summary", sessionId] });
      client.invalidateQueries({ queryKey: ["snapshot", sessionId] });
      const md = summaryMarkdown(doc);
      if (md) toast.push("搜索总结已生成", "success");
      else toast.push("总结已保存，但内容为空", "success");
    },
    onError: (e) => toast.push(e instanceof Error ? e.message : String(e), "error"),
  });

  const payload = trainingCode.data;
  const fileNames = useMemo(() => {
    const names = Object.keys(payload?.files || {});
    if (payload?.model_structure && !names.includes("model_structure.txt")) {
      names.unshift("model_structure.txt");
    }
    if (payload?.dsl_yaml && !names.includes("model_dsl.yaml")) {
      names.push("model_dsl.yaml");
    }
    if (!names.length) return ["model.py", "train.py"];
    return names;
  }, [payload]);

  const codeBody = useMemo(() => {
    if (!payload) return "";
    if (codeFile === "model_structure.txt") {
      return payload.model_structure || payload.files?.["model_structure.txt"] || "（无模型结构）";
    }
    if (codeFile === "model_dsl.yaml") {
      return payload.dsl_yaml || payload.files?.["model_dsl.yaml"] || "";
    }
    if (payload.files?.[codeFile]) return payload.files[codeFile];
    return formatTrainingCodeForDisplay(payload);
  }, [payload, codeFile]);

  const summaryDoc =
    generatedSummary ||
    resolveSearchSummaryDoc(searchSummary.data) ||
    resolveSearchSummaryDoc(session?.search_summary) ||
    resolveSearchSummaryDoc(session?.final_summary);
  const summaryText = summaryMarkdown(summaryDoc);
  const summaryStatus = summaryDoc?.status;
  const summaryError = summaryDoc?.error || (regenSummary.error instanceof Error ? regenSummary.error.message : null);

  function pickRun(id: string) {
    setSelectedRun(id);
    onSelectRun?.(id);
    goWorkbench(sessionId, "artifacts", "training-code", id);
  }

  return (
    <div className="grid min-w-0 max-w-full gap-4">
      <nav className="flex min-w-0 flex-wrap gap-2">
        {SUBTABS.map((t) => (
          <button
            key={t.id}
            type="button"
            className={`rounded-full px-4 py-2 text-sm font-semibold ${subTab === t.id ? "bg-coffee-900 text-ginger-100" : "bg-white/60 text-coffee-900 hover:bg-ginger-100"}`}
            onClick={() => goWorkbench(sessionId, "artifacts", t.id, effectiveRun || undefined)}
          >
            {t.label}
            {data?.artifacts?.[t.id === "config" ? "task_spec" : t.id === "summary" ? "summary" : t.id] ? " ✓" : ""}
          </button>
        ))}
      </nav>

      {subTab === "training-code" && (
        <TabPanel embedded={embedded} className="min-w-0">
          <div className="mb-3 flex min-w-0 flex-wrap items-center gap-2">
            <label className="text-xs font-semibold text-coffee-700/65">实验 ID</label>
            <select
              className="min-w-0 max-w-full flex-1 rounded-2xl border border-coffee-900/12 bg-white/65 px-3 py-2 text-sm font-mono"
              value={effectiveRun}
              onChange={(e) => pickRun(e.target.value)}
            >
              {!runs.length && <option value="">尚无实验</option>}
              {runs.map((r) => (
                <option key={r.experiment_id} value={r.experiment_id}>
                  {shortId(r.experiment_id, 12)} · {r.status}
                </option>
              ))}
            </select>
          </div>
          {!!fileNames.length && (
            <div className="mb-3 flex flex-wrap gap-2">
              {fileNames.map((f) => (
                <button
                  key={f}
                  type="button"
                  className={`rounded-full px-3 py-1 text-xs font-semibold ${codeFile === f ? "bg-ginger-500 text-coffee-900" : "bg-coffee-900/8 text-coffee-800"}`}
                  onClick={() => setCodeFile(f)}
                >
                  {f === "model_structure.txt" ? "模型结构" : f}
                </button>
              ))}
            </div>
          )}
          {trainingCodeLinks(payload).length > 0 && (
            <ul className="mb-3 grid gap-1 text-xs text-coffee-700/70">
              {trainingCodeLinks(payload).map((l) => (
                <li key={l.path} className="break-all">
                  <span className="font-semibold">{l.label}：</span>
                  <code className="rounded bg-coffee-900/5 px-1">{l.path}</code>
                </li>
              ))}
            </ul>
          )}
          <pre className="max-h-[32rem] min-w-0 overflow-auto whitespace-pre-wrap break-words rounded-3xl bg-coffee-900 p-4 font-mono text-xs leading-6 text-ginger-100">
            {trainingCode.isLoading
              ? "加载中…"
              : trainingCode.isError
                ? (trainingCode.error instanceof Error ? trainingCode.error.message : "加载失败")
                : codeBody || "暂无训练代码"}
          </pre>
        </TabPanel>
      )}

      {subTab === "summary" && (
        <TabPanel embedded={embedded} className="min-w-0">
          <div className="mb-3 flex flex-wrap gap-2">
            <Button variant="secondary" className="text-xs" disabled={regenSummary.isPending} onClick={() => regenSummary.mutate()}>
              {regenSummary.isPending ? "生成中…" : "重新生成总结"}
            </Button>
          </div>
          {regenSummary.isPending || searchSummary.isFetching ? (
            <p className="text-sm text-coffee-700/70">正在生成搜索总结，请稍候（可能需要 1–2 分钟）…</p>
          ) : summaryText ? (
            <article className="prose prose-sm max-w-none whitespace-pre-wrap break-words text-coffee-900">
              {summaryStatus && summaryStatus !== "ready" && (
                <p className="mb-3 rounded-2xl border border-amber-200/80 bg-amber-50/90 px-3 py-2 text-xs text-amber-900">
                  状态：{summaryStatus}
                  {summaryStatus === "empty" ? "（无 LLM traces）" : summaryStatus === "failed" ? "（模型调用失败，以下为备用内容）" : ""}
                </p>
              )}
              {summaryText}
            </article>
          ) : (
            <div className="grid gap-2 text-sm text-coffee-700/70">
              <p>尚未生成搜索总结。搜索任务结束后会自动生成；也可点击上方「重新生成总结」。</p>
              {summaryError && (
                <p className="rounded-2xl border border-rust-500/25 bg-rust-500/10 px-3 py-2 text-xs text-rust-700">
                  {summaryError}
                </p>
              )}
            </div>
          )}
        </TabPanel>
      )}

      {subTab === "manifest" && (
        <TabPanel embedded={embedded} className="min-w-0">
          <pre className="max-h-[32rem] min-w-0 overflow-auto whitespace-pre-wrap break-words font-mono text-xs leading-6">
            {manifest.isLoading ? "加载中…" : JSON.stringify(manifest.data?.manifest || session?.manifest || {}, null, 2)}
          </pre>
        </TabPanel>
      )}

      {subTab === "baselines" && (
        <TabPanel embedded={embedded} className="min-w-0">
          <pre className="max-h-[32rem] min-w-0 overflow-auto whitespace-pre-wrap break-words font-mono text-xs leading-6">
            {baselines.isLoading
              ? "加载中…"
              : baselines.isError
                ? "尚未生成基线计划；请在 Overview 点击「启动基线实验」"
                : JSON.stringify(baselines.data?.baselines || [], null, 2)}
          </pre>
        </TabPanel>
      )}

      {subTab === "config" && (
        <TabPanel embedded={embedded} className="min-w-0">
          {datasetContract.data?.contract && (
            <div className="mb-4 grid gap-2 rounded-3xl border border-coffee-900/10 bg-ginger-50/40 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-sm font-semibold text-coffee-900">数据契约 dataset/contract.yaml</p>
                <Button
                  variant="secondary"
                  className="text-xs"
                  disabled={validateDataset.isPending}
                  onClick={() => validateDataset.mutate()}
                >
                  {validateDataset.isPending ? "试跑中…" : "验证 1 batch"}
                </Button>
              </div>
              <pre className="max-h-48 overflow-auto whitespace-pre-wrap break-words font-mono text-xs">
                {JSON.stringify(datasetContract.data.contract, null, 2)}
              </pre>
            </div>
          )}
          <pre className="max-h-[32rem] min-w-0 overflow-auto whitespace-pre-wrap break-words font-mono text-xs leading-6">
            {taskSpec.isLoading ? "加载中…" : JSON.stringify(taskSpec.data?.task_spec || session?.task_spec || {}, null, 2)}
          </pre>
        </TabPanel>
      )}
    </div>
  );
}
// AI Generated End
