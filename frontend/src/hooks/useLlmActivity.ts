// AI Generated Start
import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";

export function useLlmActivity(sessionId: string | undefined, enabled: boolean) {
  return useQuery({
    queryKey: ["llm-activity", sessionId],
    queryFn: () => api.llmActivity(sessionId!),
    enabled: Boolean(sessionId && enabled),
    refetchInterval: enabled ? 1000 : false,
  });
}
// AI Generated End
