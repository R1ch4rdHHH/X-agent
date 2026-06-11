# 测试策略

## 1. 金字塔

| 层级 | 占比 | 范围 |
|------|------|------|
| 单元 | 60% | M1b, M4 编译, M6d 规则, M10 store, M12 AST |
| 集成 | 30% | A/B/C 检查点，Mock LLM/M8 |
| E2E | 10% | 小数据集完整流程（需 GPU） |

## 2. Mock 策略

| 依赖 | Mock 方式 |
|------|-----------|
| LLM | `fixtures/llm_responses/*.yaml` 固定返回 |
| GPU/M8 | `FakeSandbox` 写固定 metrics.json |
| nvidia-smi | 环境变量 `XAGENT_MOCK_GPU=1` |
| Optuna | 临时目录 `tmp_path` study |

## 3. 各模块测试要点

### M1

- 探针：泄露列、高基数、不平衡阈值
- M1c：输出符合 `task_spec.schema.md`
- 版本修订：delta 合并

### M3/M4

- 合法/非法 DSL fixture
- 拓扑排序与 skip forward
- dry_run 30s 超时

### M6

- 空历史、高失败率、预算耗尽、停滞 10 轮
- 仲裁规则表驱动测试（参数化）

### M7/M8

- 队列优先级
- 超时 kill、OOM 字符串检测

### M10

- 分区 append、跨日 read、get_best
- FAISS：`search_similar_insights` 与固定 embedding fixture 排序正确（ADR-011）

### M11

- 状态转移表全覆盖（非法转移拒绝）

## 4. CI 建议（实现期）

```yaml
# .github/workflows/test.yml 草案
jobs:
  unit:
    runs-on: ubuntu-latest
    steps: pytest tests/unit -m "not gpu"
  integration:
    runs-on: ubuntu-latest
    steps: pytest tests/integration
  gpu:e2e:  # 可选 nightly
    runs-on: [self-hosted, gpu]
    steps: pytest tests/e2e -m gpu
```

## 5. fixture 数据

`tests/fixtures/data/`：

- `churn_small.csv`（5k 行，不平衡）
- `leakage_bad.csv`（含 customer_id 高相关）
- `regression_tiny.csv`

## 6. 覆盖率目标

- 核心：`M6d`, `M10`, `M4`, `M1b` ≥ 80%
- LLM 模块：以 contract test 为主，不追求行覆盖

## 7. 人工验收清单

- [ ] 对话 5 轮内生成合理 cost_matrix
- [ ] 实验列表指标与 logs 一致
- [ ] promote 后 predict 可用
- [ ] 实验 artifact 含 pin 版 requirements.txt（ADR-012）
- [ ] TASK_REVIEW 报告在前端可见
