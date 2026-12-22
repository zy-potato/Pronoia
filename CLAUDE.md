# CLAUDE.md（Pronoia 仓库）

RC1（开题报告研究内容一）的发送端拥塞控制算法 Pronoia：设计、参考实现、部署脚本、验证结果与报告；SimAI 中的 C++ 实现在 fork 的 `pronoia` 分支上。用户：王志勇（GitHub zy-potato）。

**每次会话先读 [HANDOFF.md](HANDOFF.md)**：当前状态、下一步、待决定。本文件只放不常变的规则。任务编号只用 [docs/plan.md](docs/plan.md) 的 T1–T10，决定记在 [docs/decisions.md](docs/decisions.md)（U1–U8），平台一页纸 [docs/platform.md](docs/platform.md)，每份文档的用途见 [docs/README.md](docs/README.md)。

> **本分支 `pronoia-closed-loop` 的例外（用户 2026-12-22）：** 算法只有闭环，见 [docs/design-overview.md](docs/design-overview.md)；本地实验按 [docs/local-experiments.md](docs/local-experiments.md) 用 `local/` 的脚本跑，不经 `deploy/run.sh`。基线是 DCQCN、HPCC、OSCAR。常数要有出处、推导、敏感性三者之一。下面与此不同的，以这里为准。

## 回复

- 用中文，先给结论；做了什么、改了哪里、影响是什么、怎么跑，说清楚。用户输入法出问题时会用拼音，照常理解。
- **指标口径**（用户 2026-12-18）：完成时间等一律用**实际时间**（ms/µs）陈述，理想时间只放在括号里作参考（例："5.63 ms（理想 5.44 ms）"），不用"实际/理想"比值；理想时间按**含包头**的线速下界算（载荷 4096 B；线上：Pronoia 自 T5 方案 A 起 4148 B（数据包头 52 B，发送时刻留在发送端，与 DCQCN 相同；`rc1_pronoia.py` 按运行自动取），TIMELY 与 T5 A 之前的 Pronoia 4156 B（60 B）；主环境 `s5.py` 的 `makespan_over_ideal` 只算载荷，偏低约 1.4%）。公平性同时报 Jain 指数与最大/最小比（Jain 对不公平不敏感，两流 1.6 : 1 时仍有 0.95）。基线数字一律注明来自哪个 SimAI 批次，不说成"论文结果"。
- **评判口径**（用户 2026-12-18）：Pronoia 在每项指标上**至少比 DCQCN、TIMELY、HPCC 三种基线都好**（同拓扑、同负载、同 ECN 配置、同 SEED 集合）；同时不比原控制律明显变差。
- 每个数字注明来源（文件路径或运行目录）。**结论一律来自 SimAI**：微模型已停用（用户 2026-12-17，现在是算法设计与验证阶段），不再用它做任何量化或决策；`archive/microsim/` 只是历史记录。

## 硬规则

