# rc1-sens：闭环四个常数的敏感性（补充 4）

**目的。** 用户 2026-12-21 排入的补充实验“参数敏感性”。用户要求夜里不叫醒她，取值和场景由实验会话决定，记在这里。

**设计。** 见 `gen_spec.py` 文档串。一次只改一个常数，其余取控制律的值：W = 0.25 / 0.5 / 1.0 RTT0，每批 ACK 数 2 / 3 / 5，a = 0.0005 / 0.001 / 0.002，D 上限 = 0.25 / 0.5 / 0.75 RTT_max。只闭环（`PRONOIA_PRIOR 0`），因为论文主线是闭环，先验在 Incast 里会直接定速率。场景：3 个 Incast（tor-n16-4m、tor-n64-4m、ro51-n8-4m）和 3 个收敛场景（tor-rtt4、tor-join4、tor-burst）各 SEED 1–5；TR-M × T-ToR 训练 SEED 1。9 个变体，共 270 + 9 次。HPCC 论文的 ECN 配置。

**构建。** pronoia 分支 SimAI-Sender 9457538、ns-3 dc6a382（`/home/claude/work2`）：新增默认不变的键 `PRONOIA_W`、`PRONOIA_A`、`PRONOIA_N_MIN`、`PRONOIA_D_FRAC`，控制律不变。默认值下，6 个核对用例（`1220-rc1-pronoia-*-check-062901`）、3 个只闭环 Incast（`1220-rc1-t5-ablate`）、2 个静态 C/N（`1221-rc1-t5-static-s1-5`）重跑后 fct.txt 逐流相同。`def` 变体本身也是对照：应与 E3′ 的只闭环结果相同。

**机器。** 云端 4 核、15 GB；`--jobs 1`，小场景每次 2 线程、训练 4 线程；小场景 2026-12-21 20:13Z 开跑，与基线补跑、OSCAR/Swift 对比并行；训练 9 次等基线补跑结束后再跑。
