# Pronoia

> **本分支 `pronoia-closed-loop`**（2026-12-22）：只有闭环的 Pronoia，面向 AI 训练，没有先验。算法见 [docs/design-overview.md](docs/design-overview.md)，代码见 [docs/code-map.md](docs/code-map.md)，精简过程和数据见 [simai/experiments/rc1-loop-steps/README.md](simai/experiments/rc1-loop-steps/README.md)。C++ 在 SimAI-Sender 与 ns-3-alibabacloud-e2e 的同名分支。下文写的是带先验的主线版本，未随本分支改。

面向 AI 训练与推理 RoCEv2 网络的**发送端每 QP 拥塞控制**（开题报告研究内容一）。它分两个模块：流启动前注入一次先验，把起步速率设为 $C\cdot S/B$；之后用一个只依赖 ACK 时间戳与 ECN 的闭环纠正误差。交换机零改造，控制律的数值常数全部有文献出处。

本仓库包含设计文档、参考实现、部署与实验脚本、全部验证结果与报告；SimAI 中的实现在 fork SimAI-Sender 与 ns-3-alibabacloud-e2e 的 `pronoia` 分支上（[docs/code-map.md](docs/code-map.md)）。SimAI 平台本身不在这里：部署时把推敲检出切到 `pronoia` 分支并编译，用完切回。

![架构](docs/figures/architecture.svg)

## 文档地图

每次会话先读 [CLAUDE.md](CLAUDE.md)（规则）与 [HANDOFF.md](HANDOFF.md)（当前状态）。全部文档的用途与读者见 [docs/README.md](docs/README.md)；任务 [docs/plan.md](docs/plan.md)，决定 [docs/decisions.md](docs/decisions.md)，平台一页纸 [docs/platform.md](docs/platform.md)，代码地图 [docs/code-map.md](docs/code-map.md)。

## 在你的机器上部署与验证

详见 [docs/deploy.md](docs/deploy.md)。第一次建环境时的任务提示词已归档在 `archive/docs/onsite-claude-prompt.md`；现在每个会话先读 [CLAUDE.md](CLAUDE.md) 与 [HANDOFF.md](HANDOFF.md)。

```bash
# 推敲环境：~/research/projects/SimAI-Pronoia/{Pronoia, network-sim}，与课题主环境 ~/research/projects/network-sim 同级、分开（准备步骤见 docs/deploy.md 第 0 节）
cd ~/research/projects/SimAI-Pronoia/Pronoia
deploy/deploy.sh                          # 旁边 network-sim 的 SimAI 与 ns-3 切到 pronoia 分支 + 编译
deploy/check.sh --infer                   # 确定性、基线不变、Pronoia 与已验证结果逐流相同
deploy/run.sh rc1-pronoia-incast          # 实验 id 见 simai/experiments/，新实验按 docs/naming.md 命名
deploy/undeploy.sh --build                # 还原
```

`network-sim` 是 SimAI-E2E 的独立递归克隆，与主环境的最新提交一致而不是整目录复制（`pronoia` 分支从 SimAI-Sender `8d4d801`、ns-3-alibabacloud-e2e `2d84199` 开出，SimAI-E2E `888f941`）。实验输出写到本仓库的 `runs/`。

## 目录

| 路径 | 内容 |
|---|---|
| `CLAUDE.md`、`HANDOFF.md` | 现场 Claude 的硬规则；进度交接 |
| `docs/` | 见 [docs/README.md](docs/README.md)；`figures/` 图 |
| `src/reference/pronoia.py` | 参考实现（无依赖，约 110 行） |
| `src/simai/FIX-034-draft.md` | 若以后并入 SimAI，SimAI-E2E 中 `docs/simai-fixes.md` 的登记草稿 |
| `simai/configs/` | `pronoia.conf`（ECN 同基线）、`pronoia-ecn-halfbdp.conf`（$K_{min}=0.5$ BDP） |
| `simai/experiments/` | 实验规格（每个目录有 README：场景对应、复现命令）：`rc1-pronoia-{incast,train,infer}` 初步验证，`-fair*`、`-conv*`、`-diag` 公平收敛，`-step3`、`-base05`、`-rev` T3/T4，`-t5` T5；新实验命名 `rc1-<T>-<目的>` |
| `simai/analysis/` | 指标（`rc1_pronoia.py`、`step3.py` 实际时间 + 含包头理想时间）、逐项对照基线（`verdict.py`）、插桩分析（`trace.py`、`kv_trace.py`、`revdelay.py`） |
| `simai/tests/` | `ref_vs_trace.py`：SimAI 插桩与参考实现逐批对照；`coll_prior_check.py`：集合通信 $B$ 的独立核对 |
| `deploy/` | `deploy.sh`、`check.sh`、`run.sh`、`undeploy.sh`；`expected.txt` 已验证运行的指纹 |
| `archive/` | 停用的微模型与结果（2026-12-17 起结论一律来自 SimAI）、第一次建环境的任务提示词 |
| `results/simai/` | SimAI 结果表 |
| `reports/` | 按日期的报告，索引见 `reports/README.md` |
| `runs/` | `deploy/run.sh` 的输出（raw 不入库） |

## 状态

见 [HANDOFF.md](HANDOFF.md)（当前）与 [docs/plan.md](docs/plan.md)（全部任务）。
