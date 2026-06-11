# M12 监控、日志与安全

## 职责

横切：结构化日志、Prometheus 指标、生成代码 AST 安全扫描。

## 日志（structlog）

- JSON 行输出到 `logs/{date}/xagent.jsonl`
- 每个模块 bind `module=M4`, `project_id`, `experiment_id`

## Prometheus 指标

| 指标名 | 类型 | 说明 |
|--------|------|------|
| `xagent_gpu_utilization` | Gauge | nvidia-smi |
| `xagent_queue_depth` | Gauge | M7 |
| `xagent_experiment_duration_seconds` | Histogram | M8 |
| `xagent_experiments_total` | Counter | label: status |
| `xagent_llm_requests_total` | Counter | label: module |

暴露：`monitoring.prometheus_port`（默认 9090）

## 安全拦截器

### 时机

M4 生成代码后、入队前：`scan_code(bundle_path)`

### AST 规则

- 禁止 import：`os`, `subprocess`, `sys`, `socket`, ...
- 禁止调用：`eval`, `exec`, `__import__`, `open`（可配置白名单读 task 数据路径）

### 失败

- 标记实验 `failed_error`，`error_log=AST_SECURITY_VIOLATION`
- 事件通知 M6c

### 交付物校验（ADR-012）

- M9 `register_model` / `promote` 前检查 `model_bundle/requirements.txt` 存在且为 pin 格式
- 失败码 `BUNDLE_INCOMPLETE`

## 接口

```python
def scan_code(path: str) -> list[SecurityViolation]
def setup_logging(config) -> None
def start_metrics_server(port: int) -> None
```

## 测试要点

- `import os` 样本 → 检出
- 干净 train.py → 通过

## 依赖

被 M4、M7、主进程启动钩子调用
