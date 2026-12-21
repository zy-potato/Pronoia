# rc1-conv：收敛与稳定性微基准（全部算法）

**目的。** 用户 2026-12-21 排入的 6 项补充实验之一。比较各算法在共享瓶颈上的收敛速度、公平性和稳定性，以及长流遇到突发 Incast 时的表现。

**设计。** 见 `gen_spec.py` 文档串。6 个场景（stagger0、join、rtt 在 T-RO51；tor-rtt4、tor-join4、tor-burst 在 T-ToR）× 7 个变体（DCQCN、HPCC、OSCAR、Swift 25 µs、Swift 6.25 µs、Pronoia、只闭环）× SEED 1–5 = 210 次。前 5 个场景的流文件复制自 rc1-pronoia-fair；tor-burst 是新加的：GPU 16→0 的 128 MiB 长流在 0 时刻开始，1 ms 时 GPU 64–79 各发 1 MiB 到 GPU 0。只用 HPCC 论文的 ECN 配置；各算法的配置与 E2 批次相同，没有调参。

**构建。** 审核分支 pronoia-oscar-swift（SimAI-Sender 77115e9、ns-3 26e6cbe，`/home/claude/work3`），因为 OSCAR、Swift 只在那里。DCQCN、HPCC、Pronoia 在这份构建上与 pronoia 分支逐流相同（见 oscar-swift-repro 的回归检查）。

**机器。** 云端 4 核、15 GB；`--jobs 1`，每次 2 线程，与基线补跑并行；2026-12-21 03:12–03:18Z，210 次累计 334 s，未被回收。`1221-rc1-conv-smoke` 是开跑前的 3 次冒烟，不进结果。

**指标。** `simai/analysis/conv.py`（定义在文档串里），结果在 `results/simai/2026-12-21-conv/table.csv`。

**结果（均值，5 个 SEED）。**

| 场景 | DCQCN | HPCC | OSCAR | Swift 25 | Swift 6.25 | Pronoia | 只闭环 |
|---|---|---|---|---|---|---|---|
| tor-rtt4 吞吐最大/最小比 | 1.15 | 1.23 | 1.86 | 1.68 | 1.52 | 1.00 | 1.03 |
| tor-join4 吞吐最大/最小比 | 1.29 | 2.00 | 2.17 | 1.72 | 1.52 | 1.02 | 1.02 |
| rtt（RO51）吞吐最大/最小比 | 1.08 | 1.20 | 1.08 | 1.41 | 1.42 | 1.00 | 1.00 |
| 瓶颈利用率（各共享场景） | 0.95–0.99 | 0.95 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| 队列均值 KB（tor-rtt4） | 861（波动 761） | 2 | 214 | 1159 | 462 | 5 | 163 |
| tor-burst 峰值队列 MB | 14.6（PFC 21） | 5.9 | 6.7 | 6.7 | 6.4 | 0.63 | 8.8 |
| tor-burst 突发完成 ms（理想 0.356） | 0.376 | 0.476 | 0.385 | 0.376 | 0.384 | 0.508 | 0.441 |
| tor-burst 长流恢复到 90% 的时间 µs | 1114 | 22 | 301 | 未恢复 | 未恢复 | 10 | 35 |

OSCAR 一列来自 `1221-rc1-conv-oscar-tq3`（目标队列和估计周期都共用一个值，见 oscar-swift-repro README 的更正）；`conv.py` 后给的批次覆盖前面同名场景：`python3 simai/analysis/conv.py runs/202612/1221-rc1-conv-s1-5 runs/202612/1221-rc1-conv-oscar-tq3 --csv ...`。原批次里 OSCAR 的比值（11.7、12.1、3.61）是按流取目标队列的旧移植，作废。

要点：Pronoia 在不同 RTT 和流依次加入、退出时都收敛到均分（最大/最小比 ≤ 1.03），利用率 100%，队列在 tor-rtt4 只有约 5 KB。OSCAR 改为共用目标队列和估计周期后，RTT 不同时比值 1.08–1.86，流依次加入时 2.17（后加入的流在统计窗口内没有追上）。Swift 在突发结束后长流只按加性增长慢慢回升（约每 200 µs 9 Gb/s），在长流结束前都没回到 90%。突发场景里先验把峰值队列从 8.8 MB 压到 0.63 MB，代价是突发流晚完成约 0.07 ms（0.508 对只闭环 0.441）。
