# Model Bundle Schema（ADR-012）

每次**实验成功**及每个 **loop / 任务最终输出**的模型交付物均采用统一目录 `model_bundle/`。

## 目录结构（必填项标 *）

```text
model_bundle/
  model.pt *          # runner_type=nn；或 model.pkl / model.json（ml）
  requirements.txt *  # pip 固定版本，每行 package==version
  environment.lock.json *
  manifest.json *
  metrics.json        # 复制自 artifact，便于审计
  model_card.md       # M9 生成，loop 终点推荐包含
  logs.txt            # 可选，截断摘要
```

## requirements.txt

- **来源**：M8 沙箱训练成功后 `pip freeze` 过滤（仅保留与训练/推理相关包，实现期可白名单过滤 `pip`/`setuptools` 等）。
- **格式**：`package==version`，禁止未 pin 的 `>=` 作为最终交付物。
- **与 M4**：NN 的 `code_bundle/requirements.txt` 为模板；**以 M8 产出为准**覆盖写入 `model_bundle/`。

## environment.lock.json

```json
{
  "xagent_version": "0.1.0",
  "xagent_git_sha": "abc123",
  "sandbox_env": "xagent-sandbox",
  "sandbox_env_revision": "2025-05-22",
  "python_version": "3.10.12",
  "runner_type": "nn",
  "task_spec_version": 3,
  "experiment_id": "exp_xxx",
  "project_id": "proj_yyy",
  "created_at": "2025-05-22T12:00:00Z",
  "loop_kind": "experiment | inner_loop_best | task_final"
}
```

| 字段 | 说明 |
|------|------|
| `loop_kind` | `experiment`：单次实验；`inner_loop_best`：内层一轮最优；`task_final`：任务/项目完成或晋升生产 |
| `sandbox_env_revision` | 对应 `environments/xagent-sandbox/conda-lock.yml` 或镜像 digest |

## manifest.json

```json
{
  "experiment_id": "exp_xxx",
  "directive_id": 24,
  "runner_type": "nn",
  "dsl_hash": "sha256:...",
  "primary_score": 0.82,
  "artifact_paths": {
    "model": "model.pt",
    "requirements": "requirements.txt"
  }
}
```

## 触发时机

| 时机 | 模块 | loop_kind |
|------|------|-----------|
| M8 训练成功 | M8 | `experiment` |
| M11 内层阶段选出 best | M11 → M9 | `inner_loop_best` |
| FINAL_EVAL / COMPLETED / promote | M9 | `task_final` |

## 校验（M12 / CI）

- 注册或晋升前检查 `requirements.txt` 存在且非空、至少包含 `torch` 或 `xgboost` 等主依赖（按 runner_type）。
- 缺文件 → `BUNDLE_INCOMPLETE`，不进入 M9 production。

## 版本管理（仓库级）

```text
X-agent/
  VERSION                    # 平台 semver
  environments/
    xagent-sandbox/
      environment.yml
      conda-lock.yml         # revision 来源
  pyproject.toml             # 平台依赖（开发/编排），与交付 requirements 分离
```

平台依赖（M7/M11/FastAPI）**不**混入实验 `model_bundle/requirements.txt`，除非该包被训练脚本 import。
