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
| `strong512` | 1，负载与 weak 相同（`tr-m_512g`） | DeepSeek-V3，Pronoia SEED 1；三个基线用云端结果（`local/ref/train-512-baselines.csv`，取自 `e2-e3-specs` 的 `rc1-scale/README.md`） | 1 |
| `strong-ablation`、`strong-sens` | 2，256 卡 | DeepSeek-V3，版本和取值同第 3 节，完整版与 `strong256` 共用 | 20 + 20 |

负载在 SimAI-E2E 的 `workloads/generated/s3-train/tr-{m,d}-strong_{128,256}g`（不提交到那边）：`tr-m` 取自 `e2-e3-specs` 提交 `7a073e73`；`tr-d` 用 `train_workload.py tr-d --layers 4 --seed 1 --gpus 128 --mbs 4` 和 `--gpus 256 --mbs 2` 生成。四个 `workload.txt` 的 sha256 都核对过。监控窗口 3 秒。结果文件名写明 `train-weak-<卡数>` 或 `train-strong-<卡数>`，运行目录分别在 `*-rc1-local-train-*` 和 `*-rc1-local-strong-*`。

**1024 卡**（用户 2026-12-23：尝试跑一下）。`scale1024`：DeepSeek-V3，每张卡 1 条序列，四种算法，SEED 1，共 4 次，排在 strong 之后。它属于 weak scaling；strong 的总训练量在 512 卡已经是每张卡 1 条，不能再分。拓扑和负载在 SimAI-E2E 里生成，不提交到那边：

- 拓扑 `topo/s1/T-ToR_1024g`：`gen_Topo_Template.py -g 1024 -gt H100 -l 0.001ms -topo DCN+ -bw 400Gbps -npa 16 -psn 16 -app 64`。64 台 ToR、16 台 spine，每台 ToR 16 上 16 下，1:1。同一生成器能逐字节重现 `T-ToR_512g`。sha256 `ea4ebcbdae5e605ba63f8d3922db8f90b572d493166ccea2e822211dd541496e`。
- 负载 `tr-m_1024g`：`train_workload.py tr-m --gpus 1024 --layers 2 --mbs 1 --seed 1`。sha256 `e67f5a85027c73308900f8746846f16f5f7378a2597af7b38942ab4fefcbd8e9`。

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

## 4. 规则

- 不改公式和代码结构，不改基线参数。要改先问用户。
- 结果写实测值（毫秒、MB、Gb/s），不写成理想值的倍数。
- 没跑的写“没跑”，失败的运行照实列出，不补数。
- 结果和文档只提交到本仓库的新分支；不动 `main`、`e2-e3-specs`、`pronoia-oscar-swift`，也不动另外两个仓库的 `pronoia` 分支，不合并。
