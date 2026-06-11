// AI Generated Start
import { useMachine } from "@xstate/react";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, CheckCircle2, Copy, Database, FileText, Upload, Wand2 } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { api } from "../lib/api";
import { useLlmActivity } from "../hooks/useLlmActivity";
import { go, goWorkbench } from "../lib/router";
import { createRunMachine } from "../machines/createRunMachine";
import { LlmThinkingPanel } from "./LlmThinkingPanel";
import { Button, Field, ShellCard, StatusPill } from "./ui";

const steps = [
  ["dataset", "Data"],
  ["intent", "Intent"],
  ["reviewIntent", "Review"],
  ["taskSpec", "Spec"],
  ["manifest", "Manifest"],
  ["done", "Open"],
] as const;

type DataMode = "datasource" | "path" | "upload";

export function CreateRunWizard({ datasourceId }: { datasourceId?: string }) {
  const [state, send] = useMachine(createRunMachine);
  const [mode, setMode] = useState<DataMode>(datasourceId ? "datasource" : "path");
  const [datasource, setDatasource] = useState(datasourceId || "");
  const [dbTable, setDbTable] = useState("");
  const [dbSql, setDbSql] = useState("");
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [paradigm, setParadigm] = useState("discriminative");
  const [family, setFamily] = useState("classification");
  const [causalTemplateId, setCausalTemplateId] = useState("dragonnet_v1");
  const [llmBusy, setLlmBusy] = useState(false);
  const [llmPhase, setLlmPhase] = useState("");
  const [importMode, setImportMode] = useState(false);
  const [importSourceId, setImportSourceId] = useState("");
  const [importBusy, setImportBusy] = useState(false);

  const dsQuery = useQuery({ queryKey: ["datasources"], queryFn: api.datasources });
  const importableQuery = useQuery({
    queryKey: ["sessions", "importable"],
    queryFn: api.importableSessions,
    enabled: importMode,
    staleTime: 30_000,
  });
  const importableSessions = (importableQuery.data?.sessions || []) as Array<{
    session_id: string;
    display_name?: string;
    model_paradigm?: string;
    task_family?: string;
    business_goal?: string;
  }>;
  const causalCatalog = useQuery({
    queryKey: ["catalog", "causal", "canonical"],
    queryFn: () => api.modelZooCatalog({ paradigm: "causal", excludeAliases: true }),
    enabled: paradigm === "causal",
    staleTime: 60_000,
  });
  const causalTemplates = useMemo(() => {
    const raw = (causalCatalog.data?.templates || []) as Array<{
      template_id?: string;
      id?: string;
      label?: string;
      name?: string;
      alias_of?: string;
    }>;
    const seen = new Set<string>();
    return raw.filter((t) => {
      if (t.alias_of) return false;
      const id = String(t.template_id || t.id || "").trim();
      if (!id || seen.has(id)) return false;
      seen.add(id);
      return true;
    });
  }, [causalCatalog.data?.templates]);
  const datasources = dsQuery.data?.datasources || [];
  const current = steps.findIndex(([id]) => state.matches(id));
  const context = state.context;
  const llmPoll = useLlmActivity(context.sessionId || undefined, llmBusy);

  useEffect(() => {
    if (!llmBusy || !context.sessionId) return;
    const pending = llmPoll.data?.pending_task;
    const active = llmPoll.data?.active;
    if (llmPoll.data && !active && !pending) {
      setLlmBusy(false);
      setLlmPhase("");
    }
  }, [llmBusy, llmPoll.data, context.sessionId]);

  useEffect(() => {
    if (datasourceId) setDatasource(datasourceId);
  }, [datasourceId]);

  useEffect(() => {
    if (paradigm !== "causal") return;
    const first = causalTemplates[0];
    const tid = String(first?.template_id || first?.id || "");
    if (tid && !causalTemplates.some((t) => (t.template_id || t.id) === causalTemplateId)) {
      setCausalTemplateId(tid);
    }
  }, [paradigm, causalTemplates, causalTemplateId]);

  const createOpts = () => ({
    displayName: context.displayName || undefined,
    model_paradigm: paradigm,
    task_family: family,
    preferred_template_id: paradigm === "causal" ? causalTemplateId : undefined,
  });

  async function importFromSession() {
    if (!importSourceId) return;
    setImportBusy(true);
    try {
      const res = await api.createFromImport(importSourceId, {
        displayName: context.displayName || undefined,
      });
      const sessionId = String((res.session_id || res.project_id) ?? "");
      const importedFrom = String(res.imported_from || importSourceId);
      send({
        type: "IMPORT_SESSION_CREATED",
        sessionId,
        importedFrom,
        skipToManifest: Boolean(res.skip_to_manifest),
      });
    } catch (error) {
      send({ type: "FAIL", error: error instanceof Error ? error.message : String(error) });
    } finally {
      setImportBusy(false);
    }
  }

  async function createSession() {
    try {
      let res: Record<string, unknown>;
      const opts = createOpts();
      if (mode === "path") {
        res = await api.createFromPath(context.datasetPath, opts);
      } else if (mode === "datasource") {
        const ds = datasources.find((d) => d.id === datasource);
        res = await api.createFromDatasource({
          datasource_id: datasource,
          display_name: opts.displayName,
          business_goal_text: context.businessGoal || "待填写",
          model_paradigm: opts.model_paradigm,
          task_family: opts.task_family,
          preferred_template_id: opts.preferred_template_id,
          table: dbTable || ds?.default_table || undefined,
          sql: dbSql || undefined,
        });
      } else {
        if (!uploadFile) throw new Error("请选择 CSV 文件");
        const fd = new FormData();
        fd.append("file", uploadFile);
        if (opts.displayName) fd.append("display_name", opts.displayName);
        if (opts.model_paradigm) fd.append("model_paradigm", opts.model_paradigm);
        if (opts.task_family) fd.append("task_family", opts.task_family);
        if (opts.preferred_template_id) fd.append("preferred_template_id", opts.preferred_template_id);
        res = await api.createUpload(fd);
      }
      const sessionId = String((res.session_id || res.project_id) ?? "");
      send({ type: "SESSION_CREATED", sessionId });
    } catch (error) {
      send({ type: "FAIL", error: error instanceof Error ? error.message : String(error) });
    }
  }

  async function analyzeIntent() {
    // AI Generated Start
    setLlmBusy(true);
    setLlmPhase("LLM 分析业务意图中…");
    // AI Generated End
    try {
      const res = await api.analyzeIntent(context.sessionId, {
        model_paradigm: paradigm,
        task_family: family,
        business_goal_text: context.businessGoal,
        preferred_template_id: paradigm === "causal" ? causalTemplateId : "",
      });
      send({ type: "INTENT_READY", draft: res.draft });
    } catch (error) {
      send({ type: "FAIL", error: error instanceof Error ? error.message : String(error) });
    } finally {
      // AI Generated Start
      setLlmBusy(false);
      setLlmPhase("");
      // AI Generated End
    }
  }

  async function confirmIntent() {
    try {
      await api.confirmIntent(context.sessionId, context.intentDraft);
      send({ type: "CONFIRMED" });
    } catch (error) {
      send({ type: "FAIL", error: error instanceof Error ? error.message : String(error) });
    }
  }

  async function generateSpec() {
    setLlmBusy(true);
    setLlmPhase("LLM 生成 Task Spec 中…");
    try {
      await api.generateTaskSpec(context.sessionId);
      send({ type: "SPEC_READY" });
    } catch (error) {
      send({ type: "FAIL", error: error instanceof Error ? error.message : String(error) });
    } finally {
      setLlmBusy(false);
      setLlmPhase("");
    }
  }

  const canCreateDataset =
    mode === "path"
      ? !!context.datasetPath.trim()
      : mode === "datasource"
        ? !!datasource
        : !!uploadFile;

  return (
    <main className="grid h-screen overflow-hidden px-4 py-4 lg:grid-cols-[minmax(0,17rem)_minmax(0,1fr)] lg:gap-5 lg:px-6">
      <ShellCard className="scrollbar-soft relative min-h-0 overflow-y-auto bg-coffee-900 p-5 text-cream-50 shadow-ginger lg:max-h-screen">
          <button
            type="button"
            className="mb-6 inline-flex items-center gap-2 text-sm text-ginger-100/80 transition hover:text-cream-50"
            onClick={() => go("/projects")}
          >
            <ArrowLeft className="h-4 w-4" />
            返回
          </button>
          <p className="text-xs font-semibold uppercase tracking-[0.32em] text-ginger-100/70">Create Run Wizard</p>
          <h1 className="mt-3 font-display text-2xl font-bold leading-tight tracking-display-tight lg:text-3xl">四步启动，一个状态机。</h1>
          <p className="mt-3 text-sm leading-relaxed text-cream-100/75">
            支持数据源、路径、上传，或从已有 Run 导入配置并从 Manifest 继续。
          </p>
          <div className="mt-8 grid gap-2.5">
            {steps.map(([id, label], index) => {
              const importSkipTaskSpec = Boolean(
                context.importedFrom && (state.matches("manifest") || state.matches("done")),
              );
              const skipped = Boolean(
                context.importedFrom &&
                  (id === "intent" || id === "reviewIntent" || (id === "taskSpec" && importSkipTaskSpec)),
              );
              const active = index === current;
              const done = index < current || skipped;
              return (
                <div key={id} className="flex items-center gap-3">
                  <span
                    className={`grid h-9 w-9 place-items-center rounded-full text-sm font-bold transition ${
                      active ? "bg-ginger-400 text-coffee-900 shadow-ginger" : done ? "bg-ginger-400/90 text-coffee-900" : "bg-cream-50/10 text-ginger-100/70"
                    }`}
                  >
                    {done && !active ? <CheckCircle2 className="h-5 w-5" /> : index + 1}
                  </span>
                  <span className={active || done ? "font-medium text-[var(--text-on-dark)]" : "text-[var(--text-on-dark-muted)]"}>
                    {label}
                    {skipped ? " · 已跳过" : ""}
                  </span>
                </div>
              );
            })}
          </div>
      </ShellCard>

      <ShellCard className="scrollbar-soft min-h-0 overflow-y-auto p-6 lg:max-h-screen">
          {context.error && <div className="mb-5 rounded-2xl bg-rust-500/10 p-4 text-sm font-semibold text-rust-500">{context.error}</div>}
          {llmBusy && (
            <LlmThinkingPanel
              className="mb-5"
              activity={llmPoll.data?.activity}
              pendingLabel={llmPoll.data?.pending_task?.label || llmPhase}
            />
          )}

          {state.matches("dataset") && (
            <div className="grid gap-5">
              <StatusPill>Step 1 · Dataset</StatusPill>
              <h2 className="font-display text-4xl font-bold tracking-display-tight">连接数据源</h2>
              {/* AI Generated Start — 从已有 Run 导入 */}
              <div className="rounded-3xl border border-ginger-400/25 bg-cream-50 p-4 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="text-sm font-semibold text-coffee-900">从已有 Run 导入</p>
                    <p className="mt-1 text-xs text-coffee-700">
                      复用已确认的业务意图与数据配置；若源 Run 已有 Task Spec，新 Run 从 Manifest 步骤继续。
                    </p>
                  </div>
                  <button
                    type="button"
                    className={`rounded-full px-4 py-2 text-xs font-semibold transition ${importMode ? "chip-active" : "chip-idle"}`}
                    onClick={() => setImportMode((v) => !v)}
                  >
                    {importMode ? "导入模式" : "新建模式"}
                  </button>
                </div>
                {importMode && (
                  <div className="mt-4 grid gap-3 border-t border-coffee-900/10 pt-4">
                    <label className="grid gap-2 text-sm font-semibold text-coffee-900">
                      选择源 Run
                      <select
                        className="rounded-2xl border border-medium bg-white px-4 py-3 text-sm text-coffee-900"
                        value={importSourceId}
                        onChange={(e) => setImportSourceId(e.target.value)}
                      >
                        <option value="">请选择…</option>
                        {importableSessions.map((s) => (
                          <option key={s.session_id} value={s.session_id}>
                            {s.display_name || s.session_id}
                            {s.model_paradigm ? ` · ${s.model_paradigm}` : ""}
                          </option>
                        ))}
                      </select>
                    </label>
                    {importableQuery.isLoading && (
                      <p className="text-xs text-coffee-700">加载可导入 Run…</p>
                    )}
                    {!importableQuery.isLoading && importableSessions.length === 0 && (
                      <p className="text-xs text-coffee-700">暂无可导入 Run（需已完成业务意图确认）。</p>
                    )}
                    {importSourceId && (
                      <p className="rounded-2xl bg-ginger-50 px-3 py-2 text-xs text-coffee-700">
                        {(importableSessions.find((s) => s.session_id === importSourceId)?.business_goal as string) || "—"}
                      </p>
                    )}
                    <Field
                      label="新 Run 名称（可选）"
                      value={context.displayName}
                      onChange={(displayName) =>
                        send({ type: "EDIT_DATASET", datasetPath: context.datasetPath, displayName })
                      }
                      placeholder="基于 xxx 的复现实验"
                    />
                    <Button className="w-fit" disabled={!importSourceId || importBusy} onClick={importFromSession}>
                      <Copy className="mr-2 inline h-4 w-4" />
                      {importBusy ? "导入中…" : "导入并继续"}
                    </Button>
                  </div>
                )}
              </div>
              {/* AI Generated End */}
              {!importMode && (
              <>
              {/* AI Generated Start — 建模范式置于 Step 1 顶部 */}
              <div className="rounded-3xl border border-ginger-400/35 bg-ginger-50/60 p-4">
                <p className="text-sm font-semibold text-coffee-900">建模范式</p>
                <p className="mt-1 text-xs text-coffee-700">选择因果 / Uplift 时将默认使用 Qini 评估与 DragonNet 等模板。</p>
                <div className="mt-3 flex flex-wrap gap-2">
                  <button
                    type="button"
                    className={`rounded-full px-3 py-1.5 text-xs font-semibold ${paradigm === "discriminative" ? "chip-active" : "chip-idle"}`}
                    onClick={() => setParadigm("discriminative")}
                  >
                    判别式
                  </button>
                  <button
                    type="button"
                    className={`rounded-full px-3 py-1.5 text-xs font-semibold ${paradigm === "causal" ? "chip-active" : "chip-idle"}`}
                    onClick={() => setParadigm("causal")}
                  >
                    因果 / Uplift
                  </button>
                  <button
                    type="button"
                    className={`rounded-full px-3 py-1.5 text-xs font-semibold opacity-50 ${paradigm === "generative" ? "chip-active" : "chip-idle"}`}
                    disabled
                    title="生成式管线尚未实现"
                  >
                    生成式（Soon）
                  </button>
                </div>
                {paradigm === "causal" && (
                  <label className="mt-3 grid gap-2 text-sm font-semibold">
                    因果模型模板
                    <select
                      className="rounded-2xl border border-coffee-900/12 bg-white/65 px-4 py-3 text-sm"
                      value={causalTemplateId}
                      onChange={(e) => setCausalTemplateId(e.target.value)}
                      disabled={causalCatalog.isLoading && causalTemplates.length === 0}
                    >
                      {causalTemplates.length === 0 ? (
                        <option value="dragonnet_v1">
                          {causalCatalog.isLoading ? "加载模板…" : "DragonNet（默认）"}
                        </option>
                      ) : (
                        causalTemplates.map((t) => {
                          const id = String(t.template_id || t.id || "");
                          return (
                            <option key={id} value={id}>
                              {t.label || t.name || id}
                            </option>
                          );
                        })
                      )}
                    </select>
                  </label>
                )}
              </div>
              {/* AI Generated End */}
              <div className="flex flex-wrap gap-2">
                {(["datasource", "path", "upload"] as DataMode[]).map((m) => (
                  <button
                    key={m}
                    type="button"
                    className={`rounded-full px-4 py-2 text-sm font-semibold ${mode === m ? "bg-coffee-900 text-white" : "chip-idle"}`}
                    onClick={() => setMode(m)}
                  >
                    {m === "datasource" ? "数据源" : m === "path" ? "路径" : "上传"}
                  </button>
                ))}
              </div>
              <Field label="Run 名称" value={context.displayName} onChange={(displayName) => send({ type: "EDIT_DATASET", datasetPath: context.datasetPath, displayName })} placeholder="优惠券因果建模实验" />
              {mode === "path" && (
                <Field
                  label="服务器路径（CSV 文件或数据集目录）"
                  value={context.datasetPath}
                  onChange={(datasetPath) => send({ type: "EDIT_DATASET", datasetPath, displayName: context.displayName })}
                  placeholder="/data/.../data_new 或 demo.csv"
                />
              )}
              {mode === "datasource" && (
                <>
                  <label className="grid gap-2 text-sm font-semibold">
                    数据源
                    <select className="rounded-2xl border border-coffee-900/12 bg-white/65 px-4 py-3 text-sm" value={datasource} onChange={(e) => setDatasource(e.target.value)}>
                      <option value="">请选择…</option>
                      {datasources.map((ds) => (
                        <option key={ds.id} value={ds.id}>
                          {ds.label || ds.id} ({ds.type})
                        </option>
                      ))}
                    </select>
                  </label>
                  <Field label="表名（数据库）" value={dbTable} onChange={setDbTable} placeholder="可选" />
                  <Field label="SQL（数据库）" value={dbSql} onChange={setDbSql} placeholder="可选" />
                </>
              )}
              {mode === "upload" && (
                <label className="grid gap-2 rounded-3xl border border-dashed border-coffee-900/20 p-6 text-center text-sm">
                  <Upload className="mx-auto h-8 w-8 text-coffee-700/40" />
                  <input type="file" accept=".csv" className="text-xs" onChange={(e) => setUploadFile(e.target.files?.[0] || null)} />
                  {uploadFile ? uploadFile.name : "选择 CSV 文件"}
                </label>
              )}
              <div className="flex flex-wrap gap-2">
                <span className="w-full text-xs font-semibold text-coffee-700/70">任务类别</span>
                <button type="button" className={`rounded-full px-3 py-1.5 text-xs font-semibold ${family === "classification" ? "chip-active" : "chip-idle"}`} onClick={() => setFamily("classification")}>分类</button>
                <button type="button" className={`rounded-full px-3 py-1.5 text-xs font-semibold ${family === "regression" ? "chip-active" : "chip-idle"}`} onClick={() => setFamily("regression")}>回归</button>
              </div>
              <Button className="w-fit" disabled={!canCreateDataset} onClick={createSession}>
                <Database className="mr-2 inline h-4 w-4" />
                创建并进入意图确认
              </Button>
              </>
              )}
            </div>
          )}

          {state.matches("intent") && (
            <div className="grid gap-5">
              <StatusPill tone="running">Step 2 · Business Intent</StatusPill>
              <h2 className="font-display text-4xl font-bold">明确业务目标</h2>
              <textarea
                className="min-h-44 rounded-3xl border border-coffee-900/12 bg-white/65 p-4 outline-none focus:border-ginger-500 focus:ring-4 focus:ring-ginger-400/20"
                value={context.businessGoal}
                onChange={(event) => send({ type: "EDIT_GOAL", businessGoal: event.target.value })}
                placeholder="例如：识别哪些用户应该发放优惠券，在控制成本的同时提升转化率。"
              />
              <Button className="w-fit" disabled={!context.businessGoal.trim()} onClick={analyzeIntent}>
                <Wand2 className="mr-2 inline h-4 w-4" />
                AI 分析意图
              </Button>
            </div>
          )}

          {state.matches("reviewIntent") && (
            <div className="grid gap-5">
              <StatusPill tone="review">Step 3 · Review</StatusPill>
              <h2 className="font-display text-4xl font-bold">确认意图草案</h2>
              <pre className="max-h-80 overflow-auto rounded-3xl bg-coffee-900 p-5 font-mono text-xs leading-6 text-ginger-100">{JSON.stringify(context.intentDraft, null, 2)}</pre>
              <div className="flex gap-3">
                <Button variant="ghost" onClick={() => send({ type: "BACK" })}>返回修改</Button>
                <Button onClick={confirmIntent}>确认意图</Button>
              </div>
            </div>
          )}

          {state.matches("taskSpec") && (
            <div className="grid gap-5">
              <StatusPill tone="running">Step 4 · Task Spec</StatusPill>
              <h2 className="font-display text-4xl font-bold tracking-display-tight">生成建模规格</h2>
              {context.importedFrom && (
                <p className="rounded-2xl border border-ginger-500/25 bg-ginger-50 px-4 py-3 text-sm text-coffee-900">
                  已从 Run <code className="font-mono text-xs">{context.importedFrom}</code> 导入业务意图与数据配置；Intent
                  步骤已跳过。
                </p>
              )}
              {context.skipToManifest ? (
                <>
                  <p className="text-coffee-700">Task Spec 已随导入就绪，无需重复生成。</p>
                  <Button className="w-fit" onClick={() => send({ type: "SPEC_READY" })}>
                    <FileText className="mr-2 inline h-4 w-4" />
                    继续 Manifest
                  </Button>
                </>
              ) : (
                <>
                  <p className="text-coffee-700">生成 Task Spec 后进入 Manifest 步骤。</p>
                  <Button className="w-fit" disabled={llmBusy} onClick={generateSpec}>
                    <FileText className="mr-2 inline h-4 w-4" />
                    {llmBusy ? "生成中…" : "生成 Task Spec"}
                  </Button>
                </>
              )}
            </div>
          )}

          {state.matches("manifest") && (
            <div className="grid gap-5">
              <StatusPill tone="running">Step 5 · Manifest</StatusPill>
              <h2 className="font-display text-4xl font-bold tracking-display-tight">生成搜索 Manifest</h2>
              {context.importedFrom && (
                <p className="rounded-2xl border border-ginger-500/25 bg-ginger-50 px-4 py-3 text-sm text-coffee-900">
                  已从 Run <code className="font-mono text-xs">{context.importedFrom}</code> 导入配置；Intent / Task Spec
                  已就绪，请在 Workbench 生成 Manifest。
                </p>
              )}
              <p className="text-coffee-700">进入 Workbench 的 Manifest 面板，生成后继续基线与搜索。</p>
              <div className="flex flex-wrap gap-3">
                <Button
                  className="w-fit"
                  onClick={() => goWorkbench(context.sessionId, "artifacts", "manifest")}
                >
                  <FileText className="mr-2 inline h-4 w-4" />
                  打开 Workbench（Manifest）
                </Button>
                <Button
                  variant="ghost"
                  className="w-fit"
                  onClick={() => goWorkbench(context.sessionId, "artifacts", "manifest")}
                >
                  直接进入 Manifest 视图
                </Button>
              </div>
            </div>
          )}

          {state.matches("done") && (
            <div className="grid gap-5">
              <StatusPill tone="done">Ready</StatusPill>
              <h2 className="font-display text-4xl font-bold">Run 已准备好</h2>
              <Button
                className="w-fit"
                onClick={() => goWorkbench(context.sessionId, "artifacts", "manifest")}
              >
                打开 Workbench
              </Button>
            </div>
          )}
      </ShellCard>
    </main>
  );
}
// AI Generated End
