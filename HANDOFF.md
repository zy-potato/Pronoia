# HANDOFF（Pronoia 仓库）

> 先读 [CLAUDE.md](CLAUDE.md)（规则、最小验证集、实验清单、命名），再读本页；文档用途见 [docs/README.md](docs/README.md)。会话在 `~/research/projects/SimAI-Pronoia` 启动（主环境 `~/research/projects/network-sim` 只读，`--add-dir` 加入）。

## 当前状态（2026-12-19 凌晨）

- **代码**：`pronoia` 分支 SimAI-Sender `9ed03d5`、ns-3 `feb8b33`（已推送）。T5 方案 A–D 已实现：
  - A `PRONOIA_TX_TS`（默认 1，发送时刻本地记录，数据包头 52 B、ACK 60 B）——**新默认**，`expected.txt` 已更新（等价性已证明）；
  - B $B=S$ 不重启（cp1/cp2 原地改语义）；
  - C 候选键：`PRONOIA_WIN` 0–3（默认 0）、`PRONOIA_FAIR` 30/31/32（默认仍 29）；
  - D `PRONOIA_PRIOR`（默认 1）。
- **验证全部通过**：`check.sh --infer`（构建 `9ed03d5`/`feb8b33`）、E1a、E1b（`ref_vs_trace.py` 650 万批 PASS、反向时延回归）。
- **C 的小规模筛选完成**（`reports/2026-12-19-t5-screen.md`，结果 `results/simai/2026-12-19-t5-screen-s1/-s2.*`）：
  - 窗口使 TR-M × T-ToR 在两种 ECN 下 PFC = 0、峰值约 1.0 MB（v0 1.98 / 2.38 MB）；WIN 3 淘汰；
  - **但窗口使 mb2rr KV 传输变慢**：win1_f30 HPCC ECN 2.983 / 9.618 ms，DCQCN 2.681 / 7.824 ms（5 SEED 均值）；
  - TR-D 峰值 1.16 MB，仍高于 HPCC 0.83 MB。
- **【停】等用户**：用户 2026-12-19 要求 E3 改为逐项消融剪枝（判据与门限已定，`docs/decisions.md`），KV 必须诊断；方案与清单 `reports/2026-12-19-t5-prune-plan.md`（第 1 节解释 win1_f30 在 `join4-tor` 不收敛：3/5 个 SEED 残余 1–3% 且持续摆动，根源是均衡力弱，窗口只是暴露它）。K1、K2 用户选择**先不跑**。

## 下一步（用户 2026-12-19 授权自主推进，不再逐项确认）

按 `reports/2026-12-19-t5-prune-plan.md` 第 5 节：K1、K2 → K3（选剪枝基准）→ P0（`PRONOIA_ABL` 与 M1，最小验证集）→ P1 逐项消融（门限见 `docs/decisions.md`）→ 代码收敛（只留最终控制律，删历史候选）→ 汇报最终控制律与剪枝结果 → E2 + E3′。训练运行 `--jobs 1`。

## 待用户决定

无（第 6 步 E2 之前汇报一次）。

## 注意

- `rc1-t5-screen` 的 S1 批次不提交 `manifest.json`（每个约 270 KB，含整个 spec），`.gitignore` 已加。
- 新用例名用 `naming.md` 的新写法（`join4-tor-pronoia_win1_f30-e05`、`mb2rr-ro51-…`）；`step3.py` 已认 `mb2rr`。
