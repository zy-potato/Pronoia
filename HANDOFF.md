# HANDOFF（Pronoia 仓库）

> 新会话先读本文件，再读 [CLAUDE.md](CLAUDE.md)（硬规则）。在 `~/research/projects/SimAI-Pronoia` 启动 Claude Code 时，那里的 `CLAUDE.md` 会自动引入本仓库的规则。
> 维护：每个阶段结束更新"当前状态""阶段计划"的状态列与"会话日志"。

## 1. 当前状态（2026-12-17，本机）

- **阶段 2 完成**（2026-12-17）：`reports/2026-12-17-patch-review.md`。补丁审阅 9 项；修 3 处实现缺陷（F1 $R_0$ 夹到 `[MIN_RATE, C]`，F2 持久 QP 规则的无符号下溢，F3 ECN 映射缺项与 `L2_ACK_INTERVAL ≠ 1` 时拒绝运行）；编译警告无一来自补丁；修复前后 `check.sh --infer` 都全部通过（确定性、基线与 p0-s5 逐项相同、Pronoia 与云端逐流相同）。**推敲检出处于部署状态**（补丁 + F1–F3 已编译），可直接试验。
- **下一步：阶段 3（公平收敛）**：先在 `microsim/review_checks.py` 中实现候选 (b)、(c)（参考实现加开关，不改默认），比较公平性（同/异 RTT 两流、错开启动、后加入流）且不能伤害 Incast CCT、稳定性、队列；再在 SimAI 中对比（`rdma-hw.cc` 加配置键选候选，`check.sh` 仍须通过），取较好者，四处同步（CLAUDE.md 规则 8）。
- 阶段 1（2026-12-17）：`reports/2026-12-17-onsite-review.md`。
- 算法：D1–D6 已定，最终控制律见 `docs/design-overview.md`；4 个文献常数。
- 云端初步验证（每配置 1 个 SEED）：`reports/2026-12-17-final-validation.md`、`results/simai/2026-12-17-simai.txt`。本机已部署并通过 `check.sh --infer`（阶段 2），与云端逐流相同。
- 参考文献 33 篇在 `references/`（`序号-简称.pdf`，2026-12-17 补 `33-Varys.pdf`，作为相关工作对比；$C\cdot S/B$ 是 Pronoia 自己的结构设计）。

## 2. 目录布局与启动（用户 2026-12-17 确定）

```
~/research/projects/
├── network-sim/              课题主环境（SimAI-E2E）：推敲期对 Pronoia 只读
└── SimAI-Pronoia/
    ├── CLAUDE.md             一行 @Pronoia/CLAUDE.md（不在任何 git 仓库中）
    ├── Pronoia/              本仓库（github.com/zy-potato/Pronoia）
    └── network-sim/          SimAI-E2E 的独立递归克隆：与主环境同一提交，6 个仓库的 push 都设为 DISABLED，
                              只在 SimAI/ 与 ns-3 工作区打补丁（deploy.sh），永不提交
```

- 启动：用户通过 Remote（claude.ai 远程会话）工作，新会话的工作目录是 `~/research/projects/network-sim`，**不会自动加载本仓库的 CLAUDE.md**。所以每个新会话第一步读 `SimAI-Pronoia/Pronoia/CLAUDE.md` 与本文件，之后一律用绝对路径操作 `~/research/projects/SimAI-Pronoia/`（Bash 的 cwd 每次会回到 network-sim）。在本机终端也可以 `cd ~/research/projects/SimAI-Pronoia && claude --add-dir ~/research/projects/network-sim`，效果相同。
- **换会话**：每完成 1–2 个阶段，更新本文件、提交推送后，Claude 给用户一段"新会话提示词"（第 8 节模板），用户在 Remote 新建会话时整段发送。
- Claude 的自动记忆：`~/.claude/projects/-home-zy-research-projects-SimAI-Pronoia/memory` 是指向主环境记忆目录的符号链接，两处启动共用同一份记忆。
- git：由 Claude 执行（用户 2026-12-17 授权），见 CLAUDE.md 规则 2。

## 3. 阶段计划（0–9）与检查点

每个阶段过了"通过标准"才进下一阶段；【停】= 必须等用户回复。问题在出现的阶段解决，不带到下一阶段。
**会话切换**（用户 2026-12-17 同意）：每完成 1–2 个阶段、更新本文件并提交后换新会话（在 `~/research/projects/SimAI-Pronoia` 启动），保持上下文干净。
**定位**（用户 2026-12-17）：SimAI-Pronoia 是试验场，可以放心把算法和各种候选方法融入 SimAI 反复验证；云端结果只作参考，不以复现它为目标。`check.sh` 的确定性与基线不变两项仍必须通过（保证对照有效）；Pronoia 自身的指纹（`expected.txt`）在有意改动后更新并写明原因。

