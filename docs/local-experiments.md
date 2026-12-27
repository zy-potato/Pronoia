# 本地实验：清单、命令、可以继续调的方向

> 分支 `pronoia-closed-loop`。云端负责验证算法和脚本，正式数据在本地 Ubuntu 上跑。算法见 [design-overview.md](design-overview.md)，云端的验证过程见 [rc1-loop-steps/README.md](../simai/experiments/rc1-loop-steps/README.md)。
> 给本地 Claude Code 的提示词：[local-claude-code-prompt.md](local-claude-code-prompt.md)。

## 1. 从零开始

```bash
mkdir -p ~/SimAI-Pronoia && cd ~/SimAI-Pronoia
git clone -b pronoia-closed-loop https://github.com/zy-potato/Pronoia.git
Pronoia/local/setup.sh                        # 克隆平台，编译两个仿真器
python3 Pronoia/local/bench.py selftest       # 与云端逐流对照，必须 12 项全部 same
```

所有东西都在 `Pronoia/` 的上一级目录里（上面是 `~/SimAI-Pronoia`，换成别的目录也一样）：`Pronoia/`（本仓库）、`network-sim/`（SimAI-E2E、SimAI-Sender、ns-3）、`bin/`（三个仿真器：`base` 给 DCQCN 和 HPCC，固定不重编；`oscar`；`pronoia`）、`runs/`（每次运行的原始结果）。`~/SimAI` 不会被碰到，脚本不装任何软件、不改系统设置、不删文件。缺依赖时 `setup.sh` 只列出名字。

**OSCAR 怎么来。** `setup.sh` 从 `pronoia-oscar-swift` 分支取固定的提交（`local/versions.env`），在编译目录里打上 `local/patches/oscar-shared-target.patch`，编译成单独的 `bin/oscar`。不改那条分支，本地克隆的推送地址也已关掉。补丁是必须的：GitHub 上那条分支停在更正之前（ns-3 `26e6cbe`，每条流用自己的目标队列，四流先后加入时吞吐最大与最小相差 12 倍）；更正后的提交（ns-3 `f676375`、SimAI-Sender `13ec422`，所有流共用一个目标队列和估计周期）没有推上来。补丁照该分支 `oscar-swift-repro/README.md` 写的更正重做，6 个收敛场景（SEED 1）的结束时刻和峰值队列与更正后的已有结果完全相同；DeepSeek-V3 训练 5 个 SEED 的迭代时间也逐个相同。DCQCN、HPCC 用自检通过的固定拷贝 `bin/base`，Pronoia 重编不影响它们。

**怎么跑。** 一组一条命令，中断后原样再运行一次就接着跑；`--dry-run` 只看还剩多少。

```bash
python3 Pronoia/local/bench.py run incast            # 跑一组，跑完自动出表
python3 Pronoia/local/bench.py status                # 每组完成了多少
python3 Pronoia/local/bench.py table                 # 只出表，不跑
```

表和出图数据在 `Pronoia/results/local/`：`<组>.md` 是表，`<组>.csv` 每行是图上的一根柱子或一个点（均值、95% 区间、次数），`<组>-runs.csv` 是每次运行的原值，`convergence-rates.csv` 是每条流的速率随时间的变化。

## 2. 最终实验清单

范围和顺序以用户的《论文实验清单 v2》为准。基线是 DCQCN、HPCC、OSCAR，参数不调。

**用户 2026-12-23 定稿。** SimAI-Sender `6ee64c5`、ns-3 `21f3f20`、Pronoia `926725c1`；$N=8$，$D=RTT_{max}/7$（`simai/configs/pronoia.conf`）。`local/versions.env` 的 `PRONOIA_FINAL` 已改为 1，出表时逐次核对每个运行的提交号和参数。定稿前的数据（`--debug`，`results-调试/`、`results/simai/2026-12-23-round3-调试-*`）不进论文。如果再改公式、代码或默认参数，Pronoia 全部重跑，基线不用。

用户同时决定：主实验 128 卡和 256 卡都跑；消融表和敏感性取值按第 3 节；交换机的 ACK 优先级缺陷不修（记录在 rc1-loop-steps/README.md 第三轮）。

