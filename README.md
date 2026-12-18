# Pronoia

面向 AI 训练与推理 RoCEv2 网络的**发送端每 QP 拥塞控制**（开题报告研究内容一）。它分两个模块：流启动前注入一次先验，把起步速率设为 $C\cdot S/B$；之后用一个只依赖 ACK 时间戳与 ECN 的闭环纠正误差。交换机零改造，控制律的数值常数全部有文献出处。

本仓库包含设计文档、参考实现、部署与实验脚本、全部验证结果与报告；SimAI 中的实现在 fork SimAI-Sender 与 ns-3-alibabacloud-e2e 的 `pronoia` 分支上。SimAI 平台本身不在这里：部署时把补丁打到你的 SimAI-E2E 检出的工作区（不提交），用完还原。

![架构](docs/figures/architecture.svg)

## 文档地图

| 读什么 | 回答什么 |
|---|---|
| [HANDOFF.md](HANDOFF.md) | 现在做到哪、下一步、等用户决定什么（一页） |
| [docs/plan.md](docs/plan.md) | 全部任务 T1–T10 与状态（唯一的任务编号） |
| [docs/decisions.md](docs/decisions.md) | 用户决定 U1–U8（原 Q1–Q7 与工作方式） |
| [docs/platform.md](docs/platform.md) | SimAI 平台、拓扑、训推负载、指标、Pronoia 测什么（一页纸） |
| [docs/design-overview.md](docs/design-overview.md)、[docs/architecture.md](docs/architecture.md)、[docs/workflow.md](docs/workflow.md) | 算法设计（设计取舍 D1–D6）、代码落点、流程 |
| [docs/experiments.md](docs/experiments.md) | 实验的场景依据（设计实验前必读的主环境文档） |
| [docs/deploy.md](docs/deploy.md) | 部署、检查、实验、撤销 |
| [reports/README.md](reports/README.md) | 各报告的内容索引 |
| [src/reference/pronoia.py](src/reference/pronoia.py) ↔ [src/simai/pronoia_core.cc](src/simai/pronoia_core.cc) | 算法代码：参考实现与 SimAI C++（`simai/tests/ref_vs_trace.py` 逐批核对两者一致） |
| [docs/history.md](docs/history.md) | 2026-12-18 之前的完整交接记录（冻结） |

## 在你的机器上部署与验证

详见 [docs/deploy.md](docs/deploy.md)。第一次建环境时的任务提示词已归档在 `archive/docs/onsite-claude-prompt.md`；现在每个会话先读 [CLAUDE.md](CLAUDE.md) 与 [HANDOFF.md](HANDOFF.md)。

```bash
# 推敲环境：~/research/projects/SimAI-Pronoia/{Pronoia, network-sim}，与课题主环境 ~/research/projects/network-sim 同级、分开（准备步骤见 docs/deploy.md 第 0 节）
cd ~/research/projects/SimAI-Pronoia/Pronoia
deploy/deploy.sh                          # 旁边 network-sim 的 SimAI 与 ns-3 切到 pronoia 分支 + 编译
deploy/check.sh --infer                   # 确定性、基线不变、Pronoia 与已验证结果逐流相同
deploy/run.sh rc1-pronoia-incast          # 也可以是 rc1-pronoia-train / rc1-pronoia-infer
deploy/undeploy.sh --build                # 还原
```

`network-sim` 是 SimAI-E2E 的独立递归克隆，与主环境的最新提交一致而不是整目录复制（`pronoia` 分支从 SimAI-Sender `8d4d801`、ns-3-alibabacloud-e2e `2d84199` 开出，SimAI-E2E `888f941`）。实验输出写到本仓库的 `runs/`。

## 目录

| 路径 | 内容 |
|---|---|
| `CLAUDE.md`、`HANDOFF.md` | 现场 Claude 的硬规则；进度交接 |
| `docs/` | 计划、决定、平台一页纸、设计概述、架构、流程、部署手册、实验依据、历史记录；`figures/` 图 |
| `src/reference/pronoia.py` | 参考实现（无依赖，约 110 行） |
| `src/simai/pronoia_core.cc` | `pronoia` 分支中与算法有关的全部代码，汇总供阅读（不参与编译，`make_core.py` 生成） |
| `src/simai/FIX-034-draft.md` | 若以后并入 SimAI，SimAI-E2E 中 `docs/simai-fixes.md` 的登记草稿 |
| `simai/configs/` | `pronoia.conf`（ECN 同基线）、`pronoia-ecn-halfbdp.conf`（$K_{min}=0.5$ BDP） |
| `simai/experiments/` | 实验规格（每个目录有 README：场景对应、复现命令）：`rc1-pronoia-{incast,train,infer}` 初步验证，`-fair*`、`-conv*`、`-diag` 公平收敛，`-step3`、`-base05`、`-rev` T3/T4 |
| `simai/analysis/` | 指标（`rc1_pronoia.py`、`step3.py` 实际时间 + 含包头理想时间）、逐项对照基线（`verdict.py`）、插桩分析（`trace.py`、`kv_trace.py`、`revdelay.py`） |
| `simai/tests/` | `ref_vs_trace.py`：SimAI 插桩与参考实现逐批对照 |
| `deploy/` | `deploy.sh`、`check.sh`、`run.sh`、`undeploy.sh`；`expected.txt` 已验证运行的指纹 |
| `archive/` | 停用的微模型与结果（2026-12-17 起结论一律来自 SimAI）、第一次建环境的任务提示词 |
| `results/simai/` | SimAI 结果表 |
| `reports/` | 按日期的报告，索引见 `reports/README.md` |
| `runs/` | `deploy/run.sh` 的输出（raw 不入库） |

## 状态

见 [HANDOFF.md](HANDOFF.md)（当前）与 [docs/plan.md](docs/plan.md)（全部任务）。