1. **仓库边界**（用户 2026-12-17 决定，优先于 SimAI-E2E CLAUDE.md 第 1、5 条与 HANDOFF 规则）：
   - Pronoia 的设计、参考实现、配置、实验规格、结果、报告、交接记录**只放本仓库**；
   - **Pronoia 的 C++ 代码在分支上**（用户 2026-12-17，代替原来的补丁）：SimAI-Sender 与 ns-3-alibabacloud-e2e 的 fork 上各有一条 `pronoia` 分支（Q3 需要时 SimCCL-e2e 也开），CC_MODE 12、`PRONOIA_*` 配置键、F1–F4 等修复以正常提交放在分支上，保留完整历史。推敲检出 `SimAI-Pronoia/network-sim` 的 `SimAI/` 与 `SimAI/ns-3-alibabacloud/` 跟踪 `pronoia` 分支，可以提交、推送到 `pronoia`；**不得推送 `e2e-main`**（检出的 `remote.origin.push` 只映射 `pronoia`，pre-push 钩子拒绝其他分支）。主分支 `e2e-main` 不动，基线不受影响；
   - 除此之外，SimAI-E2E、SimAI-Sender、ns-3-alibabacloud-e2e、SimCCL **不提交、不新增文件、不改文档**（不写它们的 `docs/simai-fixes.md`、`HANDOFF.md`），推敲检出的 SimAI-E2E 根仓库永不提交；
   - **平台缺陷例外**（用户 2026-12-17）：推敲中发现的 SimAI **平台**问题（不属于 Pronoia 算法的、主仓库以后也会遇到的），审阅确认需要修改的，按 SimAI-E2E 的规则在**主环境**修复：先确认不影响基线（`determinism.py --compare` 等），登记 `docs/simai-fixes.md`（`FIX-NNN` 六段格式，上游缺陷另记入文末"待提交上游的修复"，以后统一提 PR），按 ns-3/SimCCL → SimAI → 根仓库提交推送；再把推敲检出快进到新提交，把 `e2e-main` 合并进 `pronoia` 分支（不改写已推送的历史）、编译、`check.sh --infer`。首例：FIX-032（`GLOBAL_T` 被强制为 1）；

   - 实验一律经 `deploy/run.sh`，输出写本仓库 `runs/`（不写 SimAI-E2E 的 `SimAI-runs/`）。
2. **git（含提交、推送、tag）由 Claude 执行**（用户 2026-12-17 授权，适用于本仓库与主环境 SimAI-E2E 三层仓库）：每次提交前看 `git status`、只加相关文件、提交信息 `type(scope): 描述`；推送前确认工作树干净；不提交大文件与 `runs/**/raw/`；不改写已推送的历史、不 `--force`。推敲检出 `SimAI-Pronoia/network-sim`：根仓库与 SimCCL 等的 push 保持禁用（`DISABLED`），根仓库永不提交；`SimAI/`、`SimAI/ns-3-alibabacloud/` 只提交、推送 `pronoia` 分支（提交信息同样 `type(scope): 描述`，结尾带 Co-Authored-By 行）。**正在运行的脚本（`deploy/*.sh`）不要改**：bash 边读边执行，改了会破坏正在跑的批次（2026-12-17 一次批后处理因此失败）。
3. **内存上限**（SimAI-E2E 规则 4，本机 15 GB）：仿真 `systemd-run --user --scope -q -p MemoryMax=6G -p MemorySwapMax=0`，编译 `MemoryMax=7G`；`deploy/` 的脚本已自动加上。不要用 `ulimit -v`。不要同时运行超过内存允许的仿真。
4. **先验证，发现错误立刻停下**；`deploy/check.sh` 不全部通过，就不使用该部署产生的任何结果。
5. **基线**只有 DCQCN、TIMELY、HPCC，用 SimAI-E2E 中的实现与 HPCC 论文参数，**不改算法、不调参**（SimAI-E2E 规则 7）。
6. **不编造数据**：没有跑出来的数字不写；单个 SEED 不能下结论。正式结果每组 ≥5 个 SEED，报告均值、P50、P99 和置信区间，对照组的拓扑、负载、监控设置、SEED 集合必须相同。
7. **算法的简洁性**：控制律中的**数值常数**（如 $x=0.2y$ 的 0.2）必须有文献出处（最终控制律 4 个，都来自 OSCAR：RTT₀/2、3 个 ACK、0.001、$D\le$ RTT_max/2；DCTCP 的 1/16 随 ECN 上界在 T5 删除）；不加无出处的经验值和额外变量。**结构性设计**（如 $R_0=C\cdot S/B$、$u=1-(d-D)/T$）是 Pronoia 自己的贡献，不需要出处，审阅时也不要因为"找出处"而把它们说成别人的方法、降低创新性（用户 2026-12-17）。改控制律前先问用户。
8. **同步**（用户 2026-12-18 精简）：改动算法或 SimAI 实现时同时更新——**分支代码**（`pronoia` 分支上提交）+ [docs/code-map.md](docs/code-map.md)（文件、函数、配置键有变化时）+ `docs/design-overview.md`（控制律变化时）+ `deploy/expected.txt`（指纹变化时，附原因）+ `src/reference/pronoia.py`（控制律变化时）。验证按下面的"最小验证集"；`simai/tests/ref_vs_trace.py` 只在控制律改动时跑 1 个用例。
9. **实验场景以主环境文档为准**（用户 2026-12-17）：设计任何实验（含微基准、诊断用例）之前，先读 [docs/experiments.md](docs/experiments.md) 列出的主环境文档，至少 `~/research/projects/network-sim/docs/scenario-plan.md` 第 2–4 节与 `s5-matrix.md` 第 4–5 节；规格中写明对应 4.4 节哪一行、哪个 `p0-s5-*` 批次，输入与之相同；真实栈中通常不出现的流量（如 T-RO51 跨 rail）只作机制分析并写明条件。

