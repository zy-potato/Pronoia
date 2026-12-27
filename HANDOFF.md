# HANDOFF（Pronoia 仓库）

> **本分支 `pronoia-closed-loop`**（2026-12-22）：只有闭环的 Pronoia，面向 AI 训练，没有先验。算法见 [docs/design-overview.md](docs/design-overview.md)，代码见 [docs/code-map.md](docs/code-map.md)，精简过程和数据见 [simai/experiments/rc1-loop-steps/README.md](simai/experiments/rc1-loop-steps/README.md)。本地实验的清单、命令和调参方向见 [docs/local-experiments.md](docs/local-experiments.md)，给本地 Claude Code 的提示词见 [docs/local-claude-code-prompt.md](docs/local-claude-code-prompt.md)。C++ 在 SimAI-Sender 与 ns-3-alibabacloud-e2e 的同名分支。下文写的是带先验的主线版本，未随本分支改。

> **2026-12-23，本地：已定稿**（SimAI-Sender `6ee64c5`、ns-3 `21f3f20`；三个仓库都已推送到 `pronoia-closed-loop`）。小场景、weak 128 卡和 weak 256 卡（两模型、四算法、SEED 1–5）的正式数据已完成（`results/local/`），`results/local/figs/` 里的图只是草稿，不进论文：指标选取用户要另行讨论，Claude 不再画图，只跑实验、出数据（用户 2026-12-23）。strong 128、256 卡（SEED 1–5，含逐条 CCT、FCT 和 256 卡链路吞吐）、消融和敏感性（strong 256 卡，DeepSeek-V3，SEED 1–5）、strong 512 卡（DeepSeek-V3，SEED 1–5，含逐条 CCT、FCT）、目标队列扫描、时钟误差、weak 128/256 的逐条 CCT 和 FCT 也已完成。时钟误差噪声模式已补 600、800 ns（60 次，用户 2026-12-25）。按拥塞窗口设目标的 30 次（论文 4.3 节一句话，`results/local/window-target.csv`）已完成；RTT 相同的对照没跑，等用户决定（用户 2026-12-28）。后台没有在跑的实验。每张图用哪个文件和一页总结见 [docs/paper-data.md](docs/paper-data.md)。1024 卡不跑。范围和分组见 [docs/local-experiments.md](docs/local-experiments.md)。

> 先读 [CLAUDE.md](CLAUDE.md)（规则、最小验证集、实验清单、命名），再读本页；文档用途见 [docs/README.md](docs/README.md)，用户的决定见 [docs/decisions.md](docs/decisions.md)（U9 起为 2026-12-20 以后）。会话在 `~/research/projects/SimAI-Pronoia` 启动（主环境 `~/research/projects/network-sim` 只读，`--add-dir` 加入）。
> **本页在分支 `e2-e3-specs`**（`main` 停在 2026-12-19 的 `7c680a6a`）。OSCAR、Swift 相关的实验和结果在审核分支 **`pronoia-oscar-swift`**（同一仓库）。读之前先 `git fetch && git checkout <分支>`；两个分支都没有合并进 `main`。
> 本页只写现状与指针；数字和细节在每条后面的文件里。读表用 `results/` 下的 csv 和 `simai/analysis/*.py`，不要把 `runs/` 全读进来。

## 1. 当前算法（2026-12-22）

- **控制律**：T5 收敛后的最终形式 win1_f30（[docs/code-map.md](docs/code-map.md)、[docs/design-overview.md](docs/design-overview.md)，参考实现 `src/reference/pronoia.py`）。闭环每批 ACK 测**前向单向时延**（发送端本地记发送时刻，接收时刻在 ACK 里），**不读 ECN**；交换机的 $K_{min}$ 只用来定目标排队时延 $D=\min(K_{min}/C,\ RTT_{max}/2)$。design-overview 第 16、38 行“ACK（…ECN）”的写法已过时，以第 83、96 行和 code-map 为准。
- **分支与提交**（fork 仓库，均已推送）：
  - `pronoia`：SimAI-Sender `9457538`、ns-3-alibabacloud-e2e `dc6a382`。在 E2 所用的 `8687415` / `668fb9a` 之上只加了默认关闭的键：`INIT_RATE_N`（DCQCN/HPCC 静态 C/N 起步；`67b4342` / `b9b035e`）和敏感性键 `PRONOIA_W`、`PRONOIA_A`、`PRONOIA_N_MIN`、`PRONOIA_D_FRAC`（默认即原值）。默认下 11 个核对用例逐流相同（[rc1-sens/README.md](simai/experiments/rc1-sens/README.md)）。
  - `pronoia-oscar-swift`（审核分支）：SimAI-Sender `13ec422`、ns-3 `f676375`，在 `pronoia` 之上加 OSCAR（CC_MODE 13）和 Swift（CC_MODE 14）。移植、逐点对照，以及目标队列和估计周期改为所有流共用一个值的更正：该分支 `simai/experiments/oscar-swift-repro/README.md`。
- **开关**：`PRONOIA_PRIOR 0` = 只闭环（关掉先验）；`PRONOIA_COLL_PRIOR 2` = 训练集合通信用先验（所有训练运行都开）；`PRONOIA_TRACE` 只用于诊断。
- **另开的工作**：用户 2026-12-22 决定在新分支上精简闭环控制律（U12）。定稿前不要改 `pronoia` 分支；定稿后完整 Pronoia 和只闭环的结果都要按新公式重跑，基线不用。

