# HANDOFF（Pronoia 仓库）

> 新会话先读 [CLAUDE.md](CLAUDE.md)（硬规则），再读本文件（只放当前状态、下一步、待决定），然后按需读 [docs/plan.md](docs/plan.md)（任务 T1–T10）、[docs/decisions.md](docs/decisions.md)（用户决定 U1–U8）、[docs/platform.md](docs/platform.md)（平台、拓扑、负载、指标一页纸）。2026-12-18 之前的完整记录在 [docs/history.md](docs/history.md)。
> 会话在 `~/research/projects/SimAI-Pronoia` 启动（2026-12-18 起；主环境 `~/research/projects/network-sim` 用 `--add-dir` 加入，推敲期只读）。

## 当前状态（2026-12-18）

- **T4 完成**（`reports/2026-12-18-t4.md`）：默认控制律 **m29 + 前向单向时延**（`PRONOIA_FAIR 29`、`PRONOIA_OWD 1` 为默认；ACK 携带接收时刻 4 B，ACK 60 → 62 B，只对 Pronoia）。四处已同步（分支、`src/reference/pronoia.py`、`docs/design-overview.md`、`deploy/expected.txt`）；`check.sh --infer` 通过，`ref_vs_trace.py` 18/18；正式实现与原型在 200 次 Incast/长流运行上逐流相同。对照三种基线：Incast 全过；不过 16 项 = 长流常驻队列、无先验加入流 tor-join4、mb2-rr 峰值队列（1.25/1.38 MB，HPCC 0.74 MB；以前被 `verdict.py` 容差错误掩盖，已修）。
- **平台缺陷 FIX-033**（主环境已推送：ns-3 `52fe1cb`、SimAI `a8ba6ac`、根 `bf94a61`）：MTP 非相邻 LP 的事件并发插入对方信箱 map，偶发卡住/段错误；已合并进两条 `pronoia` 分支。
- 代码：`pronoia` 分支 ns-3 `815002f`、SimAI-Sender `06998de`（已推送）；推敲检出根仓库快进到 `bf94a61`；编译为最新。Pronoia 并入主环境时的登记草稿改名 `src/simai/FIX-034-draft.md`。
- **T5 方案已写**：`reports/2026-12-18-t5-plan.md`【停，等用户确认第 6 节三点】。

## 下一步

1. 用户确认 T5 方案后实现（约一个会话）：SimCCL 在 `getFlowModels` 中给每条流标 $B$（同一步、同一接收端、跨服务器的字节和）→ `ncclFlowTag` → `PostMessage(prior)`；空闲 QP 投递时按 $C\cdot S/B$ 重新起步，忙 QP 顺延节奏上限；新键 `PRONOIA_COLL_PRIOR`；SimCCL-e2e 开 `pronoia` 分支；基线逐字节不变（主环境 `determinism.py`、`check.sh`、一个基线训练用例）。
2. 然后 T6（训练 TR-M/TR-D、推理 mb1/KV 加重，5 SEED，与三种基线逐项）；mb2-rr 峰值队列高于 HPCC 一项放进 T6/T7 处理。

## 待用户决定

- T5 方案第 6 节（2026-12-18 改写为两点）：(1) 集合通信的 $B$ 按"同一步、同一接收端网卡、跨服务器"计算；(2) 先验按消息生效（空闲 QP 投递时按 $C\cdot S/B$ 重新起步；节奏上限 M 对集合通信是否启用由筛选数据决定，`PRONOIA_COLL_PRIOR` 1 = 只起步、2 = 起步 + M）。默认值按 plan.md 规则在 5 SEED 数据后再定。

## 新会话提示词模板（换会话时 Claude 填好发给用户）

```
这是 Pronoia（RC1 拥塞控制）推敲工作的接力会话。工作区 ~/research/projects/SimAI-Pronoia（主环境 ~/research/projects/network-sim 推敲期只读）。
先读：1. ~/research/projects/SimAI-Pronoia/Pronoia/CLAUDE.md  2. 同目录 HANDOFF.md  3. docs/plan.md（任务 T 编号）、docs/decisions.md（用户决定 U 编号）、docs/platform.md  4. <本次需要的报告>  5. 设计实验前：docs/experiments.md 及其列出的主环境文档
本次任务：T<N>：<目标与要求>
约束：<不许做的事；何时【停】>
完成后：覆盖写 HANDOFF.md、更新 plan.md 状态，提交并推送（保持干净），汇报，并给出下一个会话的提示词。
```