| 组 | 内容 | 对应 | Pronoia | 基线 |
|---|---|---|---|---|
| `train` | DeepSeek-V3（`trm`）、Llama 3（`trd`），T-ToR 128 卡，SEED 1–5 | E1，图 4、5 | 10，定稿后 | 30，云端已有（`local/ref/`） |
| `incast` | 8、16、32 打 1，4 和 16 MiB，都在 T-ToR | E2，图 7 | 90，定稿后 | 270，已跑完 |
| `convergence` | 四流先后加入、两种 RTT、长流遇到突发 | E3，图 6 | 45，定稿后 | 135，已跑完 |
| `ablation` | 每次去掉一个设计，小场景 | E4 | 每个版本 90，定稿后 | 无 |
| `scale` | DeepSeek-V3 和 Llama 3，256 卡，SEED 1–5，4 线程 | 主实验、E6，图 8(b) | 10，定稿后 | 30，其中 DeepSeek-V3 SEED 2、3 的 6 次已跑完 |
| `scale512` | 512 卡，SEED 1 | E6 | 等用户通知 | 等用户通知 |

`robust` 组（其余并发数、两任务共用链路、流数随波次变化）等用户说要再跑；调试时跑过 Pronoia。`train-base`、`train-oscar-llama` 不用跑。

**weak 和 strong 两组**（用户 2026-12-23）。训练的消融和敏感性只用 strong 256 卡，weak 上不跑。上表的训练每张卡 1 条序列，是 weak scaling。strong scaling 的总训练量固定，同一个定稿版本，weak 全部跑完后再跑：

| 组 | 每张卡的序列 | 内容 | 次数 |
|---|---|---|---|
| `strong128` | 4 | 两种模型 × 4 种算法 × SEED 1–5 | 40 |
| `strong256` | 2 | 同上，4 线程 | 40 |
| `strong512`、`strong512-base` | 1，负载与 weak 相同（`tr-m_512g`） | DeepSeek-V3，四种算法 SEED 1–5；SEED 1 的三个基线用云端结果（`local/ref/train-512-baselines.csv`，取自 `e2-e3-specs` 的 `rc1-scale/README.md`） | 9 |
| `strong-ablation`、`strong-sens` | 2，256 卡 | DeepSeek-V3，版本和取值同第 3 节，完整版与 `strong256` 共用 | 20 + 20 |

负载在 SimAI-E2E 的 `workloads/generated/s3-train/tr-{m,d}-strong_{128,256}g`（不提交到那边）：`tr-m` 取自 `e2-e3-specs` 提交 `7a073e73`；`tr-d` 用 `train_workload.py tr-d --layers 4 --seed 1 --gpus 128 --mbs 4` 和 `--gpus 256 --mbs 2` 生成。四个 `workload.txt` 的 sha256 都核对过。监控窗口 3 秒。结果文件名写明 `train-weak-<卡数>` 或 `train-strong-<卡数>`，运行目录分别在 `*-rc1-local-train-*` 和 `*-rc1-local-strong-*`。

**1024 卡不跑**（用户 2026-12-23）。strong 的总训练量是 512 条序列，1024 卡每张卡只剩半条；DeepSeek-V3 的注意力按数据并行，一条序列不能分给两张卡，改短序列又会改变负载。

**各实验的口径**（用户 2026-12-23）：

| 实验 | 口径 | 卡数 | 种子 |
|---|---|---|---|
| 图 4、5 主实验 | weak、strong 各一组 | 128、256 | 1–5 |
| 训练消融（消融表）、敏感性（图 8(a)） | strong | 256，每张卡 2 条序列 | 1–5 |
| 加卡（图 8(b)），DeepSeek-V3，Iteration time | strong，总量 512 条序列 | 128、256、512，每张卡 4、2、1 条 | 都是 1–5 |
| 多打一、收敛、小场景消融 | 没有训练负载，不分 | 128 卡拓扑 | 每格 15 次 |

512 卡三个基线的 SEED 1 用云端结果，SEED 2–5 由 `strong512-base` 在本地跑；Pronoia 的 SEED 1–5 都在本地跑（`strong512`）。SEED 4、5 是用户 2026-12-24 补的。四种算法合在一起的表用 `bench.py table strong512-all`。云端结果只有迭代时间、峰值队列和 PFC，所以基线的 CCT、FCT 只有 SEED 2–5。口径核对：256 卡 weak 两边都跑过的 12 次基线，迭代时间、峰值队列、DCQCN 的 PFC 都相同；512 卡的设置只有监控上限不同（1 s 和 3 s，迭代不到 0.4 s）。

**集合通信完成时间怎么算**（`simai/analysis/collectives.py`）：一次集合通信是一个通信组的一次操作，从组内第一条流开始，到最后一条流结束，统计全部通信组。DeepSeek-V3 一次迭代 416 次，Llama 3 是 640 次。只看 0 号卡的旧口径不再使用。

**多线程**：HPCC、128 卡、SEED 1 用 4 线程和 1 线程跑，流完成时间、队列、吞吐、PFC 完全相同，所以 `scale` 组用 4 线程。

## 3. 常数、消融和敏感性取值（用户 2026-12-23 同意）

常数的依据见 [design-overview.md](design-overview.md) 第 4 节。

