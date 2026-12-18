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
- **【停】等用户**：报告第 5 节。

## 下一步（用户决定之后）

1. 若批准 KV 诊断清单（约 30 min）：mb2rr × HPCC ECN，v0 与 win1_f30 各 1 次 `PRONOIA_TRACE 2`，再加两个修正候选 × 两种 ECN；修正改了控制律或窗口时，按最小验证集（编译、`check.sh --infer`、`ref_vs_trace.py` 1 例）。
2. 定默认值后：按"控制律改动"更新默认、`expected.txt`（写原因）、design-overview 常数表（C3-b 去掉 $g$）、`pronoia.py` 默认；然后 E2（9.4 h，5 SEED，`--jobs 1` 除非用户关 VSCode）、E3 消融（`pronoia_pr0`）。
3. E4（0.5 BDP 训练基线）由用户定何时跑。

## 待用户决定（报告第 5 节）

1. 默认候选：推荐 WIN 1 + FAIR 30（C1 + C3-b），FAIR 31 作对照。
2. KV 变慢的诊断清单是否批准（修正候选的具体形式随诊断定）。
3. E2 / E3 / E4 的时间安排。

## 注意

- `rc1-t5-screen` 的 S1 批次不提交 `manifest.json`（每个约 270 KB，含整个 spec），`.gitignore` 已加。
- 新用例名用 `naming.md` 的新写法（`join4-tor-pronoia_win1_f30-e05`、`mb2rr-ro51-…`）；`step3.py` 已认 `mb2rr`。