## 最小验证集（用户 2026-12-18）

| 改动类型 | 必须的检查 | 不需要 |
|---|---|---|
| **控制律**（`HandleAckPronoia`、`AddQueuePair`/`PostMessage` 的 Pronoia 分支、`pronoia.py`） | 编译；`check.sh --infer`（指纹预期会变：确认基线三项不变后更新 `expected.txt` 并写原因）；`ref_vs_trace.py` 1 个用例（带 `PRONOIA_TRACE 2` 的 1 次小运行） | 多个用例的参考对照；重跑旧批次 |
| **平台或先验通道**（`common.h`、`entry.h`、`Sys`/`NcclFlowModel`、包头；不改控制律） | 编译；`check.sh`（确定性、基线逐字节不变、默认 Pronoia 指纹不变）；改了推理路径加 `--infer`；改了先验通道加 1 次 `coll_prior_check.py`；可能影响基线的改动另跑 1 个基线训练用例与主环境批次逐字节比较 | `ref_vs_trace.py` |
| **只跑实验**（代码不变） | 无新的验证运行：核对批目录 `pronoia-deploy.json` 的提交与最近一次通过 `check.sh` 的相同、`pronoia_sources_dirty` 为 false | `check.sh`、任何对照运行 |

## 实验清单（用户 2026-12-18）

每个任务开工前先列实验清单（[docs/experiments.md](docs/experiments.md) 第 3 节的表：实验、目的＝验证/性能、必要性、运行数、耗时、可省项），**用户批准后再跑**；不得在清单外加验证或诊断运行，确需增加时先停下来说明。

## 命名（用户 2026-12-18，[docs/naming.md](docs/naming.md)）

实验 `rc1-<T编号>-<目的>`（如 `rc1-t5-prior`）；用例 `<负载>-<拓扑>-<CC/变体>[-<配置后缀>]`（如 `trm-tor-pronoia_cp1-e05`、`inc64x4m-tor-hpcc`）。旧批次不改名，旧缩写（`law`、`m29`、`cN`、`e05`、`stagger`、`join` 等）的含义查 naming.md。

## 常用命令

