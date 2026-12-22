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

所有东西都在 `Pronoia/` 的上一级目录里（上面是 `~/SimAI-Pronoia`，换成别的目录也一样）：`Pronoia/`（本仓库）、`network-sim/`（SimAI-E2E、SimAI-Sender、ns-3）、`bin/`（两个仿真器）、`runs/`（每次运行的原始结果）。`~/SimAI` 不会被碰到，脚本不装任何软件、不改系统设置、不删文件。缺依赖时 `setup.sh` 只列出名字。

**OSCAR 怎么来。** `setup.sh` 从 `pronoia-oscar-swift` 分支取固定的提交（`local/versions.env`），在编译目录里打上 `local/patches/oscar-shared-target.patch`，编译成单独的 `bin/oscar`。不改那条分支，本地克隆的推送地址也已关掉。补丁是必须的：GitHub 上那条分支停在更正之前（ns-3 `26e6cbe`，每条流用自己的目标队列，四流先后加入时吞吐最大与最小相差 12 倍）；更正后的提交（ns-3 `f676375`、SimAI-Sender `13ec422`，所有流共用一个目标队列和估计周期）没有推上来。补丁照该分支 `oscar-swift-repro/README.md` 写的更正重做，6 个收敛场景（SEED 1）的结束时刻和峰值队列与更正后的已有结果完全相同；DeepSeek-V3 训练 5 个 SEED 的迭代时间也逐个相同。DCQCN、HPCC、Pronoia 用同一个仿真器 `bin/pronoia`，因为新分支上三种基线的结果与原来逐字节相同（`deploy/check.sh`）。

**怎么跑。** 一组一条命令，中断后原样再运行一次就接着跑；`--dry-run` 只看还剩多少。

```bash
python3 Pronoia/local/bench.py run incast            # 跑一组，跑完自动出表
python3 Pronoia/local/bench.py status                # 每组完成了多少
python3 Pronoia/local/bench.py table                 # 只出表，不跑
```

表和出图数据在 `Pronoia/results/local/`：`<组>.md` 是表，`<组>.csv` 每行是图上的一根柱子或一个点（均值、95% 区间、次数），`<组>-runs.csv` 是每次运行的原值，`convergence-rates.csv` 是每条流的速率随时间的变化。

## 2. 最终实验清单

基线是 DCQCN、HPCC、OSCAR，参数都不调。所有组 SEED 1–5。Incast、收敛、消融、敏感性每个点 15 次不同的运行：SEED 只影响 ECMP 选路，所以 16、32 打 1 和突发用 3 组起步时刻（各流错开 0–1 µs）× 5 个 SEED；8 打 1 和四流收敛换 SEED 几乎不变，改用 15 组起步时刻，各跑一次。鲁棒性每个点 5 个 SEED。

| 组 | 内容 | 对应的图 | 次数 | 现有数据 |
|---|---|---|---|---|
| `train` | DeepSeek-V3（TR-M）和 Llama 3（TR-D），T-ToR，128 卡，推荐版 | 训练四个子图：迭代时间、集合通信完成时间、P99 流完成时间、峰值队列；PFC 写进正文 | 10 | 云端 10 次跑完：迭代时间 188.5 ms（OSCAR 196.7、HPCC 203.3、DCQCN 230.7）和 169.3 ms（184.2、181.4、179.8）。参数不再变的话，本地跑一遍作复核 |
| `train-base` | DCQCN、HPCC 在同样的训练上重跑 | 集合通信完成时间那个子图 | 20 | **可能不用跑。** 迭代时间、P99 流完成时间、峰值、PFC、按流大小分档、队列长度分布都已有，出表时自动并入（`local/ref/`）。只缺全部集合通信的完成时间；主频道的记录说这批（`1220-rc1-t5-base-paper`）的原始数据还在（未核对），先等那边用 `simai/analysis/collectives.py` 重算，算不出再跑。OSCAR × DeepSeek-V3 全部都有 |
| `train-oscar-llama` | OSCAR × Llama 3 | 同上 | 5 | **可能不用跑。** 同上，批次是 `1222-rc1-oscar-swift-trd-tor`，5 次已完成，也只缺集合通信的完成时间 |
| `incast` | 8、16、32 打 1，4 和 16 MiB | 最慢流的完成时间、峰值队列 | 360 | 四种算法云端都跑过（`results/simai/2026-12-22-round2/`）；本地一起重跑，论文用本地的 |
| `convergence` | 四条流先后加入、两种 RTT、长流遇到突发 | 每条流的速率随时间变化，和 HPCC 并排 | 180 | 同上 |
| `robust` | 4、12、24、48 打 1；两个任务共用链路；流数随波次变化（最多 64 打 1） | 鲁棒性 | 144 | 同上 |
| `ablation` | 各去掉一个设计点：起步窗口改回一个 BDP；所有流同一个目标；一个回路补差距 | 消融 | 360（其中 90 与前面的组共用） | 云端跑过，见第二轮的表 |
| `sweep` | 4 个常数各取 2–3 个附近的值（第 5 个是起步之后两个 BDP 的窗口，取自 BBR，不扫） | 敏感性，放附录 | 990（其中 90 共用） | 云端跑过，见第二轮的表 |
| `train-ablation` | 同样的消融，DeepSeek-V3 训练 | 消融 | 20（其中 5 与 `train` 共用） | 没跑 |