| 阶段 | 内容 | 通过标准 / 产物 | 状态 |
|---|---|---|---|
| 0 | 建推敲环境、清点 | 第 4 节清点表 | **完成** 2026-12-17 |
| 1 | 独立审阅设计 | `reports/2026-12-17-onsite-review.md` | **完成** 2026-12-17 |
| 2 | 审阅补丁、修实现缺陷（不改控制律）、部署编译、`check.sh --infer` | `reports/2026-12-17-patch-review.md`；check 通过 | **完成** 2026-12-17 |
| 3 | **公平收敛**：候选 (b) 平滑 $r$、$\rho$（$g$=1/16）与 (c) OSCAR 式每次估计都加 $aC$，先微模型、再 SimAI 对比，取较好者（用户 2026-12-17 决定）；改动后四处同步（CLAUDE.md 规则 8） | 对比报告；选定版本的补丁与参考实现 | 待做 |
| 4 | SimAI 中量化：多跳压低（T-ToR 训练各流份额与落后者）、稳定性（`rate.csv`/`qlen` 振荡）；多跳是否需要对比方案由数据决定 | 量化报告 | 待做 |
| 5 | **【停】** 用户定 `docs/open-questions.md` Q1–Q4 | 决定写进 `open-questions.md` | 待做 |
| 6 | 消融（用户 2026-12-17 同意补）：noprior、$B\times0.5/\times2$、过期先验；按 Q3 决定打通 SimCCL → 先验通道（先写方案 **【停】**） | 配置键与实验规格 | 待做 |
| 7 | 正式实验：每组 ≥5 SEED，SEED 集合与 p0-s5 相同；先给运行计划（用例 × SEED × 时长 × `--jobs`） | `runs/` 批次 | 待做 |
| 8 | 分析与报告：均值、P50、P99、95% CI；好坏结果都写；CCF 风格图 | `reports/<日期>-formal-results.md`、图（PDF+PNG） | 待做 |
| 9 | 定型（用户明确说"定型"后）：并入主环境（FIX-032）、主环境复跑与 `determinism.py --compare`；删除推敲检出 | 主环境 HANDOFF 与 `simai-fixes.md` 更新 | 待做 |

## 4. 阶段 0 清点（2026-12-17）

| 项目 | 结果 |
|---|---|
| 主环境 | SimAI-E2E `42d3d81`（`p0-done` = `adeb7a2` 之后只改了 CLAUDE.md 的 git 规则；已推送、干净） |
| 推敲检出 | SimAI-E2E `42d3d81`（与主环境相同）；SimAI `d855c03`、ns-3 `2d84199`、SimCCL `c5a5538`、aicb `23eec3c`、SimAI-CLEM `4a91f8b`，与主环境逐个相同，全部干净；6 个仓库 push = DISABLED |
| 补丁验证时的提交 | SimAI `d855c03`、ns-3 `2d84199`（云端 SimAI-E2E `ce98963`；到 `adeb7a2` 只改了文档与 S5 数据） |
| S5 推理流 | 从主环境复制 33 个被忽略的文件（in-mb1*、in-mb2*、mxsep-*），`SHA256SUMS` 48/48 OK |
| p0-s5 基线（检出中的 summary） | train 120、incast 180、infer 150、mixed 165、inferkv 75 |
| 工具 | gcc/g++ 11.4.0，cmake 3.22.1，Python 3.10.12，PyYAML 5.4.1；`systemd-run --user` 可用；8 核 |
| 内存 / 磁盘 | 15 GiB（清点时可用约 6.8 GiB）；磁盘可用 263 GB |
| 模拟器 | 已部署并编译（阶段 2，补丁 + F1–F3） |
| 遗留进程 | 主环境旧会话（VS Code 中的 Claude，PID 17246）留下 4 个永不退出的等待循环（`until ! pgrep -f "build.sh -c ns3"` 匹配到自身）；只 sleep、不占资源，但会让 `pgrep -f build.sh` 一直为真。请用户关闭那个旧会话或 `kill 27937 28530 36976 822713` |

## 5. 已知问题（按阶段）