```bash
deploy/deploy.sh   [检出]            # SimAI 与 ns-3 切到 pronoia 分支 + 编译（约 6 分钟）；检出默认 ../network-sim
deploy/check.sh    [检出] --infer    # 确定性、基线不变、Pronoia 与已验证结果逐流相同
deploy/run.sh      [检出] <实验 id> [--only a,b] [--repeats 5] [--tag x] [--jobs n]   # 实验 id = simai/experiments/ 下的目录
deploy/undeploy.sh [检出] --build    # 切回 SimAI-E2E 指向的提交并重新编译
python3 simai/analysis/rc1_pronoia.py --e2e ../network-sim <批目录> [--ref <p0-s5 批目录>]
python3 simai/analysis/rc1_pronoia.py --e2e ../network-sim --coflows <s5/in-mb2 生成目录> <运行目录>...
python3 simai/analysis/rc1_pronoia.py --e2e ../network-sim --fct-hash <运行目录>...
python3 simai/analysis/fairness.py <rc1-pronoia-fair 批目录>   # 两流份额比、Jain、收敛时间；Incast 指标
python3 simai/tests/ref_vs_trace.py <运行目录>          # 参考实现逐批对照（控制律改动时 1 个用例，需 PRONOIA_TRACE 2；只认代码收敛后的插桩格式）
python3 simai/analysis/t5_prune.py --base <变体> --item <变体> <批目录>...   # 剪枝判定（门限见 decisions.md U8）
python3 simai/tests/coll_prior_check.py <运行目录>      # 集合通信 B 的独立核对（先验通道改动时）
python3 simai/analysis/t5_train.py <批或运行目录>        # 训练指标：迭代时间、CCT、队列峰值、PFC
python3 simai/analysis/t5_event_replay.py <运行> <工作目录>   # 一次 ECMP 冲突的回放与候选推演（需 PRONOIA_TRACE 2、QLEN 1 µs）
~/venvs/analysis/bin/python simai/analysis/workload_figs.py <TR-M 运行> <TR-D 运行>   # docs/workload.md 的图
```

## 目录布局

```
~/research/projects/network-sim        课题主环境：只读（对照基线结果、复制推理流），不部署、不跑 Pronoia
~/research/projects/SimAI-Pronoia/CLAUDE.md  一行 @Pronoia/CLAUDE.md：在 ~/research/projects/SimAI-Pronoia 启动时自动加载本文件
~/research/projects/SimAI-Pronoia/Pronoia    本仓库
~/research/projects/SimAI-Pronoia/network-sim  SimAI-E2E 的独立递归克隆（根仓库与主环境同一提交、push 禁用）；SimAI/ 与 ns-3 在 pronoia 分支上，编译、跑实验
```

启动：`cd ~/research/projects/SimAI-Pronoia && claude --add-dir ~/research/projects/network-sim`（主环境只读）。`deploy/` 的脚本省略检出参数时默认用 Pronoia 旁边的 `network-sim`，在哪个目录调用都一样。不要整目录复制主环境：`bin/SimAI_simulator`、RUNPATH、CMake 缓存都是绝对路径，会调用到主环境的二进制。推敲期 `pronoia` 分支不合并进 `e2e-main`；算法定型、并入课题主线要等用户明确决定（`docs/deploy.md` 第 7 节）。

## 参考文献与绘图

- 参考文献在 `references/`（32 篇，`序号-简称.pdf`，如 `7-OSCAR.pdf`、`3-DCTCP.pdf`）。核对常数或引用出处时读原文并注明页码/节号，不凭记忆断言。
- 图要达到 CCF 论文的水准：结果图浅色填充加阴影线（黑白打印可分辨）、白底、浅色横向网格、无上右边框，导出矢量 PDF 与 300 dpi PNG；架构图、流程图用 draw.io 画，不用临时手写 SVG。工具（2026-12-17 装好）：skill `drawio`（jgraph 官方，Mermaid 或 XML → `.drawio` → PDF/SVG/PNG，命令 `drawio`，即 `~/.local/bin/drawio`）；skill `scipilot-figure-skill`（matplotlib/seaborn 数据图，Python 用 `~/venvs/analysis/bin/python`）。图的源文件（`.drawio`、绘图脚本）与导出的 PDF/PNG 一起入库。

## 会话结束前

覆盖写 `HANDOFF.md`（只放当前状态、未提交的改动、下一步、待用户决定，保持一页，不写历史）；在 `docs/plan.md` 更新任务状态；用户的决定写进 `docs/decisions.md`；新报告放 `reports/` 并在 `reports/README.md` 登记。
