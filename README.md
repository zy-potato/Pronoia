# Pronoia

面向 AI 训练与推理 RoCEv2 网络的**发送端每 QP 拥塞控制**（开题报告研究内容一）。它分两个模块：流启动前注入一次先验，把起步速率设为 $C\cdot S/B$；之后用一个只依赖 ACK 时间戳与 ECN 的闭环纠正误差。交换机零改造，控制律只有 4 个常数，全部有文献出处。

本仓库包含设计文档、参考实现、SimAI 实现（补丁）、部署与实验脚本、微模型、全部验证结果与报告。SimAI 平台本身不在这里：部署时把补丁打到你的 SimAI-E2E 检出的工作区（不提交），用完还原。

![架构](docs/figures/architecture.svg)

## 审阅顺序

| # | 读什么 | 回答什么问题 |
|---|---|---|
| 1 | [docs/design-overview.md](docs/design-overview.md) | 问题、约束、思想、控制律、为什么稳定和公平、参数出处 |
| 2 | [docs/architecture.md](docs/architecture.md) | 组件与数据流；代码在 SimAI 中的落点；仓库边界 |
| 3 | [docs/workflow.md](docs/workflow.md) | 每个 ACK 的处理流程；从审阅到正式实验的流程 |
| 4 | [src/reference/pronoia.py](src/reference/pronoia.py) ↔ [src/simai/pronoia_core.cc](src/simai/pronoia_core.cc) | 算法完整代码：Python 参考实现与 SimAI 中的 C++，结构一一对应 |
| 5 | [reports/2026-12-17-final-validation.md](reports/2026-12-17-final-validation.md) | D1–D6 取舍的依据、SimAI 初步验证结果、局限 |
| 6 | [docs/open-questions.md](docs/open-questions.md) | 正式实验前要定的 4 个问题 |

## 在你的机器上部署与验证

详见 [docs/deploy.md](docs/deploy.md)。交给实验机上的 Claude Code 去做时，用 [docs/onsite-claude-prompt.md](docs/onsite-claude-prompt.md) 作为任务提示词（第一次：`mkdir -p ~/research/projects/SimAI-Pronoia && cd ~/research/projects/SimAI-Pronoia && claude --add-dir ~/research/projects/network-sim`，再发提示词文件开头的"启动提示词"，它会自己克隆本仓库、建环境）；本仓库的 [CLAUDE.md](CLAUDE.md) 是它每次会话自动加载的硬规则，[HANDOFF.md](HANDOFF.md) 记录进度。

```bash
# 推敲环境：~/research/projects/SimAI-Pronoia/{Pronoia, network-sim}，与课题主环境 ~/research/projects/network-sim 同级、分开（准备步骤见 docs/deploy.md 第 0 节）
cd ~/research/projects/SimAI-Pronoia/Pronoia
deploy/deploy.sh                          # 补丁打到旁边 network-sim 的 SimAI 与 ns-3 工作区（不提交）+ 编译
deploy/check.sh --infer                   # 确定性、基线不变、Pronoia 与已验证结果逐流相同
deploy/run.sh rc1-pronoia-incast          # 也可以是 rc1-pronoia-train / rc1-pronoia-infer
deploy/undeploy.sh --build                # 还原
```

`network-sim` 是 SimAI-E2E 的独立递归克隆，与主环境的最新提交一致而不是整目录复制（补丁验证于 SimAI-E2E `ce98963`，SimAI-Sender `d855c03`，ns-3-alibabacloud-e2e `2d84199`）。实验输出写到本仓库的 `runs/`。

## 目录

| 路径 | 内容 |
|---|---|
| `CLAUDE.md`、`HANDOFF.md` | 现场 Claude 的硬规则；进度交接 |
| `docs/` | 设计概述、架构、流程、部署手册、待决问题、现场 Claude 任务提示词；`figures/` 图（SVG，流程图另有 Mermaid 源） |
| `src/reference/pronoia.py` | 参考实现（无依赖，约 110 行） |
| `src/simai/patches/` | 可部署的 SimAI 实现：`ns-3-alibabacloud-e2e.patch`、`SimAI-Sender.patch` |
| `src/simai/pronoia_core.cc` | 补丁中与算法有关的全部代码，汇总供阅读（不参与编译） |
| `src/simai/FIX-032-draft.md` | 若以后并入 SimAI，SimAI-E2E 中 `docs/simai-fixes.md` 的登记草稿 |
| `simai/configs/` | `pronoia.conf`（ECN 同基线）、`pronoia-ecn-halfbdp.conf`（$K_{min}=0.5$ BDP） |
| `simai/experiments/` | 三个实验的规格：`rc1-pronoia-incast`、`rc1-pronoia-train`、`rc1-pronoia-infer` |
| `simai/analysis/rc1_pronoia.py` | 指标（沿用 SimAI-E2E 的 S5 定义）、逐 coflow 完成时间、结果指纹 |
| `deploy/` | `deploy.sh`、`check.sh`、`run.sh`、`undeploy.sh`；`expected.txt` 已验证运行的指纹 |
| `microsim/` | 微模型：`pronoia_microsim.py`、D1–D6 取舍实验 `exp_d.py`、参考实现对照 `check_reference.py` |
| `results/` | `microsim/` 取舍与对照结果；`simai/` SimAI 初步验证结果 |
| `reports/` | 2026-12-16 v11 复核报告；2026-12-17 最终控制律与 SimAI 初步验证报告 |
| `runs/` | `deploy/run.sh` 的输出（raw 不入库） |

## 状态（2026-12-17）

- 算法：D1–D6 已定，最终控制律见设计概述。
- SimAI 初步验证（每配置 1 个 SEED）：Incast CCT/理想 1.011–1.020，0 次 PFC；MoE ECMP 训练窗口 184 ms（HPCC 203、DCQCN 231）；推理 KV 减速比 1.18（基线 1.50–1.71），推理 combine coflow 落后基线。详见报告。
- 下一步：在你的机器上部署并通过 `check.sh`，定下 [待决问题](docs/open-questions.md)，然后跑 ≥5 个 SEED 的正式实验。
