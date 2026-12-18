# HANDOFF（Pronoia 仓库）

> 先读 [CLAUDE.md](CLAUDE.md)（规则、最小验证集、实验清单、命名），再读本页；文档用途见 [docs/README.md](docs/README.md)。会话在 `~/research/projects/SimAI-Pronoia` 启动（主环境 `~/research/projects/network-sim` 只读，`--add-dir` 加入）。

## 当前状态（2026-12-18 晚）

- **默认控制律**：m29 + 前向单向时延（T4，`reports/2026-12-18-t4.md`）。
- **T5 已实现并验证，等你决定**（`reports/2026-12-18-t5.md`）：集合通信消息带先验 $B$，配置键 `PRONOIA_COLL_PRIOR` 0/1/2，默认 0。三种基线逐字节不变；$B$ 逐对核对 PASS；参考实现对照 PASS（1 个用例）。两个训练负载里只有 TR-M 的 EP All-to-All 是 $B/S=7$，其余 $B/S=1$；1 SEED 筛选区分不出 0/1/2。
- **对照基线还不过的三项**（与先验无关，归 T6）：TR-M × T-ToR 的队列峰值与 PFC 比 HPCC 高（1.53–1.78 MB、6–32 帧；HPCC 1.40 MB、0 帧）；TR-D × T-ToR 的队列峰值比 HPCC 高（1.31–1.48 MB；HPCC 0.83 MB）；TR-M × T-RO51 的迭代时间比 DCQCN 长 0.081 ms。
- 代码：`pronoia` 分支 SimAI-Sender `254c42c`、ns-3 `827c27f`（已推送）；推敲检出编译为最新。
- 文档已重组（用户 2026-12-18）：新增 `docs/code-map.md`、`topo.md`、`workload.md`、`naming.md`、`README.md`；删除 `make_core.py`、`pronoia_core.cc`、`architecture.md`、`workflow.md`、`history.md`。
- 注意：`--jobs 2` 时桌面程序曾被内存不足杀掉（上次会话因此断线），跑批前关掉 VSCode，或用 `--jobs 1`。

## 待你决定

1. **批准 T5 的 5 SEED 清单**（报告第 6 节）：#1 `rc1-t5-prior`，TR-M × T-ToR × `pronoia` / `pronoia_cp1` / `pronoia_cp2` × 两种 ECN × SEED 2–5，24 个运行，约 3.3 h（`--jobs 2`），必要；#2 `rc1-t5-base05`，0.5 BDP 下的训练基线，30 个运行，约 4 h，可推到 T6。
2. 跑完 #1 后定 `PRONOIA_COLL_PRIOR` 的默认值（建议：1 或 2 在 5 SEED 上不劣于 0 就设为默认，否则保持 0）。

## 下一步

1. 按批准的清单跑 #1 → `t5_train.py` 汇总 → 汇报并定默认值（改默认属于"平台或先验通道"类：`check.sh`，指纹若变则更新 `expected.txt`）。
2. T6：先列清单（训练 TR-M、TR-D × T-ToR、T-RO51 × 两种 ECN；推理 mb1、mb2、KV 加重；5 SEED），重点是上面三项不过的指标。
