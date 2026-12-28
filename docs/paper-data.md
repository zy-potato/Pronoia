# 论文数据清单与一页总结（2026-12-25）

算法是 2026-12-23 的定稿版（SimAI-Sender `6ee64c5`、ns-3 `21f3f20`）；图里的 Tally 就是本仓库的 Pronoia。文件都在 `results/local/`。计划内的实验已全部跑完，没有失败的运行。

## 1. 每张图用哪个文件

图号按 2026-12-25 的总图。

| 图 | 内容 | 文件 | 次数 |
|---|---|---|---|
| 1 | 16 打 1、每流 16 MiB 的队列 | `incast-series.csv`（`inc16x16m-j0`，`queue_KB`） | 单次运行的曲线 |
| 2、7(a) | 4 条流依次加入、离开 | `stair4-rates.csv`、`stair4-queue.csv`、`stair4-runs.csv`；15 组的速率和起止时刻 `stair4-rates-each.csv.gz`、`stair4-runs-each.csv`；四条流 FCT 最大减最小 `stair4-fct-gap.csv` | 曲线单次（第 0 组），FCT 差 15 次 |
| 5(a)–(c) | strong 256 卡：迭代时间、CCT | `train-strong-256.csv`、`-runs.csv`；Llama 3 不含机内 TP 的 CCT 由 `train-strong-256-cct-each.csv.gz` 算 | 5 个种子 |
| 5(d)(e) | strong 256 卡 FCT 的 CDF | `train-strong-256-fct-each.csv.gz` | 5 个种子合并 |
| 6 | 突发流量 | 曲线 `burst-series.csv`；统计 `convergence.csv`（`burst`） | 曲线单次，统计 15 次 |
| 7(b) | 4 条流 RTT 不同 | 曲线 `convergence-rates.csv`（`rtt4`）；统计 `convergence.csv` | 曲线单次，统计 15 次 |
| 8(a) | 8、16、32 打 1 的完成时间 | `incast.csv`（`inc8tor16m`、`inc16x16m`、`inc32x16m`，`all_done_ms`） | 15 次 |
| 8(b) | 32 打 1 的队列 | `incast-series.csv`（`inc32x16m-j0`） | 单次运行的曲线 |
| 9(a) | 目标时延 D | `dscan.csv` | 15 次 |
| 9(b) | 每批包数 N | `nscan.csv` | 15 次 |
| 9(c) | D、N 对迭代时间 | `train-strong-256-sens.csv` | 5 个种子 |
| 9(d) | 时间戳噪声 | `clock.csv`（`noise`，含 0.6、0.8 µs） | 15 次 |
| 加卡（待画） | strong 128、256、512 卡 | `train-strong-scaling.csv`、`.md`（`local/scaling.py`） | 5 个种子 |
| 消融表 | 训练、小场景 | `train-strong-256-ablation.md`、`ablation.md` | 5 个种子、15 次 |
| 4.3 节一句话 | 按拥塞窗口设目标 | `window-target.csv`（`rtt4`）；定稿版对照 `convergence.csv` | 15 次 |

**2026-12-28 更正：** 此前所有训练结果里 AllGather 和 ReduceScatter 的名称写反了（`simai/analysis/collectives.py` 的编号对应错误），脚本、结果表和逐条 CCT、FCT 都已改正，数值没有变。专家参数每条流的大小（ReduceScatter 传 fp32 梯度，AllGather 传 bf16 参数，正好差一倍）：128 卡 336、168 MiB，256 卡 168、84 MiB，512 卡 84、42 MiB。这之前取走的数据和画的图要把两个名称对调。

每次运行的原值在同名 `-runs.csv`。逐条 CCT、FCT：`train-{weak,strong}-{128,256}`、`train-strong-512` 的 `-{cct,fct}-each.csv.gz`；weak 128 缺 OSCAR 的 10 次，原始数据只在云端。

## 2. 总结

方括号里是同种子配对差（基线 − Pronoia）± 95% 区间，正数表示 Pronoia 更好；“分不出”表示区间含 0。

**迭代时间，DeepSeek-V3，ms**

| 组 | Pronoia | OSCAR | HPCC | DCQCN |
|---|---|---|---|---|
| weak 128 | 189.2 | 196.7 [+7.5±2.9] | 203.3 [+14.1±3.6] | 230.7 [+41.5±8.4] |
| weak 256 | 250.0 | 254.5（分不出） | 267.1 [+17.2±6.9] | 289.7 [+39.8±13] |
| strong 128 | 550.8 | 563.3 [+12.5±2.7] | 572.0 [+21.1±4.8] | 572.0 [+21.2±4.9] |
| strong 256 | 333.1 | 338.0（分不出） | 352.8 [+19.7±7.4] | 380.1 [+47.0±14] |
| strong 512 | 310.8 | 310.6（分不出） | 334.8 [+24.0±3.1] | 345.3 [+34.5±17] |

**迭代时间，Llama 3，ms**

| 组 | Pronoia | OSCAR | HPCC | DCQCN |
|---|---|---|---|---|
| strong 128 | 291.5 | 294.6 [+3.1±2.8] | 295.1 [+3.6±0.6] | 293.1 [+1.6±1.1] |
| strong 256 | 215.5 | 238.7 [+23.2±16] | 232.2 [+16.6±4.1] | 229.6（分不出） |

**比基线好的**
- 对 HPCC、DCQCN：DeepSeek-V3 的迭代时间、CCT 均值、FCT P99 在五组里都更好。
- AlltoAll 的平均 CCT：五组里对三个基线都更好。
- 公平与收敛：4 条流 0.22 ms 收敛到各 100 Gb/s；同一判据下三个基线在 `join4` 的 15 次里都没有收敛。
- 队列：32 打 1 的峰值 1.20 MB；OSCAR 12.99、HPCC 11.47、DCQCN 24.18 MB。训练和小场景里都没有触发 PFC。

**分不出或比不过的**
- 对 OSCAR 的迭代时间：DeepSeek-V3 的 weak 256、strong 256、strong 512 分不出；strong 512 的 5 个种子里 4 个是 OSCAR 更快。
- 专家参数的 AllGather：weak 128、weak 256、strong 128、strong 256 不如 OSCAR（strong 256 是 26.88 对 23.55 ms），strong 512 分不出。
- 其余参数的同步：weak 128、strong 256 的 AllGather 和 strong 128 的 ReduceScatter 不如 DCQCN。
- Llama 3、strong 256 的 FCT P99（含机内流）不如 OSCAR：0.629 对 0.490 ms。
- 多打一的完成时间与 OSCAR 几乎相同（32 打 1 都是 10.91 ms），差别在队列。
- 突发：突发流完成 0.417 ms，慢于 OSCAR 的 0.385 和 DCQCN 的 0.377 ms；结束后吞吐恢复 0.050 ms，慢于 HPCC 的 0.029 ms。

**消融**（strong 256，DeepSeek-V3）：所有流用同一目标时迭代时间增加 58.0±8.1 ms；另外三个设计点对迭代时间分不出，作用在峰值队列和小场景的收敛、公平上。

**敏感性**：N = 6–12、D = 1/10–1/4 的迭代时间都分不出；默认值按小场景里收敛与队列的折中选取。

**时间戳噪声**（4 条流）：1 µs 以内吞吐不变；0.4 µs 起公平性明显变差，1 µs 时最快、最慢流为 155、46 Gb/s。