| 消融版本 | 去掉了什么 | 键 |
|---|---|---|
| `start1bdp` | 起步只发一批，改回一个 BDP | `PRONOIA_START 1` |
| `onceperloop` | 每批更新一次，改回每个回路一次 | `PRONOIA_ONCE 1` |
| `sametarget` | 按份额定目标，改成所有流同一个目标 | `PRONOIA_P 0` |
| `twoloops` | 补差距的时间 $t-x_1$，改成固定两个回路 | `PRONOIA_LOOPS 2` |

起步之后的窗口（`PRONOIA_WIN 2`，改回两个 BDP）不列入：小场景和缩短训练里几乎量不出差别，它只是一个上限，由公式推出，不是性能来源。固定一个回路（`PRONOIA_LOOPS 1`）在 32 打 1 以内与默认相近，到 112 打 1 变差，数据见 design-overview 第 4 节。

| 敏感性参数 | 键 | 取值（粗体是默认） |
|---|---|---|
| 一批的包数，也是起步窗口 | `PRONOIA_N` | 6、**8**、12 |
| 单流目标排队时延（× 最大 RTT） | `PRONOIA_D_FRAC` | 0.1、**1/7**、1/4 |

共 4 × 5 = 20 次。

## 4. 小场景加跑：目标队列扫描、时钟误差（用户 2026-12-24）

只跑 Pronoia，场景 join4（15 组起步 × SEED 1）和 inc16x16m（3 组起步 × SEED 1–5），每个取值 15 次。脚本 `local/small_extra.py`。

| 实验 | 取值 | 仿真器 | 结果 |
|---|---|---|---|
| 目标队列扫描 | `PRONOIA_D_FRAC` = 0、0.02、0.05、0.1、1/7（默认）、0.25、0.5、1；N = 8 | `bin/pronoia`（定稿版，不动） | `results/local/dscan.csv`、`dscan-runs.csv` |
| 每批包数扫描（inc32x16m 代替 inc16x16m） | `PRONOIA_N` = 4、6、12、16；N = 8 用已有的定稿版小场景结果 | `bin/pronoia` | `results/local/nscan.csv`、`nscan-runs.csv` |
| 时钟误差 | ε = 0、50、100、200、400、1000 ns；每台主机固定偏移（`fixed`）、每个时间戳独立误差（`noise`，另加 600、800 ns，用户 2026-12-25） | `bin/pronoia-clock`（`setup.sh --clock`，定稿版加 `local/patches/pronoia-clock.patch`，开关 `PRONOIA_CLOCK` 默认 0） | `results/local/clock.csv`、`clock-runs.csv` |

**平稳段**，所有取值同一个规则（与 `simai/analysis/conv.py` 相同）：W 从最后一条流开始算，到最先结束的那条流结束前 50 µs 为止，两端取整到 10 µs；平稳段是 W 的后一半，每次的起止时间记在 `-runs.csv`。瓶颈是通往 0 号卡的交换机端口（节点 144，端口 1）。吞吐按线上字节算（含包头），队列是时间平均。完成时间从第一条流开始到最后一条流结束。PFC 次数是全网发出的暂停帧数，监控到 100 ms 为止。

读数时注意：

- `PRONOIA_D_FRAC` 同时改目标 q\* 和起步后的窗口 C(T₀+D)。
- D = 0 时 q\* = 0，速率只降不升，没有平稳状态；同一规则取出的是速率一路下降途中的一段。部分运行超过 100 ms 才结束，之后的 PFC 没有监控。
- 代码里 y = max(0, rx − x − F0)。时钟偏差使它小于 0 时按 0 算。
- F0 取拓扑算出的真值，不用带偏差的时钟去量，所以固定偏差全部留在 y 里。
- 两个场景只有一个接收端，它的偏移对所有流相同；一条流的误差是接收端偏移减发送端偏移，范围 ±2ε。
- 完成情况（2026-12-24）：扫描 240 次、时钟误差 420 次（含 2026-12-25 补的 60 次），每个取值 15 次，全部正常结束，没有失败。`pronoia-clock` 在开关关闭时，7 个用例（含缩短训练）的逐 ACK 记录、速率更新、流完成时间、队列、吞吐、PFC 与定稿版逐项相同；ε = 0 的 60 次也与定稿版的小场景结果相同。
- `converge_ms`（只有 join4）、`peak_MB`、最快和最慢流的 FCT 与 `convergence.csv`、`incast.csv` 用同一个函数。收敛：从某一刻起到最先结束的流结束前 50 µs，每 50 µs 内最快流与最慢流的速率之比都不超过 1.1。均值只算收敛的运行，没收敛的次数在 `runs_not_converged`。
- 每批包数同时是起步时线速发出的包数。每批包数扫描 120 次，2026-12-24 完成，没有失败。
- 时钟误差的种子 = 1000 × (起步组号 + 1) + SEED，记在 `clock-runs.csv`；各个 ε 用同一组随机数按比例放大。逐个时间戳的误差加在发送时刻和到达时刻上，读当前时刻 t 时不加；两个到达时刻颠倒时 μ 取 C。

