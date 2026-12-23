> **草稿，不进论文。** 指标选取和画法由用户另行决定（2026-12-23）。

# weak scaling 的训练图（每卡 1 条序列）

重画：`python3 local/figs/plot_weak.py 128 256`（数据是 `results/local/train-weak-*.csv`；同一端口的曲线由 `local/figs/one_port.py` 从运行目录取出）。
缺数据的模型不画。

| 图 | 内容 | 图注必须写明 |
|---|---|---|
| `weak-*-fig4` | (a) 迭代时间 (b) CCT P99 (c) 最大一档流的 FCT P99 (d) 队列超过 x 的时间占比，双对数 | 柱＝SEED 1–5 均值，误差线＝95% 区间（t）；(c) 是 5 次运行的流合在一起取 P99，没有误差线，DeepSeek-V3 是 ≥64 MiB，Llama 3 在 128 卡是 16–64 MiB、在 256 卡是 4–16 MiB（没有更大的流）；(d) 只有 DeepSeek-V3，全部交换机端口、全部时间（含空闲）|
| `weak-*-fig5` | DeepSeek-V3：(a) 按流大小的 FCT slowdown P99 (b) 队列 (c) 吞吐 | (b)(c) SEED 1，四种算法同一端口、同一通信阶段，100 µs 平均；(b) 上格是 DCQCN（MB），下格是其余三种（KB）。128 卡端口 145/17（四种算法最忙 5 个端口里唯一共有的）；256 卡端口 294/18（Pronoia、OSCAR、DCQCN 共有的两个之一，取 Pronoia 队列较长的那个）|
| `weak-*-tradeoff` | 迭代时间对队列峰值 | 大点＝均值，小点＝每个 SEED |

配对差（同一 SEED 相减）的区间比误差线窄，判断高低以 `train-weak-*.md` 的配对差为准。

如实说明：HPCC 平时的队列最短（(d) 左段、5(b)），代价是链路用不满；Pronoia 队列超过约 300 KB 的时间最少，峰值最低。
128 卡上 1–4 MiB 不如 DCQCN，4–16 MiB 的 slowdown 不如 HPCC 和 DCQCN；256 卡上 1–4 MiB 略高于 HPCC（DeepSeek-V3）、是四者最高（Llama 3），Llama 3 的 4–16 MiB 略高于 OSCAR。

# 小场景的图（T-ToR 128 卡，没有训练负载）

`python3 local/figs/plot_small.py`；曲线数据由 `local/figs/small_series.py` 从运行目录取出。说明见 [docs/small-scenarios.md](../../../docs/small-scenarios.md)。

| 图 | 内容 | 图注必须写明 |
|---|---|---|
| `small-fig6` | 四条流先后加入，每种算法一格 | 一次运行；50 µs 平均；灰线是公平份额 |
| `small-fig7` | 多打一，16 MiB：(a) 完成时间 (b) 队列峰值 (c) 32 打 1 的队列 | (a)(b) 15 次均值和 95% 区间；(c) 一次运行，双对数，200 µs 后是每 10 µs 的最大值 |
| `small-incast-start` | 32 打 1 前 100 µs：(a) 合计发送速率 (b) 队列 | 一次运行；速率是 10 µs 平均 |
| `small-burst` | 突发：(a) 长流吞吐 (b) 队列 | 一次运行 |
| `small-ablation` | (a) 32 打 1（4 MiB）峰值 (b) `join4` 收敛时间 (c) 突发完成时间 | 15 次均值和 95% 区间；没收敛的不画柱 |
