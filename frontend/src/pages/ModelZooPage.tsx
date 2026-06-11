// AI Generated Start
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import { Button, ShellCard, StatusPill } from "../components/ui";

type CatalogCard = {
  template_id?: string;
  label?: string;
  paradigms?: string[];
  task_types?: string[];
  phase?: string;
  has_starter?: boolean;
  capabilities?: { note?: string };
  anti_patterns?: string[];
  default_config?: Record<string, unknown>;
  examples?: Array<{ name: string; path: string }>;
  alias_of?: string;
};

export function ModelZooPage() {
  const [paradigm, setParadigm] = useState("");
  const [taskType, setTaskType] = useState("");
  const [selected, setSelected] = useState<string | null>(null);
  const { data: legacy, refetch: refetchLegacy } = useQuery({
    queryKey: ["model-zoo", paradigm, taskType],
    queryFn: () =>
      api.modelZoo({
        paradigm: paradigm || undefined,
        task_type: taskType || undefined,
      }),
  });
  const { data: catalog, refetch: refetchCatalog } = useQuery({
    queryKey: ["model-zoo-catalog", paradigm],
    queryFn: () => api.modelZooCatalog({ paradigm: paradigm || undefined }),
  });
  const { data: detail } = useQuery({
    queryKey: ["model-zoo-detail", selected],
    queryFn: () => api.modelZooCatalogDetail(selected!),
    enabled: !!selected,
  });

  const templates = (catalog?.templates || []) as CatalogCard[];

  return (
    <div className="grid gap-5 p-6 lg:p-8">
      <div className="flex flex-wrap items-center gap-3">
        <select
          className="rounded-2xl border border-coffee-900/12 bg-white/70 px-3 py-2 text-sm"
          value={paradigm}
          onChange={(e) => setParadigm(e.target.value)}
        >
          <option value="">全部范式</option>
          <option value="discriminative">判别式</option>
          <option value="causal">因果 / uplift</option>
          <option value="generative">生成式</option>
        </select>
        <select
          className="rounded-2xl border border-coffee-900/12 bg-white/70 px-3 py-2 text-sm"
          value={taskType}
          onChange={(e) => setTaskType(e.target.value)}
        >
          <option value="">全部任务类型</option>
          <option value="multiclass_classification">多分类</option>
          <option value="binary_classification">二分类</option>
          <option value="regression">回归</option>
        </select>
        <Button
          variant="ghost"
          onClick={() => {
            refetchLegacy();
            refetchCatalog();
          }}
        >
          刷新
        </Button>
        <StatusPill tone={legacy?.enabled ? "done" : "idle"}>
          {legacy?.enabled ? "Zoo 已启用" : "Zoo 未启用"}
        </StatusPill>
        <StatusPill tone="done">Catalog v2</StatusPill>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        {templates.map((t) => (
          <ShellCard
            key={t.template_id}
            className={`cursor-pointer p-4 transition ${selected === t.template_id ? "ring-2 ring-rust-400" : ""}`}
            onClick={() => setSelected(t.template_id || null)}
          >
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="font-mono text-xs text-coffee-700/60">{t.template_id}</p>
                <h3 className="font-display text-lg font-semibold text-coffee-900">{t.label}</h3>
              </div>
              <StatusPill tone={t.has_starter ? "done" : "idle"}>
                {t.has_starter ? "有 starter" : "无 starter"}
              </StatusPill>
            </div>
            <p className="mt-2 text-sm text-coffee-700/75">
              {(t.paradigms || []).join(" · ")} · {(t.task_types || []).slice(0, 2).join(", ")}
            </p>
            {t.alias_of && (
              <p className="mt-1 text-xs text-coffee-700/55">别名 → {t.alias_of}</p>
            )}
            {t.capabilities?.note && (
              <p className="mt-2 line-clamp-2 text-xs text-coffee-700/65">{t.capabilities.note}</p>
            )}
            {(t.anti_patterns || []).length > 0 && (
              <p className="mt-2 text-xs text-rust-600">反模式：{(t.anti_patterns || [])[0]}</p>
            )}
          </ShellCard>
        ))}
        {!templates.length && (
          <p className="text-sm text-coffee-700/65">无 catalog 模板（检查 catalog_v2_enabled）</p>
        )}
      </div>

      {detail && (
        <ShellCard className="p-4">
          <h3 className="font-semibold text-coffee-900">default_config · {selected}</h3>
          <pre className="mt-3 max-h-80 overflow-auto rounded-2xl bg-coffee-900/5 p-3 font-mono text-xs">
            {JSON.stringify(detail.default_config || {}, null, 2)}
          </pre>
          {Array.isArray(detail.examples) && detail.examples.length > 0 && (
            <p className="mt-3 text-sm text-coffee-700/75">
              范例：{(detail.examples as Array<{ name: string }>).map((e) => e.name).join(", ")}
            </p>
          )}
        </ShellCard>
      )}
    </div>
  );
}
// AI Generated End
