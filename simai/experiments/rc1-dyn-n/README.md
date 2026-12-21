# rc1-dyn-n：N 随波次变化的 Incast（先验 vs 手设静态 C/N）

**目的。** 静态 C/N 对照（rc1-t5-static）表明：N 固定时，DCQCN/HPCC 以手设 C/N 起步就能得到与 Pronoia 先验相同的 Incast 结果。用户 2026-12-21 决定提前跑本实验，看 N 随波次变化时先验是否还能赢过手设的静态 C/N。

**设计。** 见 `gen_spec.py` 文档串：一个接收端，8 个波次，每波 N 条 4 MiB 流；T-ToR 的 N 为 16, 64, 8, 32, 48, 4, 64, 24，T-RO51 为 4, 15, 8, 2, 12, 6, 15, 3。两种到达方式：seq 按线速理想时间首尾相接，ovl 每波提前一半时间开始而互相重叠。变体共 10 个：DCQCN、HPCC 线速起步；两者各配 3 个静态 N（列表的最小值、均值、最大值）；Pronoia（每波按同时开始的流算 B）；只闭环（`PRONOIA_PRIOR 0`）。两种 ECN，SEED 1–5，共 400 次。构建与 rc1-t5-static 相同（SimAI-Sender 67b4342、ns-3 b9b035e，check.sh 已通过）。`1221-rc1-dyn-n-smoke` 是开跑前的 3 次冒烟测试，不进结果。
