// AI Generated Start
import { useQuery } from "@tanstack/react-query";
import { api } from "../../../lib/api";
import { TabPanel } from "../TabPanel";

export function TracesTab({
  sessionId,
  embedded,
  isActiveTab = true,
}: {
  sessionId: string;
  embedded?: boolean;
  isActiveTab?: boolean;
}) {
  const traces = useQuery({
    queryKey: ["llm-traces", sessionId],
    queryFn: () => api.llmTraces(sessionId),
    refetchInterval: isActiveTab ? 10000 : false,
  });

  return (
    <TabPanel embedded={embedded}>
      {!embedded && <h3 className="font-display text-2xl font-bold">LLM Traces</h3>}
      {embedded ? <h4 className="font-semibold">LLM Traces</h4> : null}
      <p className="mt-1 text-sm text-coffee-700/65">Manifest / Task Spec / Review 等大模型调用轨迹</p>
      <pre className="mt-4 max-h-[36rem] overflow-auto rounded-3xl bg-coffee-900 p-4 font-mono text-xs leading-6 text-ginger-100">
        {traces.isLoading ? "加载中…" : JSON.stringify(traces.data?.traces || [], null, 2)}
      </pre>
    </TabPanel>
  );
}
// AI Generated End
