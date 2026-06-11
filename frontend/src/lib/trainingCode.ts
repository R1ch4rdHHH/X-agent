// AI Generated Start
import type { TrainingCodePayload } from "./types";

export function formatTrainingCodeForDisplay(payload?: TrainingCodePayload | null): string {
  if (!payload?.files) return "";
  const order = ["model.py", "train.py", "runner.py", "model_structure.txt", "model_dsl.yaml"];
  const names = [...order, ...Object.keys(payload.files).filter((k) => !order.includes(k))];
  const seen = new Set<string>();
  const parts: string[] = [];
  for (const name of names) {
    if (seen.has(name) || !payload.files?.[name]) continue;
    seen.add(name);
    parts.push(`# === ${name} ===\n${payload.files[name]}`);
  }
  if (payload.model_structure && !payload.files["model_structure.txt"]) {
    parts.unshift(`# === model_structure ===\n${payload.model_structure}`);
  }
  if (payload.dsl_yaml && !payload.files["model_dsl.yaml"]) {
    parts.push(`# === dsl.yaml ===\n${payload.dsl_yaml}`);
  }
  return parts.join("\n\n");
}

export function trainingCodeLinks(payload?: TrainingCodePayload | null) {
  const links: Array<{ label: string; path: string }> = [];
  if (payload?.code_snapshot) links.push({ label: "code_snapshot 目录", path: payload.code_snapshot });
  if (payload?.code_bundle_path) links.push({ label: "代码目录", path: payload.code_bundle_path });
  if (payload?.runner_script_path) links.push({ label: "Runner 脚本", path: payload.runner_script_path });
  return links;
}
// AI Generated End