**逐条 CCT、FCT**（用户 2026-12-24，画 CDF 用）：`local/export_each.py weak-256|weak-128|strong-256|strong-128` 从已有原始结果导出 `results/local/train-<组>-{cct,fct}-each.csv.gz`，自检和缺的运行写在同名 `-each.md`。weak 256 四种算法 SEED 1–5 齐全；weak 128 缺 OSCAR 的 10 次（原始数据只在云端），DCQCN、HPCC 取自主环境 `1212-p0-s5-train`（只读），与表里存的云端结果逐次一致；strong 128 和 strong 256 各 40 次、strong 512（只有 DeepSeek-V3）20 次齐全（2026-12-25）。strong 下每条流更大：All-to-All 在 128 卡是 57.10、110.73 MiB，256 卡是 28.55、55.37 MiB（weak 是 14.27、27.68 MiB）。

**全部链路的吞吐**（用户 2026-12-24）：`local/export_ports.py` 从 strong 256 的原始结果导出 `results/local/train-strong-256-port-throughput.csv.gz`，每个有流量的交换机端口一行：总字节、发送时间（0.1 ms 采样里超过 1 Gb/s 的时间）、发送时的平均速率。含包头和 ACK；HPCC 的包多带 INT 头，字节数比另外三种多约 1.8%。40 次已齐（2026-12-25）。

**台阶场景和 256 卡拓扑抽查**（用户 2026-12-24）：`local/extra_runs.py`，四种算法各 1 次，SEED 1。台阶场景的流在 `local/flows/stair4.txt`；抽查用 128 卡的流文件，只换拓扑。

**台阶场景补到 15 次**（用户 2026-12-28）：每种算法再跑 `stair4-j1`–`j14`，起步时刻的扰动与 `join4` 同法（每条流各加 0–1 µs，SEED 1），原来的 `stair4` 是不加扰动的第 0 组。56 次全部正常结束。每次四条流的 FCT 和最大减最小在 `results/local/stair4-fct-gap.csv`；15 组的逐流速率（10 µs，含包头）和起止时刻在 `stair4-rates-each.csv.gz`、`stair4-runs-each.csv`（`local/export_stair4.py`，第一列 `start_set` 是组号）；曲线文件 `stair4-{rates,queue,runs}.csv` 仍是第 0 组单次，没有变。流大小按“均分带宽时每条流都约 8 ms”设计，所以这个差反映公平性。

**按拥塞窗口设目标**（用户 2026-12-28）：只把目标队列换成 q\* = D√(C·RTT_max/(μ·RTT))，RTT 是本批最后一个包从发送到收到 ACK 的时间（含排队），其余不变。开关 `PRONOIA_TARGET`（默认 0），补丁 `local/patches/pronoia-window-target.patch`，`setup.sh --window-target` 编成 `bin/pronoia-window-target`，定稿的模拟器没有动。`local/window_target.py run|table` 跑 `rtt4`、`join4` 各 15 次，批次 `rc1-local-wtarget`，结果 `results/local/window-target.csv`；起步时刻和 SEED 与定稿版的 15 次相同，30 次全部正常结束。
- 开关为 0 时跑 `rtt4-j0`、`rtt4-j3`、`join4-j0`，流完成时间、速率、队列、逐次更新记录都与定稿版逐字节相同。不同的只有 `stdout.log` 的耗时一行，和 `mix.tr` 开头端口速率表的记录顺序（同样 768 条；代码按指针地址排序，重新编译后顺序就变，与开关无关）。
- 开关为 0、为 1 各 3 次，参考实现逐 ACK 对照全部一致；另手算核对 3 次更新，也一致。
- `join4` 的发送端 8、9 与接收端同机架，16、32 跨机架，基础 RTT 并不相同（4.162、8.324 µs）。它与 `rtt4` 的差别是四条流依次起步，不能当 RTT 相同的对照。RTT 相同的对照没跑。

## 5. 规则

- 不改公式和代码结构，不改基线参数。要改先问用户。
- 结果写实测值（毫秒、MB、Gb/s），不写成理想值的倍数。
- 没跑的写“没跑”，失败的运行照实列出，不补数。
- 结果和文档只提交到本仓库的新分支；不动 `main`、`e2-e3-specs`、`pronoia-oscar-swift`，也不动另外两个仓库的 `pronoia` 分支，不合并。