**集合通信完成时间怎么算**（`simai/analysis/collectives.py`）：一次集合通信是一个通信组的一次操作，从组内第一条流开始，到最后一条流结束。DeepSeek-V3 一次迭代有 416 次：专家并行 AllToAll 128 次，专家参数的 AllGather、ReduceScatter 各 128 次，其余参数的 AllGather、ReduceScatter 各 16 次。报全部次数的均值、P99 和最大值，再按类型分开报均值。早先报告里的“集合通信平均时间”（约 35 ms）只是 0 号卡看到的 16 次，还含排在别的操作后面等待的时间，不再使用。

**论文图要的数据从哪里来**（`results/local/`，`train` 组出表时生成）：

| 图 | 文件 |
|---|---|
| 训练主图：迭代时间、集合通信、P99 流完成时间 | `train.csv` |
| 训练主图：队列长度的累积分布 | `train-queue-cdf.csv`：交换机全部出端口、按时间加权、含空队列 |
| DeepSeek-V3 细看：按流大小分档的 P99 | `train-by-size.csv`：毫秒和 slowdown 都有。用户 2026-12-22 倾向不画小于 4 MiB 的一档（DeepSeek-V3 里 3840 条，DCQCN 在这一档最好），数据照样算出来，图注写明范围 |
| DeepSeek-V3 细看：队列、吞吐随时间 | `train-busiest-ports.csv`：最忙的 5 个端口，每 100 µs 一个点 |
| 收敛 | `convergence-rates.csv` |
| 参数敏感性：DeepSeek-V3 的迭代时间 | 起步窗口 $T_0/4$ 是 188.5 ms，$T_0/2$ 是 188.9 ms（云端各 5 次，`results/simai/2026-12-22-round2/train-trm-runs.csv`）；$T_0/8$ 由 `train-tune` 给出，没跑 |
| 多打一：完成时间；队列随时间 | `incast.csv`；队列随时间的曲线取该次运行的 `raw/monitor/qlen.csv`（每 1 µs） |

这些记录脚本默认都开着（每 1 µs 的队列、每 100 µs 的吞吐、逐流的完成时间），不用另外设置。每次训练留下 `detail.json` 和 `metrics.json` 就够出图，`raw/` 可以压缩。

256、512、1024 卡没有列入：这条分支上没有对应的用例；主频道在 `rc1-scale` 里准备规模实验。

**先后顺序。** `incast convergence robust` → `train` → `train-tune`（第 3 节，定下最终参数）→ `ablation train-ablation sweep` → `train-base train-oscar-llama`（只在主频道算不出集合通信时间时跑）。最终参数若有改动，前面 Pronoia 的数据要按新参数重跑，基线不用。

