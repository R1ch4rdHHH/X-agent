// AI Generated Start
import type {
  Datasource,
  LlmActivityResponse,
  ProjectSnapshot,
  ReviewSession,
  SessionsResponse,
  SessionSummary,
  SearchSummaryDoc,
  TrainingCodePayload,
  TrainingRun,
} from "./types";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

function formatApiError(data: unknown, statusText: string): string {
  if (!data || typeof data !== "object") return statusText || "请求失败";
  const d = data as { detail?: unknown; raw?: string };
  if (Array.isArray(d.detail)) {
    return d.detail.map((x) => (typeof x === "object" && x && "msg" in x ? String((x as { msg: string }).msg) : JSON.stringify(x))).join("; ");
  }
  if (d.detail && typeof d.detail === "object") return JSON.stringify(d.detail);
  if (typeof d.detail === "string") return d.detail;
  return d.raw || statusText || "请求失败";
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const isForm = init?.body instanceof FormData;
  const response = await fetch(path, {
    ...init,
    headers: isForm
      ? init?.headers
      : { "Content-Type": "application/json", ...(init?.headers as Record<string, string> | undefined) },
  });
  const text = await response.text();
  let data: unknown = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { raw: text };
  }
  if (!response.ok) {
    throw new ApiError(response.status, formatApiError(data, response.statusText));
  }
  return data as T;
}

export type SnapshotFetchResult<T> = T | { notModified: true; revision: number };

async function requestSnapshot<T>(
  path: string,
  revision?: number,
): Promise<SnapshotFetchResult<T>> {
  const response = await fetch(path, { headers: { Accept: "application/json" } });
  if (response.status === 304) {
    return { notModified: true, revision: revision ?? 0 };
  }
  const text = await response.text();
  let data: unknown = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { raw: text };
  }
  if (!response.ok) {
    throw new ApiError(response.status, formatApiError(data, response.statusText));
  }
  return data as T;
}