| 阶段 | 问题 | 状态 |
|---|---|---|
| 1 | 稳定性论证 | 成立（前提：速率按测量值直接设定；收敛速度随常驻队列变慢）。阶段 4 在 SimAI `rate.csv`/`qlen` 复核 |
| 1 | **公平收敛**：各流降速因子不同，同 RTT 两流份额冻结在 1.17–1.60:1（微模型） | 待用户决定（审阅报告第 9 节候选 b、c）；阶段 4 在 SimAI 复核 |
| 1 | 多跳：跨两瓶颈的流比 max-min 低 9%（HPCC ECN）/ 33%（0.5 BDP）（微模型） | 阶段 4 在 T-ToR 训练中量化，再定是否作为局限 |
| 1 | ECN 上界实际为证实门控（批内 3–4 个 ACK） | 已在文档如实描述，不改控制律 |
| 1 | 常数出处 | 成立；"DCQCN 同 g=1/16"有误（DCQCN 用 1/256），已改 |
| 1 | 先验在仿真中精确 | 补消融：noprior、$B\times0.5/\times2$、过期先验（阶段 5 定范围） |
| 2 | $R_0$ 未夹 `MIN_RATE`；`s_pnPrior` 的 MTP 安全与键冲突；NACK 路径；包头字节；`D` 用网卡速率的 ECN 映射 | **已处理**：F1–F3 已修；其余确认无问题（补丁审阅报告第 2 节）。已知限制：`FW_SCHED` 下注入流按块提交，先验会低估起步速率（RC1+RC3 联合时处理） |
| 5 | Q1 ECN 配置与规则 7 冲突 | 建议：主结果用 HPCC 论文配置，0.5 BDP 作为四种 CC 都跑的环境敏感性实验 |
| 5 | Q3 集合通信无先验；Q4 combine 落后 | 阶段 5 |
| 7 | 云端只有 1 个 SEED | 正式实验 ≥5 SEED |

## 6. 待用户决定

- `docs/open-questions.md` Q1–Q4（阶段 5）。
- 公平收敛的处理方式（审阅报告第 9 节第 1 条）；多跳是否只作局限（第 2 条）。
- 补充消融的范围（第 5 节第 4 行）。
- 定型后的并入方式（`docs/deploy.md` 第 7 节）。

## 7. 会话日志

| 日期 | 地点 | 内容 |
|---|---|---|
| 2026-12-16 | 云端 | v11 复核：v8 审计、稳定性/公平性推导、参数精简、微模型加 PFC |
| 2026-12-17 | 云端 | D1–D6 取舍；最终控制律；SimAI 初步验证；起步先验由 C/N 改为 C·S/B；整理为本仓库；部署流程测试 |
| 2026-12-17 | 本机 | 阶段 0：建 `~/research/projects/SimAI-Pronoia`（克隆、push 禁用、S5 推理流 48/48 校验）、清点；文档路径改为实际路径，推敲检出改用最新提交；git 改由 Claude 执行；加参考文献与绘图规则；写阶段 0–9 计划 |
| 2026-12-17 | 本机 | 阶段 1：独立审阅（`reports/2026-12-17-onsite-review.md`）；新增 `microsim/review_checks.py`（驱动参考实现，每流 RTT、多跳）；按原文核对 OSCAR/DCTCP/DCQCN/Varys；发现公平收敛问题与多跳压低；修正设计概述 3 处 |
| 2026-12-17 | 本机 | 阶段 2：补丁审阅；F1–F3；两次完整编译与 `check.sh --infer` 全部通过；阶段计划按用户决定调整 |

## 8. 新会话提示词（模板；换会话时 Claude 按当前进度填好发给用户）

```
这是 Pronoia（RC1 拥塞控制）推敲工作的接力会话。工作区在 ~/research/projects/SimAI-Pronoia（本会话 cwd 是 ~/research/projects/network-sim，课题主环境，推敲期只读）。
先按顺序读：
1. ~/research/projects/SimAI-Pronoia/Pronoia/CLAUDE.md（硬规则，本会话不会自动加载，必须遵守）
2. ~/research/projects/SimAI-Pronoia/Pronoia/HANDOFF.md（进度、阶段计划、已知问题）
3. <本阶段需要的报告/文件>
本次任务：阶段 <N>：<目标>。
具体要求：<要做的事、比较什么、通过标准>
约束：<不许做的事；何时【停】>
完成后：更新 HANDOFF.md、提交并推送 Pronoia 仓库（git 由你执行，保持干净），向我汇报，并给出下一个会话的提示词。
```
