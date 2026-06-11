// AI Generated Start
export type WorkflowState =
  | "init"
  | "awaiting_intent"
  | "task_define"
  | "manifest_ready"
  | "baselining"
  | "searching"
  | "optimizing"
  | "task_review"
  | "task_revise"
  | "final_eval"
  | "completed"
  | string;

export type SessionSummary = {
  session_id: string;
  display_name?: string;
  source?: string;
  workflow_state?: WorkflowState;
  category?: string;
  pending_task?: { type?: string; label?: string; phase?: string; job_id?: string; started_at?: string };
  baseline_running?: boolean;
  experiments_active?: number;
  best_primary_score?: number | string | null;
  budget_used?: number;
  budget_total?: number;
  updated_at?: string;
  activity_log?: string;
  progress?: Record<string, unknown>;
  training_runs?: TrainingRun[];
  search_rounds?: SearchRound[];
  experiment_graph?: { nodes?: unknown[]; edges?: unknown[]; rounds?: unknown[] };
  review_session?: ReviewSession;
  baselines?: { total?: number; done?: number; items?: BaselineItem[] };
  manifest?: unknown;
  task_spec?: unknown;
  has_task_spec?: boolean;
  has_manifest?: boolean;
  summary?: unknown;
  final_summary?: SearchSummaryDoc | unknown;
  search_summary?: SearchSummaryDoc;
  checklist?: unknown[];
  current_task?: unknown;
  failure_diagnostics?: Array<{ signature?: string; count?: number; target_tab?: string }>;
  review?: { round_review_waiting?: boolean };
};

export type TrainingRun = {
  experiment_id?: string;
  runner_type?: string;
  status?: string;
  primary_score?: number | string | null;
  metrics_json?: string | Record<string, unknown> | null;
  search_round?: number;
  round_id?: number | string | null;
  directive_id?: string;
  created_at?: string;
  error_log?: string;
};

export type SearchRound = {
  round?: number;
  round_id?: number;
  at?: string;
  started_at?: string;
  finished_at?: string;
  proposal_brief?: string;
  round_summary?: string;
  action?: string;
  experiment_ids?: string[];
};

export type BaselineItem = {
  id?: string;
  label?: string;
  status?: string;
  experiment_id?: string;
};

export type SessionsResponse = {
  active?: SessionSummary[];
  completed?: SessionSummary[];
};

export type Datasource = {
  id: string;
  type?: string;
  label?: string;
  description?: string;
  path?: string;
  host?: string;
  default_table?: string;
};

export type SnapshotAction = {
  id: string;
  label: string;
  enabled: boolean;
  target_tab?: WorkbenchTab;
  command?: string | null;
};

export type SectionProgress = {
  id: string;
  label: string;
  status: string;
  progress_pct?: number | null;
  message?: string;
  phase?: string;
  iteration?: { current?: number; total?: number };
};

export type MissionEvent = {
  event_id?: string;
  kind?: string;
  section?: string;
  status?: string;
  message?: string;
  ts?: string;
};

export type AttentionItem = {
  kind?: string;
  severity?: string;
  message?: string;
  target_tab?: WorkbenchTab;
};

export type ProjectSnapshot = {
  schema_version?: number;
  revision?: number;
  snapshot_mode?: string;
  project_id: string;
  session?: SessionSummary & Record<string, unknown>;
  mission?: {
    display_name?: string;
    workflow_state?: WorkflowState;
    state?: string;
    active_experiments?: number;
    budget_used?: number;
    budget_total?: number;
    best_primary_score?: number | string | null;
  };
  sections?: SectionProgress[];
  actions?: {
    locked?: boolean;
    primary?: SnapshotAction;
    can_advance?: boolean;
    can_run_search?: boolean;
    can_auto_search?: boolean;
    can_finish_search?: boolean;
    can_review?: boolean;
    search_blocked_reason?: string | null;
    review_required?: boolean;
  };
  attention_queue?: AttentionItem[];
  events?: MissionEvent[];
  queue?: {
    backend?: string;
    worker_online?: boolean | null;
    fallback_inprocess?: boolean;
    stale_pending_sec?: number;
  };
  job?: {
    job_id?: string;
    status?: string;
    backend?: string;
    label?: string;
    phase?: string;
    max_rounds?: number;
    error?: string;
  } | null;
  active_job?: {
    job_id?: string;
    status?: string;
    backend?: string;
    label?: string;
    phase?: string;
    max_rounds?: number;
    error?: string;
  } | null;
  last_failed_job?: {
    job_id?: string;
    status?: string;
    error?: string;
    updated_at?: string;
  } | null;
  artifacts?: Record<string, boolean>;
  failure_diagnostics?: AttentionItem[];
};

export type ReviewMessage = { role?: string; content?: string };
export type ReviewSession = { messages?: ReviewMessage[]; draft?: Record<string, unknown> };

export type WorkbenchTab = "overview" | "experiments" | "review" | "artifacts" | "logs" | "traces";
export type ArtifactSubTab = "training-code" | "summary" | "manifest" | "baselines" | "config";

export type TrainingCodePayload = {
  project_id?: string;
  experiment_id?: string;
  runner_type?: string;
  code_bundle_path?: string | null;
  code_snapshot?: string | null;
  runner_script_path?: string | null;
  model_structure?: string;
  dsl_yaml?: string;
  files?: Record<string, string>;
  weights_retained?: boolean;
  in_topn_weights?: boolean;
};

export type SearchSummaryDoc = {
  status?: string;
  generated_at?: string;
  trace_count?: number;
  title?: string;
  markdown?: string;
  error?: string | null;
};

export type LlmActivity = {
  status?: string;
  module?: string;
  label?: string;
  token_count?: number;
  char_count?: number;
  preview?: string;
  started_at?: string;
  updated_at?: string;
};

export type LlmActivityResponse = {
  session_id: string;
  active: boolean;
  activity?: LlmActivity | null;
  pending_task?: { label?: string; phase?: string; type?: string } | null;
};

export type AppRoute =
  | { name: "launch" }
  | { name: "dashboard" }
  | { name: "projects" }
  | { name: "create-run"; datasourceId?: string }
  | {
      name: "workbench";
      sessionId: string;
      tab: WorkbenchTab;
      artifactSub?: ArtifactSubTab;
      activeRunId?: string;
      artifactFocus?: "code" | "structure";
    }
  | { name: "data" }
  | { name: "settings" }
  | { name: "model-zoo" };
// AI Generated End