export const api = {
  sessions: () => request<SessionsResponse>("/api/sessions"),
  session: (sessionId: string) => request<SessionSummary>(`/api/sessions/${sessionId}`),
  llmActivity: (sessionId: string) => request<LlmActivityResponse>(`/api/sessions/${sessionId}/llm-activity`),
  deleteSession: (sessionId: string) => request(`/api/sessions/${sessionId}`, { method: "DELETE" }),
  datasources: () => request<{ datasources?: Datasource[] }>("/api/datasources"),
  publicConfig: () => request<{ config?: Record<string, unknown> }>("/api/config/public"),
  modelZoo: (opts?: { paradigm?: string; task_type?: string }) => {
    const q = new URLSearchParams();
    if (opts?.paradigm) q.set("paradigm", opts.paradigm);
    if (opts?.task_type) q.set("task_type", opts.task_type);
    const qs = q.toString();
    return request<{ enabled?: boolean; templates?: unknown[]; blocks?: unknown[] }>(
      `/api/model-zoo/templates${qs ? `?${qs}` : ""}`,
    );
  },
  modelZooCatalog: (opts?: { paradigm?: string; excludeAliases?: boolean }) => {
    const q = new URLSearchParams();
    if (opts?.paradigm) q.set("paradigm", opts.paradigm);
    if (opts?.excludeAliases) q.set("exclude_aliases", "true");
    const qs = q.toString();
    return request<{ catalog_v2?: boolean; templates?: unknown[] }>(
      `/api/model-zoo/catalog${qs ? `?${qs}` : ""}`,
    );
  },
  modelZooCatalogDetail: (templateId: string) =>
    request<Record<string, unknown>>(`/api/model-zoo/catalog/${encodeURIComponent(templateId)}`),
  snapshot: (projectId: string, opts?: { mode?: "full" | "poll"; revision?: number }) => {
    const q = new URLSearchParams();
    q.set("mode", opts?.mode ?? "poll");
    if (opts?.revision != null) q.set("revision", String(opts.revision));
    return requestSnapshot<ProjectSnapshot>(
      `/api/projects/${projectId}/ui-snapshot?${q.toString()}`,
      opts?.revision,
    );
  },
  snapshotCore: (projectId: string, revision?: number) => {
    const q = revision != null ? `?revision=${revision}` : "";
    return requestSnapshot<ProjectSnapshot>(`/api/projects/${projectId}/snapshot/core${q}`, revision);
  },
  llmJob: (sessionId: string, jobId: string) =>
    request<{ status?: string; result?: unknown; error?: string }>(
      `/api/sessions/${sessionId}/llm-jobs/${jobId}`,
    ),
  advance: (projectId: string) => request(`/api/projects/${projectId}/advance`, { method: "POST" }),
  retryBaselines: (projectId: string) =>
    request(`/api/projects/${projectId}/baselines/retry`, { method: "POST" }),
  runSearch: (projectId: string) => request(`/api/projects/${projectId}/run-search`, { method: "POST" }),
  autoSearch: (projectId: string, maxRounds = 5) =>
    request(`/api/projects/${projectId}/agent-loop/run?max_rounds=${maxRounds}`, { method: "POST" }),
  finishSearch: (projectId: string) => request(`/api/projects/${projectId}/finish-search`, { method: "POST" }),
  cancelTask: (projectId: string) => request(`/api/projects/${projectId}/tasks/cancel`, { method: "POST" }),
  cancelJob: (projectId: string, jobId: string) =>
    request(`/api/projects/${projectId}/agent-loop/jobs/${jobId}/cancel`, { method: "POST" }),
  activeJob: (projectId: string) =>
    request<{ job?: { job_id?: string; status?: string } }>(`/api/projects/${projectId}/agent-loop/jobs/active`),
  reviewSession: (projectId: string) => request<{ session?: ReviewSession }>(`/api/projects/${projectId}/review/session`),
  reviewChat: (projectId: string, message: string) =>
    request<{ messages?: ReviewSession["messages"]; draft?: Record<string, unknown> }>(
      `/api/projects/${projectId}/review/chat`,
      { method: "POST", body: JSON.stringify({ message }) },
    ),
  applyReviewDraft: (projectId: string) =>
    request(`/api/projects/${projectId}/review/apply-draft`, { method: "POST" }),
  continueSearch: (projectId: string, applyDraft = true) =>
    request(`/api/projects/${projectId}/review/continue-search`, {
      method: "POST",
      body: JSON.stringify({ apply_draft: applyDraft }),
    }),
  confirmReview: (projectId: string, applyDraft = true) =>
    request(`/api/projects/${projectId}/review/confirm`, {
      method: "POST",
      body: JSON.stringify({ apply_draft: applyDraft }),
    }),
  ackReview: (projectId: string, applyDraft = true) =>
    request(`/api/projects/${projectId}/ack-review`, {
      method: "POST",
      body: JSON.stringify({ apply_draft: applyDraft }),
    }),
  challengeLatest: (projectId: string) =>
    request<{ challenges?: unknown[]; auto_fixable?: boolean; delta?: unknown }>(
      `/api/projects/${projectId}/challenge/latest`,
    ),
  challengeRefresh: (projectId: string) =>
    request(`/api/projects/${projectId}/challenge`, { method: "POST" }),
  taskSpec: (projectId: string) => request<{ task_spec?: unknown }>(`/api/projects/${projectId}/task_spec`),
  putTaskSpec: (projectId: string, taskSpec: unknown) =>
    request(`/api/projects/${projectId}/task_spec`, { method: "PUT", body: JSON.stringify({ task_spec: taskSpec }) }),
  manifest: (projectId: string) => request<{ manifest?: unknown }>(`/api/projects/${projectId}/manifest`),
  directivesLatest: (projectId: string) => request(`/api/projects/${projectId}/directives/latest`),
  experimentGraph: (projectId: string) => request(`/api/projects/${projectId}/experiment-graph`),
  experiments: (projectId: string) => request<{ experiments?: TrainingRun[] }>(`/api/projects/${projectId}/experiments`),
  trainingCode: (sessionId: string, runId: string) =>
    request<TrainingCodePayload>(`/api/sessions/${sessionId}/runs/${runId}/training-code`),
  searchSummary: (projectId: string) =>
    request<{ summary?: SearchSummaryDoc }>(`/api/projects/${projectId}/search-summary`),
  generateSearchSummary: (projectId: string) =>
    request<{ summary?: SearchSummaryDoc }>(`/api/projects/${projectId}/search-summary/generate`, {
      method: "POST",
    }),
  sessionLogs: (sessionId: string) => request<{ log?: string; lines?: string[] }>(`/api/sessions/${sessionId}/logs`),
  runLogs: (sessionId: string, runId: string, offset = 0, full = false) =>
    request<{ log?: string; offset?: number; done?: boolean }>(
      `/api/sessions/${sessionId}/runs/${runId}/logs?offset=${offset}${full ? "&full=1" : ""}`,
    ),
  llmTraces: (sessionId: string) => request<{ traces?: unknown[] }>(`/api/sessions/${sessionId}/llm-traces`),
  codeDiff: (projectId: string, experimentId: string) =>
    request(`/api/projects/${projectId}/experiments/${experimentId}/code-diff`),
  importableSessions: () =>
    request<{ sessions?: Array<Record<string, unknown>> }>("/api/sessions/importable"),
  createFromImport: (sourceSessionId: string, opts?: { displayName?: string }) =>
    request<Record<string, unknown>>("/api/sessions/from-import", {
      method: "POST",
      body: JSON.stringify({
        source_session_id: sourceSessionId,
        display_name: opts?.displayName,
      }),
    }),
  createFromPath: (
    datasetPath: string,
    opts?: {
      displayName?: string;
      model_paradigm?: string;
      task_family?: string;
      preferred_template_id?: string;
    },
  ) =>
    request<Record<string, unknown>>("/api/sessions/from-path", {
      method: "POST",
      body: JSON.stringify({
        dataset_path: datasetPath,
        display_name: opts?.displayName,
        model_paradigm: opts?.model_paradigm,
        task_family: opts?.task_family,
        preferred_template_id: opts?.preferred_template_id,
      }),
    }),
  createFromDataset: (
    datasetPath: string,
    opts?: {
      displayName?: string;
      model_paradigm?: string;
      task_family?: string;
      preferred_template_id?: string;
    },
  ) =>
    request<Record<string, unknown>>("/api/sessions/from-dataset", {
      method: "POST",
      body: JSON.stringify({
        dataset_path: datasetPath,
        display_name: opts?.displayName,
        model_paradigm: opts?.model_paradigm,
        task_family: opts?.task_family,
        preferred_template_id: opts?.preferred_template_id,
      }),
    }),
  baselines: (projectId: string) =>
    request<{ baselines?: unknown[] }>(`/api/projects/${projectId}/baselines`),
  generateBaselines: (projectId: string) =>
    request<{ baselines?: unknown[] }>(`/api/projects/${projectId}/baselines/generate`, { method: "POST" }),
  generateManifest: (projectId: string) =>
    request<Record<string, unknown>>(`/api/projects/${projectId}/manifest/generate`, { method: "POST" }),
  datasetProfile: (projectId: string) =>
    request<{ layout?: Record<string, unknown>; source?: Record<string, unknown> }>(
      `/api/projects/${projectId}/dataset/profile`,
    ),
  datasetContract: (projectId: string) =>
    request<{ contract?: Record<string, unknown> }>(`/api/projects/${projectId}/dataset/contract`),
  putDatasetContract: (projectId: string, contract: Record<string, unknown>) =>
    request<{ status: string }>(`/api/projects/${projectId}/dataset/contract`, {
      method: "PUT",
      body: JSON.stringify({ contract }),
    }),
  draftDatasetContract: (projectId: string, userNote = "") =>
    request<Record<string, unknown>>(`/api/projects/${projectId}/dataset/contract/draft`, {
      method: "POST",
      body: JSON.stringify({ user_note: userNote }),
    }),
  validateDatasetContract: (projectId: string) =>
    request<Record<string, unknown>>(`/api/projects/${projectId}/dataset/contract/validate`, {
      method: "POST",
    }),
  createFromDatasource: (body: Record<string, unknown>) =>
    request<Record<string, unknown>>("/api/sessions/from-datasource", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  createUpload: (form: FormData) => request<Record<string, unknown>>("/api/sessions", { method: "POST", body: form }),
  analyzeIntent: (sessionId: string, body: Record<string, string>) =>
    request<Record<string, unknown>>(`/api/sessions/${sessionId}/intent/analyze`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  confirmIntent: (sessionId: string, profile: unknown) =>
    request<Record<string, unknown>>(`/api/sessions/${sessionId}/intent`, {
      method: "PUT",
      body: JSON.stringify({ profile }),
    }),
  generateTaskSpec: (sessionId: string) =>
    request<Record<string, unknown>>(`/api/sessions/${sessionId}/task-spec/generate`, { method: "POST" }),
};
// AI Generated End