**要多久、占多少。** 云端实测，每次运行单线程：小场景 2–18 秒、约 0.15 GB 内存；DeepSeek-V3 约 45 分钟 CPU、0.2 GB 内存、0.3 GB 磁盘；Llama 3 每次 5 个并行、与别的任务抢 CPU 时墙钟 102 分钟，独占一个核约 1 小时（推测），0.2 GB 内存、0.15 GB 磁盘。八核上脚本默认同时跑 7 个（内存不够时自动减少），单核速度相近时，小场景的三组约十几分钟，`train` 约 2 小时，全部清单约 10 小时，不跑两组基线训练约 7 小时（推测，按核数折算）。

## 3. 可以继续调的方向

公式不动，只动 `simai/configs/pronoia.conf` 里的键。云端在小场景里试过附近的取值，训练里没试的都写明了。

| 方向 | 改什么 | 小场景结果（云端，15 次均值） | 期望在训练里看到什么 | 云端训练 |
|---|---|---|---|---|
| 起步再减半 | `PRONOIA_W 0.125` | 16、32 打 1 的峰值从 1.69、3.82 降到 0.85、1.96 MB；8 打 1 从 0.39 升到 0.57；突发完成从 0.41 到 0.46 ms | 峰值队列更低；风险是一批只剩 8 个包，$\mu$ 量得粗，迭代时间变长 | 没跑完整训练。缩短的训练（4 个 SEED）：峰值 0.85 对 0.93 MB，时间 20.79 对 20.85 ms |
| 稳态队列更短 | `PRONOIA_D_FRAC 0.1` | 32 打 1 稳态队列从 337 到 236 KB；恢复从 126 到 206 µs；四流收敛 15 次里有 1–2 次没达到 | 峰值队列略低 | 没跑完整训练。缩短的训练：峰值 0.92 对 0.93 MB，时间 20.88 对 20.85 ms，看不出好处 |
| 份额小时测得更稳 | `PRONOIA_N_MIN 6` | 16 打 1 的不齐从 1.21 到 1.11，其余不变 | 迭代时间、P99 流完成时间略好 | 没跑完整训练。缩短的训练：峰值 1.01 对 0.93 MB，时间 20.89 对 20.85 ms，看不出好处 |

已经试过、不用再跑：`PRONOIA_W 0.5`（峰值 1.12 MB）、`PRONOIA_W 0.25` 加 `PRONOIA_D_FRAC 0.25`（峰值 1.19 MB，SEED 4 出现 7 次 PFC）、`PRONOIA_D_FRAC 0.2`（只在缩短训练里试过，峰值 1.13 对 0.93 MB）。如果更看重收敛快，$D$ 从 1/7 加到 1/5 两种 RTT 的四流收敛从 2.2 降到 0.8 ms，突发后的恢复从 126 降到 78 µs，代价就是训练峰值。

命令和判断：

```bash
python3 Pronoia/local/bench.py run train train-tune                                  # SEED 1–5 选参数
python3 Pronoia/local/bench.py run train train-tune --seeds 6-10 --only 'pronoia_w0125$'  # 只对选中的一个，用没用过的种子确认
```

1. 看 `train-tune.md` 里逐种子的配对差。采用一个候选，要同时满足：峰值队列的差是负的，95% 区间不含 0；迭代时间的差不大于 1%（约 1.9 ms），或者区间含 0；PFC 是 0。
2. 用 SEED 6–10 再比一次，方向相同才算数。`--only` 换成选中的名字，默认版也要跑这 5 个种子：`run train --seeds 6-10 --only trm`。
3. 候选都不满足就用默认值，不再扫更多取值。流完成时间已经贴着理想均分带宽，剩下的迭代时间主要来自路径碰撞，调速省不出来（第二轮的“上界”）。

**每个常数的依据**（用户 2026-12-22 同意：出处、推导、敏感性三者有一个即可）见 [design-overview.md](design-overview.md) 第 5 节。改了取值，就要用 `sweep` 和 `train-tune` 说明附近取值结果也稳；只在一个点上好用的值不采用。

## 4. 规则

- 不改公式和代码结构，不改基线参数。要改先问用户。
- 结果写实测值（毫秒、MB、Gb/s），不写成理想值的倍数。
- 没跑的写“没跑”，失败的运行照实列出，不补数。
- 结果和文档只提交到本仓库的新分支；不动 `main`、`e2-e3-specs`、`pronoia-oscar-swift`，也不动另外两个仓库的 `pronoia` 分支，不合并。
