// AI Generated Start
export const STATUS_LABELS: Record<string, string> = {
  queued: "排队",
  running: "训练中",
  succeeded: "成功",
  failed_error: "失败",
  failed_oom: "OOM",
  pending: "待运行",
};

export const WF_LABELS: Record<string, string> = {
  init: "初始化",
  awaiting_intent: "业务意图",
  task_define: "任务定义",
  baselining: "基线",
  searching: "搜索中",
  optimizing: "优化",
  task_review: "审查",
  task_revise: "修订",
  final_eval: "终评",
  completed: "已完成",
  paused: "已暂停",
};

export const SOURCE_LABELS: Record<string, string> = {
  datasource_file: "服务器文件",
  datasource_db: "服务器数据库",
  database: "数据库",
  upload: "本地上传",
  local_path: "服务器路径",
};

export const PAGE_META: Record<string, { title: string; desc: string }> = {
  launch: { title: "Mission Control", desc: "新建、恢复与处理异常 Run" },
  dashboard: { title: "Command Center", desc: "任务态势屏、异常队列与最近产物" },
  projects: { title: "Projects", desc: "全部实验会话" },
  "projects-new": { title: "新建 Run", desc: "创建实验会话、确认意图与 Task Spec" },
  runs: { title: "Run Workbench", desc: "Agent Map、Action Dock 与 Console Drawer" },
  data: { title: "Data Vault", desc: "数据资产、数据探针与 Feature Pipeline" },
  settings: { title: "设置", desc: "服务配置（脱敏只读）" },
  "model-zoo": { title: "Model Foundry", desc: "模板、积木、Spec Preview 与变异算子" },
};
// AI Generated End
