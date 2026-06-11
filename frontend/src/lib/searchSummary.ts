// AI Generated Start
import type { SearchSummaryDoc } from "./types";

export function resolveSearchSummaryDoc(source: unknown): SearchSummaryDoc | null {
  if (!source || typeof source !== "object") return null;
  const wrap = source as { summary?: SearchSummaryDoc };
  if (wrap.summary && typeof wrap.summary === "object") return wrap.summary;
  return source as SearchSummaryDoc;
}

export function summaryMarkdown(doc: SearchSummaryDoc | null | undefined): string | null {
  if (!doc) return null;
  const md = doc.markdown;
  return typeof md === "string" && md.trim() ? md : null;
}
// AI Generated End