## 2. 各批实验（SimAI，云端 4 核 15 GB）

| 批次（`runs/202612/…`） | 做了什么 | 结论 | 表 / 说明 |
|---|---|---|---|
| `1220-rc1-t5-fix-s1-5`、`-ro51-s1` | E2：最终控制律，TR-μ / TR-M / TR-D / 推理，两种 ECN，5 SEED | 训练与 Incast 好于 DCQCN、TIMELY、HPCC；不如的项：KV、TR-D 峰值（见下） | [rc1-t5-fix](simai/experiments/rc1-t5-fix/README.md) |
| `1220-rc1-t5-ablate` | E3′：只闭环（`PRONOIA_PRIOR 0`） | 先验在 Incast 上压低队列和 PFC，对训练几乎没有影响 | [rc1-t5-ablate](simai/experiments/rc1-t5-ablate/README.md) |
| `1220-rc1-t5-base-paper`、`1221-rc1-t5-base-{ro51-s1,infer}` | 三种基线重跑（保留 raw） | 与 SimAI-E2E 的 p0-s5 批逐项相同 | [rc1-t5-base](simai/experiments/rc1-t5-base/) |
| `1221-rc1-t5-static-s1-5` | DCQCN/HPCC 手设 C/N 起步（TR-μ，240 次） | N 固定时与先验效果相同；HPCC 慢约 5%（U_TARGET 0.95） | [rc1-t5-static](simai/experiments/rc1-t5-static/README.md) |
| `1221-rc1-dyn-n-s1-5` | N 随波次变化的 Incast（400 次） | 先验没有全面赢过手设 C/N；波次重叠时先验失效（不算还在跑的流） | `results/simai/2026-12-21-dyn-n/` |
| （没有新跑） | TR-D 峰值来源 | 环形相位开始时多条线速流 ECMP 撞同一上行，四种算法同一端口 | `results/simai/2026-12-21-trd-peak/README.md` |
| `1221-rc1-sens-small` | 四个常数敏感性，只闭环，270 次 | 完成时间变化 ≤ 3%；D 上限决定稳态队列 | `results/simai/2026-12-21-sens/`、[rc1-sens](simai/experiments/rc1-sens/README.md) |
| 审核分支 `1221-rc1-conv-*` | 收敛与稳定性，7 种算法（210 次 + OSCAR 重跑） | Pronoia 各场景均分带宽；OSCAR 以 `oscar-tq3` 为准 | 审核分支 `simai/experiments/rc1-conv/README.md`、`results/simai/2026-12-21-conv/` |
| 审核分支 `1221-rc1-mjob-s1-5` | 两作业共享瓶颈（70 次） | Pronoia 峰值最低，但突发作业完成约 1.65 倍理想 | 审核分支 `simai/experiments/rc1-mjob/README.md` |
| 审核分支 `1221-rc1-oscar-swift-incast` | OSCAR、Swift 两档在 TR-μ（360 次） | 64 流时峰值 22–23 MB；只闭环 25 MB 且 PFC 更多；完整 Pronoia 0.23 MB | 该批 `*/s*/summary.json` |

**哪些在仓库里**：每次运行的 `summary.json`、`manifest.json`、`run.conf`，和出图用的 `derived.json`（`simai/analysis/keep_derived.py`）。**哪些不在**：`raw/`（每次可达 380 MB，合计 > 15 GB），只在云端机器上；已跑完批次的 raw 用 gzip 压缩，机器回收后可能丢失。需要时按批次的 `manifest.json` 和规格重跑：`deploy/run.sh <SimAI-E2E> <实验> --only <用例> --repeats <k> --tag <名>`（基线、推理已重跑验证逐项相同）。

## 3. 正在跑、排队、压后（2026-12-22 02:00Z）

- **正在跑**：0.5 BDP 基线训练 `1221-rc1-t5-base-e05`（30 次，约 1/3）；审核分支 OSCAR/Swift 对比 `rc1-oscar-swift`：TR-M × T-ToR 约一半，其后 TR-D × T-ToR、TR-M × T-RO51（SEED 1）。推理对比暂不跑（U14），已跑完的推理数据保留。
- **排队**：`rc1-scale` 512 卡计时一次，用 HPCC（基线不受精简影响），在 0.5 BDP 基线之后。
- **压后（U12）**：只闭环补齐 `rc1-t5-ablate2`（22 次）、敏感性训练 `rc1-sens` 的 train（9 次），等精简后的公式定稿。`rc1-t5-ablate2` 里含推理用例，开跑前先和用户确认是否保留。
- **还没做**：最终中英文两套图（U11），训练数据齐了以后扩展 `simai/analysis/e2_figs.py` 出图。

## 4. 注意

- 云端机器只在实验会话工作时开着，会话停下约 10 分钟就被回收；长批次用 `setsid nohup` 脱离会话，回收后从断点续跑（未完成的运行目录移到 `runs/.abandoned/`，否则 `rc1_pronoia.py` 遇到 `.old-*` 目录会出错）。
- 训练运行 `--jobs 1`；基线不改算法、不调参；SimAI-E2E 本身不提交任何东西。
- 旧规格（`rc1-t5-screen`、`-kv`、`-prune` 等用 `PRONOIA_FAIR`/`WIN`/`ABL` 的）只能在收敛前的提交上重跑（各 README 已写明）。
- 2026-12-19 的上一版本页见提交 `7c680a6a`。其中的 KV 修正候选（KV-1、KV-2）没有实施，E2 用的是收敛后的默认控制律。
