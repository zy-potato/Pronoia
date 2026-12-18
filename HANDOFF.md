# HANDOFF（Pronoia 仓库）

> 先读 [CLAUDE.md](CLAUDE.md)（规则、最小验证集、实验清单、命名），再读本页；文档用途见 [docs/README.md](docs/README.md)。会话在 `~/research/projects/SimAI-Pronoia` 启动（主环境 `~/research/projects/network-sim` 只读，`--add-dir` 加入）。

## 当前状态（2026-12-18 深夜）

- **默认控制律**：m29 + 前向单向时延（T4）；集合通信先验 `PRONOIA_COLL_PRIOR` 默认 0（T5）。代码：`pronoia` 分支 SimAI-Sender `254c42c`、ns-3 `827c27f`（已推送），**本会话没有改动**。
- **修改方案已写好，【停】等用户批准**：`reports/2026-12-18-t5-fix-plan.md`（纯推演，没有新仿真）。
  - **A** 发送时刻在发送端本地记录（新键 `PRONOIA_TX_TS`，默认 1；数据包头 52 B、ACK 60 B）。证明方法：`PRONOIA_TX_TS 0` 时每个 ACK 断言本地值 = 包内值，并复现旧指纹。预测 TR-M × T-RO51 = DCQCN 的 119.561 ms。
  - **B** $B=S$ 投递到空闲 QP 不重启。依据：重启后第一批 9.4% 测到冲突（全部批 0.14%）。
  - **C** 132.52 ms 那次冲突由一条线速起步的新 QP（$B=S$）造成，它在第一次更新前线速发了 21 µs；这次冲突本身触发了 PFC（ToR2→spine12，门限约 0.96 MB）。回放（与 `qlen.csv` 相差不到 0.03 MB）：C1（OSCAR 窗口 + 回程修正）把峰值 1.61 → 1.17 MB、入口占用 0.96 → 0.60 MB；C2 → 1.19 MB；C1 + C2 → 0.97 MB。C3：0.5 BDP 下 ECN 上界把新流的第一次降速从 0.25 C 削弱成 0.85 C；单向时延下上界已没有作用，推荐去掉（C3-b，常数减为 3 个）。
  - **D** 先验消融：新键 `PRONOIA_PRIOR 0`（模块一整体关闭），TR-μ 12 例 + TR-M × T-ToR，两种 ECN，5 SEED。
- 新脚本 `simai/analysis/t5_event_replay.py`（回放与推演），输出 `results/simai/2026-12-18-t5-event-replay.txt`。

## 下一步（用户批准后）

1. 实现 A → E1a 验证（`check.sh --infer`、`PRONOIA_TX_TS 0` 等价性、T-RO51 1 次），更新 `expected.txt`。
2. 实现 B、C（`PRONOIA_WIN`、`PRONOIA_FAIR 30/31`）、D（`PRONOIA_PRIOR`）的键，默认不变 → E1b（`ref_vs_trace.py` 1 例、反向时延回归）。同步 `pronoia.py`、code-map、design-overview。
3. E2 筛选 C → 汇报，由用户定默认值 → E3 消融。E4（0.5 BDP 训练基线）现在跑或推到 T6，由用户定。

## 待用户决定（报告第 7 节）

1. A 按方案实现。
2. B：cp1/cp2 原地改语义（推荐），还是新加取值。
3. C（改控制律）：进入 E2 的候选（推荐 C1 + C3-b，C2 作为第二个因子）。
4. D 的设计；消融与筛选用 `PRONOIA_COLL_PRIOR 2`。
5. 实验清单：E1a–E3（约 11.5 h，三个可省项缩减后约 7 h）；E2 用 5 还是 3 个 SEED；E4 何时跑。
