# M9 模型仓库与上线

## 职责

注册实验产物、晋升生产、生成模型卡片、启动简易推理服务。

## 存储布局

```text
model_registry/
  candidates/{project_id}/{experiment_id}/
    model_bundle/              # ADR-012：完整拷贝自 M8 artifact
      model.pt | model.pkl
      requirements.txt         # 必填
      environment.lock.json
      manifest.json
      metrics.json
      model_card.md
  production/{project_id}/
    current -> symlink experiment_id
    model_bundle/              # 晋升时同上，loop_kind=task_final
    serve/
```

可选 MinIO：配置项 `storage.model_registry_backend: local|minio`。

## 接口

### register_model

- 从 M8 `artifacts/.../model_bundle/` **整包**复制到 `candidates/`（校验含 `requirements.txt`）
- 更新 `environment.lock.json` 的 `loop_kind`（`inner_loop_best` 或 `task_final`）
- 自动生成 **model_card.md**（含依赖摘要：requirements 前几行 + 版本锁信息）

### promote_to_production

- 标记 `production/current`
- 生成 FastAPI `predict.py` 桩：
  - `POST /predict` 接收 JSON 特征
  - 加载 `model.pt`
- 启动 uvicorn 动态端口（9000+），返回 `deployment_url`

### deploy_model（对外）

`deploy_model(experiment_id) -> str`

## 模型卡片模板（Markdown）

- 业务目标（来自 business_intent）
- 训练数据与指标
- 已知局限（来自 M5b challenges 若存在）
- 版本与 experiment_id

## 测试要点

- register 后 `model_bundle/requirements.txt` 存在且为 pin 格式
- 无 requirements → 拒绝 register
- promote 后 `/predict` 返回 200（smoke），serve 环境建议 `pip install -r requirements.txt`

## 依赖

- M8 artifacts, M1 task_spec, M10 experiment 元数据
