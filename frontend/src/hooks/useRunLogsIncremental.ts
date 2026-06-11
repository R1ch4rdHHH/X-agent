// AI Generated Start
import { useQuery } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { api } from "../lib/api";

/** Incremental run log polling (offset tail, no full=1). */
export function useRunLogsIncremental(
  sessionId: string,
  runId: string | null | undefined,
  enabled: boolean,
  refetchInterval: number | false = false,
) {
  const offsetRef = useRef(0);
  const bufferRef = useRef("");

  useEffect(() => {
    offsetRef.current = 0;
    bufferRef.current = "";
  }, [sessionId, runId]);

  return useQuery({
    queryKey: ["run-logs", sessionId, runId],
    queryFn: async () => {
      if (!runId) return { log: "", offset: 0, done: true };
      const res = await api.runLogs(sessionId, runId, offsetRef.current, false);
      const chunk = res.log || "";
      if (offsetRef.current <= 0) {
        bufferRef.current = chunk;
      } else if (chunk) {
        bufferRef.current += chunk;
      }
      if (typeof res.offset === "number") {
        offsetRef.current = res.offset;
      }
      return { ...res, log: bufferRef.current };
    },
    enabled: Boolean(sessionId && runId && enabled),
    refetchInterval,
  });
}
// AI Generated End
