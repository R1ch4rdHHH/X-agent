// AI Generated Start
import { useEffect, useRef } from "react";

/** SSE revision stream — triggers callback when project UI state may have changed (P2). */
export function useUiSnapshotEvents(
  sessionId: string | undefined,
  onRevision: (revision: number) => void,
  enabled = true,
) {
  const onRevisionRef = useRef(onRevision);
  onRevisionRef.current = onRevision;

  useEffect(() => {
    if (!sessionId || !enabled) return;
    const url = `/api/projects/${encodeURIComponent(sessionId)}/ui-events`;
    const es = new EventSource(url);
    es.onmessage = (ev) => {
      try {
        const data = JSON.parse(ev.data) as { revision?: number };
        if (typeof data.revision === "number") {
          onRevisionRef.current(data.revision);
        }
      } catch {
        /* ignore malformed */
      }
    };
    es.onerror = () => {
      es.close();
    };
    return () => es.close();
  }, [sessionId, enabled]);
}
// AI Generated End
