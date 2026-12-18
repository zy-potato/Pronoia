# HANDOFF（Pronoia 仓库）

> 新会话先读 [CLAUDE.md](CLAUDE.md)（硬规则），再读本文件（只放当前状态、下一步、待决定），然后按需读 [docs/plan.md](docs/plan.md)（任务 T1–T10）、[docs/decisions.md](docs/decisions.md)（用户决定 U1–U8）、[docs/platform.md](docs/platform.md)（平台、拓扑、负载、指标一页纸）。2026-12-18 之前的完整记录在 [docs/history.md](docs/history.md)。
> 用户通过 Remote 工作：会话的 cwd 是 `~/research/projects/network-sim`（主环境，推敲期只读），一律用绝对路径操作 `~/research/projects/SimAI-Pronoia/`。

## 当前状态（2026-12-18）

- **进行中：T4 候选定型。** 当前候选 **m29**（`PRONOIA_FAIR 29` = m27 + 不快于"按先验在本批理想结束时刻发完"的节奏）。5 SEED（`reports/2026-12-18-step3.md` 第 12 节）：Incast 全部用例完成时间距理想 0.02–0.06%、FCT 最慢/最快 1.000–1.001、峰值 12–234 KB，逐项对照三种基线 Incast 全部通过；剩余不过项只有长流常驻队列均值（差 1–3 KB）与无先验加入流的用例；mb2-rr KV 两种 ECN 都比三种基线好，TPOT 相同。
- **反向时延**：两种解法都已证实能完全消除影响（`reports/2026-12-18-step3.md` 第 11.1 节）——`PRONOIA_OWD`（单向时延，只改端侧）与 `ACK_SWITCH_PRIO`（交换机侧 ACK 优先，基线要同配置重跑）。**等用户选**（U7-3）。
- 代码：fork 的 `pronoia` 分支 SimAI-Sender `d54ffa1`、ns-3 `db50bcd`（含 m29、`PRONOIA_OWD`、`ACK_SWITCH_PRIO`，已推送）；默认值未变，`expected.txt` 未改，`check.sh --infer` 通过。
- 推敲检出根仓库停在 SimAI-E2E `888f941`；主环境已到 `6abec03`（另一会话：`s5.py` 理想时间计入包头，只改分析脚本）。

## 下一步

1. 用户选定反向时延解法后：实现为正式协议（单向时延：ACK 携带接收端时间戳；或主环境平台修正 + 基线重跑），T4 收尾，经用户同意后同步默认值。
2. T5：SimCCL → 先验的方案【停】。

## 待用户决定

- U7-3：反向时延用单向时延（建议）还是交换机 ACK 优先。
- 是否以 m29（+ 选定的反向时延解法）为默认（T4 同步：分支默认、参考实现、docs、`expected.txt`）。

## 新会话提示词模板（换会话时 Claude 填好发给用户）

```
这是 Pronoia（RC1 拥塞控制）推敲工作的接力会话。工作区 ~/research/projects/SimAI-Pronoia（本会话 cwd 是 ~/research/projects/network-sim，主环境推敲期只读，Bash 每次回到那里，一律用绝对路径）。
先读：1. ~/research/projects/SimAI-Pronoia/Pronoia/CLAUDE.md  2. 同目录 HANDOFF.md  3. docs/plan.md（任务 T 编号）、docs/decisions.md（用户决定 U 编号）、docs/platform.md  4. <本次需要的报告>  5. 设计实验前：docs/experiments.md 及其列出的主环境文档
本次任务：T<N>：<目标与要求>
约束：<不许做的事；何时【停】>
完成后：覆盖写 HANDOFF.md、更新 plan.md 状态，提交并推送（保持干净），汇报，并给出下一个会话的提示词。
```
