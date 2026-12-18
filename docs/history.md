# 历史记录（2026-12-16 至 2026-12-18 的 HANDOFF 全文，2026-12-18 起冻结；当前状态见 ../HANDOFF.md，计划见 plan.md）

> 新会话先读本文件，再读 [CLAUDE.md](CLAUDE.md)（硬规则）。在 `~/research/projects/SimAI-Pronoia` 启动 Claude Code 时，那里的 `CLAUDE.md` 会自动引入本仓库的规则。
> 维护：每个阶段结束更新"当前状态""阶段计划"的状态列与"会话日志"。

## 1. 当前状态（2026-12-18，本机）

- **第 ③ 步（会话 A，2026-12-18）停在决定点【停】**：`reports/2026-12-18-step3.md`，待决 `docs/open-questions.md` Q7。做了：(6) 0.5 BDP 下三种基线 435 次（`1218-rc1-pronoia-base05`），分析改为实际时间 + 含包头理想时间；(1) mb2-rr KV 变慢的原因——m22 把 All-to-All 短突发外推成深降、空队列时爬升慢（恢复 295 vs 23 µs），KV 的 ACK 反向排队约 0；(2) 尾部原因——大 N 下份额点均衡力低于测量分辨率；(3) 目标队列不超过半个 BDP（OSCAR）；(5) `PRONOIA_TRACE 2` + `simai/tests/ref_vs_trace.py`（小用例 54/54、mb2-rr 全量 570 万批全部一致）；(4) 反向时延：SimAI/HPCC 原版交换机里 ACK 与数据同队列，**前向空闲的流在 ACK 路径拥塞时被压到反向流的份额（所有 Pronoia 版本，FCT 2–4 倍；DCQCN/HPCC 不受影响）**——需用户定方向。候选 `PRONOIA_FAIR` 23–28 在分支上（ns-3 `c4429c1`、SimAI-Sender `5bb9568`，已推送），建议 m27；默认值、`expected.txt` 未改，`check.sh --infer` 全部通过。更正：数据包头 60 B（线上 4156 B），CLAUDE.md 已改。
- **补充（同日，用户回复 Q7 后）**：用户定——以 m27 继续，只要求比三种基线好，指标为训练 CCT/队列峰值/PFC/iteration time、推理 TTFT 与 TPOT 均值和 P99 + 1 张 CDF，论文不写局限。补充实验（报告第 11 节）：分支新增诊断键 `ACK_SWITCH_PRIO`、`PRONOIA_OWD`（SimAI-Sender `06cce99`、ns-3 `a6d535b`，默认 0，`check.sh --infer` 通过）；两者都完全消除反向时延影响（4 条反向流时 8→0 11.0 → 2.77 ms）；单向时延不改变 mb2-rr 与 Incast。TIMELY 的"理想"是 12.6–19.3 MB 队列加 PFC 换来的。负载核对：Incast/长流是 TR-μ 微基准，真实训练 Incast 是 T-ToR 上的 TR-M，尚未用 m27 跑。
- **下一步**：等用户选反向时延的解法（建议 PRONOIA_OWD）与顺序（建议 Q3 先于正式训练评估）。
- （原）下一步：等用户对 Q7 的决定（候选方向、评判口径、反向时延三选一）。同意后再同步（分支默认 + 参考实现默认 + docs + `expected.txt`）。之后是第 ④ 步（会话 B：多跳、稳定性、训练复核与 TTFT，含反向时延在 TR-D/TR-M 中的量化，方案在报告第 4.3 节）。

- **用户 2026-12-17 晚的决定**（全文在 `docs/open-questions.md` Q1–Q6 与"工作方式的决定"）：Q1 选 B（四种 CC 两种 ECN 都跑，主结果 HPCC 论文配置）；Q2 删除最小速率表述、先验推广为字节和 B；Q3 必须打通 SimCCL → 先验（先写方案【停】）；Q4 必须解决 combine 落后；Q6：WIRE 1 默认，沿 l 方向、当前版本 m22，继续解决尾部爬升与反向时延，定下后经同意再同步。**停用微模型**（`archive/`），结论一律来自 SimAI；**代码改用分支** `pronoia`。顺序：①mb2-rr 与报告 ✔ ②分支迁移 ✔ ③m22 遗留问题【停】 ④多跳、稳定性、训练复核与 TTFT ⑤Q4 ⑥Q3 方案【停】。
- **阶段 4 第二部分（2026-12-18 凌晨，第 ①② 步完成）**：`reports/2026-12-17-stage4b.md`。新实现缺陷 **F4**（流 0 时刻启动时 $b_0$ 被夹到 0，首批 $r$ 高估 $n/(n-1)$，tor-n64 FCT 离散的主因）已修；`PRONOIA_WIRE` 默认 1。候选 `PRONOIA_FAIR` 13–22，**m22**（目标/当前队列下的回路 + 看不见的滞后为时间尺度、预测队列 $\hat d$（斜率只计超出一个包）、份额点在 (一个包, D]，无新常数）：所有公平用例份额比 ≤ 1.052、四流振荡消失、T-ToR Incast 峰值下降；**但没通过不能变差**：mb2-rr 0.5 BDP 下 KV 减速比 1.23 → 1.81（比三种基线都差），0.5 BDP T-ToR Incast 完成时间 +0.8–1.4 个百分点（尾部低速流爬升慢）。**分支迁移**：ns-3-alibabacloud-e2e `pronoia` `8ec4683`、SimAI-Sender `pronoia` `6bb42f9`（历史 5 个补丁版本重放 + 本阶段），已推送；推敲检出只能推 `pronoia`（refspec + pre-push 钩子）；`check.sh --infer` 全部通过，m22 24 个用例迁移前后逐流相同；迁移中查出并修了 WIRE 默认值使基线运行被拒的缺陷。`expected.txt` 已更新为 F4 + WIRE 1 下原控制律的指纹。
- **用户 2026-12-18 的补充决定**：(1) 会话拆分：A = 第 ③ 步（m22 遗留问题）；B = 第 ④ 步（多跳、稳定性、训练复核、TTFT，批量 3–4 小时）；C = 第 ⑤ 步 Q4；D = 第 ⑥ 步 Q3 方案【停】；E = Q3 实现。(2) 指标用实际时间（理想时间按含包头的线速下界、只作括号参考），公平性同时报 Jain 与最大/最小比；基线数字注明 SimAI 批次（`1213-p0-s5-incast` 等是我们跑的，不是论文数）。(3) 评判口径：每项指标至少比三种基线都好，所以 HPCC ECN 下少流数 T-RO51 Incast 的峰值队列（m22 1.21 MB vs HPCC 1.11 MB，ro51-n4-4m）也必须在第 ③ 步解决；0.5 BDP 下的三种基线要先补跑（Q1 选 B，主环境只有 HPCC 论文 ECN 的基线）。(4) `pronoia` 分支用到算法定型，定型后经用户决定再并入主环境。
- **（2026-12-18 已做完，见上与 `reports/2026-12-18-step3.md`）原定第 ③ 步**：(a) 先写"SimAI 插桩与参考实现逐批对照"测试（同一小用例逐批比较 r、ρ、d、u）；(b) 查 mb2-rr 0.5 BDP 退化的原因（插桩，按与 KV 共享链路与否拆分；ACK 反向排队时延分布）；(c) 反向时延量化方案（报告第 5 节）与尾部爬升；方案定下后【停】汇报。训练复核（TR-D/TR-M，两种 ECN，原控制律 vs 候选）放在第 ④ 步，约 3–4 小时批量。
- **阶段 4 补充（用户 2026-12-17 的四点要求，已完成）**：`GLOBAL_T` 强制为 1 作为平台缺陷在**主环境**修复（SimAI `8d4d801` FIX-032，根仓库 `888f941`；`determinism.py --compare` 基线逐字节相同；`simai-fixes.md` 新增"待提交上游的修复"）。推敲检出已快进到 `888f941` 并重新部署（`PRONOIA_PAIR_RTT` 删除，`GLOBAL_T 0` 生效；`expected.txt` 更新，`GLOBAL_T 1` 时复现旧指纹）。重跑：rc1-pronoia-fair 600 次、Incast 240 次、mb2-rr 20 次（`reports/2026-12-17-stage4.md` 第 7 节）：原控制律 RTT 用例 86–154 → 1.27–1.93（仍不收敛），同 RTT 两流慢收敛（约 3 ms），多流不收敛；b、c 不解决；l 全部 ≤ 1.07；Incast、mb2-rr 不变差。旧报告文字已更正；Pronoia 并入草稿改名 `FIX-033-draft.md`。**仍待用户决定**：`PRONOIA_WIRE` 是否默认、是否沿候选 l 继续（Q6）。
- **阶段 4 第一部分停在决定点**（2026-12-17）：`reports/2026-12-17-stage4.md`。逐批插桩（`PRONOIA_TRACE`、`simai/analysis/trace.py`）查清机理：**RTT 不公平的根因是平台强制 `GLOBAL_T 1`**（`pronoia.conf` 的 `GLOBAL_T 0` 从未生效，所有 QP 的基线 RTT = 全网最大 8.32 µs，短路径流把队列少算 4.16 µs）；另有**补丁包头少算 12 B**（PPP 头实际 14 B），实测速率偏低 0.29%。两处修正为配置键 `PRONOIA_PAIR_RTT`、`PRONOIA_WIRE`（默认 0）：T-ToR 上 RTT 用例 0.5 BDP 从 86–154 : 1 降到 1.2–1.7 : 1，Incast 不变差。修后同 RTT/多流仍冻结（保持区份额中性，$aC$ 被滞后重置抹掉，ρ 量化与停时偏差，起步探测平局，$D$ 边界 ECN 随机）。试了 10 种候选（`PRONOIA_FAIR` 3–12）；**候选 l**（新鲜批 + 低于 $D$ 以份额点 $D(1-s)$ 为双向目标 + 去掉 $aC$）使所有用例份额比 ≤ 1.07，但 HPCC ECN 下起步过冲（Incast 峰值 5–8 MB）、三流以上振荡、tor-n64 FCT 离散 3.7、反向时延鲁棒性未量化。**等用户决定**：(1) 两处输入修正是否成为默认（建议是）；(2) 是否沿 l 的方向继续。默认值未改、参考实现未改、`expected.txt` 不变；`check.sh --infer` 在新补丁（默认值）下全部通过。推敲检出处于部署状态（含 `PRONOIA_FAIR` 0–12）。微模型解释：它一直按每流 RTT，改成最大 RTT 后复现 158 : 1。
- **阶段 3 停在决定点**（2026-12-17）：`reports/2026-12-17-fairness.md`。候选 (b)、(c) 在参考实现与 SimAI 中都实现了（开关 `fair` / 配置键 `PRONOIA_FAIR`，默认 0 = 原控制律），微模型与 SimAI（240 次运行，每用例 5 SEED）对比后**都没有解决公平收敛**：(c) 基本无效；(b) 改善同 RTT（0.5 BDP 下 1.10–1.23 → 1.00–1.03）与 RTT 不同（0.5 BDP 下 86 : 1 → 9.5 : 1），但峰值队列升高（最多 3.2 倍）。按任务约束停下，没有设计第三种方案、没有改默认值。**新发现**：SimAI 中 RTT 不同（4 / 8 µs）时长 RTT 流持续被压低（HPCC ECN 1.47 : 1，0.5 BDP 86 : 1），比同 RTT 的问题严重得多，微模型没有复现（1.15 : 1）。**用户已定 Q5（2026-12-17）**：收敛问题必须解决才往后走；与阶段 4 合并，在 SimAI-Pronoia 中诊断并试验修正候选（配置键形式，成为默认前先汇报）。推敲检出处于部署状态（新补丁已编译，`check.sh --infer` 通过，`expected.txt` 不变）。
- **阶段 2 完成**（2026-12-17）：`reports/2026-12-17-patch-review.md`。补丁审阅 9 项；修 3 处实现缺陷（F1 $R_0$ 夹到 `[MIN_RATE, C]`，F2 持久 QP 规则的无符号下溢，F3 ECN 映射缺项与 `L2_ACK_INTERVAL ≠ 1` 时拒绝运行）；编译警告无一来自补丁；修复前后 `check.sh --infer` 都全部通过（确定性、基线与 p0-s5 逐项相同、Pronoia 与云端逐流相同）。**推敲检出处于部署状态**（补丁 + F1–F3 已编译），可直接试验。
- **下一步**：按用户对 `reports/2026-12-17-stage4.md` 第 6 节的决定：采用输入修正则更新 `expected.txt` 与文档；沿 l 继续则依次解决起步过冲、三流以上振荡、tor-n64 FCT 离散、反向时延（微模型 D2）；收敛定下来后再做多跳与稳定性。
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
    └── network-sim/          SimAI-E2E 的独立递归克隆：根仓库与主环境同一提交、永不提交；SimAI/ 与 ns-3 在
                              pronoia 分支上（只能推送 pronoia），其余 4 个仓库 push = DISABLED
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
| 3 | **公平收敛**：候选 (b) 平滑 $r$、$\rho$（$g$=1/16）与 (c) OSCAR 式每次估计都加 $aC$，先微模型、再 SimAI 对比，取较好者（用户 2026-12-17 决定）；改动后四处同步（CLAUDE.md 规则 8） | 对比报告；选定版本的补丁与参考实现 | 两个候选都无效或伤害峰值队列，`reports/2026-12-17-fairness.md`；用户定 Q5：并入阶段 4 继续解决 |
| 4 | **先解决公平收敛**（阶段 3 遗留，用户 2026-12-17：不解决不往后走）：SimAI 插桩查机理、配置键试验修正候选、多 SEED 比较；再量化多跳压低（T-ToR 训练各流份额与落后者）、稳定性（`rate.csv`/`qlen` 振荡） | 机理与候选对比报告；选定候选汇报用户后同步（分支代码 + 参考实现 + docs + expected） | 第一部分 `reports/2026-12-17-stage4.md`；第二部分 `reports/2026-12-17-stage4b.md`（m22，未过不能变差）；分支迁移完成；第 ③ 步 `reports/2026-12-18-step3.md`（m27，停在 Q7） |
| 5 | **【停】** 用户定 `docs/open-questions.md` Q1–Q4 | 决定写进 `open-questions.md` | **完成** 2026-12-17（Q3、Q4 的执行排在第 ⑤⑥ 步） |
| 6 | 消融（用户 2026-12-17 同意补）：noprior、$B\times0.5/\times2$、过期先验；按 Q3 决定打通 SimCCL → 先验通道（先写方案 **【停】**） | 配置键与实验规格 | 待做 |
| 7 | 正式实验：每组 ≥5 SEED，SEED 集合与 p0-s5 相同；先给运行计划（用例 × SEED × 时长 × `--jobs`） | `runs/` 批次 | 待做 |
| 8 | 分析与报告：均值、P50、P99、95% CI；好坏结果都写；CCF 风格图 | `reports/<日期>-formal-results.md`、图（PDF+PNG） | 待做 |
| 9 | 定型（用户明确说"定型"后）：并入主环境（FIX-033；FIX-032 已被平台修复"GLOBAL_T 按配置使用"占用）、主环境复跑与 `determinism.py --compare`；删除推敲检出 | 主环境 HANDOFF 与 `simai-fixes.md` 更新 | 待做 |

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
| 1 | **公平收敛**：各流降速因子不同，同 RTT 两流份额冻结在 1.17–1.60:1（微模型） | 阶段 3：微模型值是精确发包的锁相值；SimAI 中同 RTT 在 HPCC ECN 下收敛、0.5 BDP 下 1.10–1.23。候选 (b)、(c) 都没解决（机理：保持区内控制律是 MIMD，只有 $aC$ 拉平）。阶段 4 必须解决 |
| 3 | **RTT 不公平**（SimAI，T-RO51 GPU 8 / 9 → 0，基线 RTT 4.2 / 8.3 µs）：长 RTT 流持续下滑，HPCC ECN 1.47 : 1，0.5 BDP 86 : 1（约 5 Gbps） | **阶段 4 查清**：平台强制 `GLOBAL_T 1`（所有 QP 用 maxRtt）；`PRONOIA_PAIR_RTT 1` 修正，T-ToR 上降到 1.2–1.7 : 1；剩余部分与同 RTT 冻结同一机理 |
| 4 | 补丁包头 44 B（实际 56 B，`PppHeader` 14 B），实测速率低 0.29%；阶段 2 审阅漏掉 | **已定**：`PRONOIA_WIRE 1` 为默认（2026-12-17） |
| 4 | F4：流 0 时刻启动时 $b_0$ 被夹到 0，首批 $r$ 高估 $n/(n-1)$ | **已修**（`pronoia` 分支 ns-3 `8ec4683`），`expected.txt` 已更新 |
| 4 | m22 未通过不能变差：mb2-rr 0.5 BDP KV 减速比 1.23 → 1.81；0.5 BDP T-ToR Incast 尾部 +0.8–1.4 pp；反向时延 > 一个包时降速 | 第 ③ 步：机理查清；m27 解决尾部与 HPCC ECN 峰值，KV 比基线好但比原控制律慢 22%；反向时延见下一行 |
| ③ | 反向时延：交换机里 ACK 与数据同队列（HPCC 原版同），前向空闲的流在 ACK 路径拥塞时被压到反向流的份额（`rc1-pronoia-rev`） | 待用户定（Q7-3） |
| ③ | 文档写的包头 56 B / 线上 4152 B 有误：实际 60 B / 4156 B（代码一直正确） | 已更正注释与 CLAUDE.md |
| 4 | 候选 l 的四个遗留问题：HPCC ECN 起步过冲、三流以上振荡、tor-n64 FCT 离散、反向时延鲁棒性 | 前三个由 m22 解决（`reports/2026-12-17-stage4b.md`）；反向时延待第 ③ 步 |
| 4 | "平台强制 GLOBAL_T 1" | **已修**：主环境 FIX-032（2026-12-17），列入待提交上游的修复 |
| 3 | 场景合规（对照 SimAI-E2E `docs/scenario-plan.md` 4.4 节 RC1：TR-M、TR-μ、IN；T-RO51、T-ToR；CCT、队列峰值、PFC、TTFT）：阶段 3 的 `rtt` 用例用了 T-RO51 跨 rail 流（真实栈因 PXN 通常避开，只在 DeepEP 低时延模式出现）；推理未报告 TTFT；T-HPN"不依赖单 ToR"未验证 | 阶段 4：RTT 公平改在 T-ToR（机架内 vs 跨机架）上验证；正式实验补 TTFT 与 T-HPN。设计实验前先对照 scenario-plan |
| 3 | MTP 偶发挂起：240 次中 1 次（2 线程）在最后一条流完成前挂起，重跑正常 | 平台问题（同 FIX-027 类），未改平台；再出现时在主环境登记 |
| 1 | 多跳：跨两瓶颈的流比 max-min 低 9%（HPCC ECN）/ 33%（0.5 BDP）（微模型） | 阶段 4 在 T-ToR 训练中量化，再定是否作为局限 |
| 1 | ECN 上界实际为证实门控（批内 3–4 个 ACK） | 已在文档如实描述，不改控制律 |
| 1 | 常数出处 | 成立；"DCQCN 同 g=1/16"有误（DCQCN 用 1/256），已改 |
| 1 | 先验在仿真中精确 | 补消融：noprior、$B\times0.5/\times2$、过期先验（阶段 5 定范围） |
| 2 | $R_0$ 未夹 `MIN_RATE`；`s_pnPrior` 的 MTP 安全与键冲突；NACK 路径；包头字节；`D` 用网卡速率的 ECN 映射 | **已处理**：F1–F3 已修；其余确认无问题（补丁审阅报告第 2 节）。已知限制：`FW_SCHED` 下注入流按块提交，先验会低估起步速率（RC1+RC3 联合时处理） |
| 5 | Q1 ECN 配置与规则 7 冲突 | **已定 B**（2026-12-17）：四种 CC 两种 ECN 都跑，主结果 HPCC 论文配置 |
| 5 | Q3 集合通信无先验；Q4 combine 落后 | **已定**：都必须解决（第 ⑤⑥ 步） |
| 7 | 云端只有 1 个 SEED | 正式实验 ≥5 SEED |

## 6. 待用户决定

- Q1–Q6 已定（2026-12-17，`docs/open-questions.md`）。
- **Q7（第 ③ 步，2026-12-18）**：候选方向（建议 m27）；评判口径（常驻队列、无先验加入流、TIMELY 恰好理想等与设计冲突的项）；反向时延三选一（OWD / 交换机 ACK 优先 / 局限）。决定后才同步默认与 `expected.txt`。
- 第 ⑥ 步：Q3 打通 SimCCL → 先验通道的方案与工作量。
- 补充消融的范围（第 5 节）；多跳是否作局限（第 ④ 步数据出来后）；定型后的并入方式（`docs/deploy.md` 第 7 节）。

## 7. 会话日志

| 日期 | 地点 | 内容 |
|---|---|---|
| 2026-12-16 | 云端 | v11 复核：v8 审计、稳定性/公平性推导、参数精简、微模型加 PFC |
| 2026-12-17 | 云端 | D1–D6 取舍；最终控制律；SimAI 初步验证；起步先验由 C/N 改为 C·S/B；整理为本仓库；部署流程测试 |
| 2026-12-17 | 本机 | 阶段 0：建 `~/research/projects/SimAI-Pronoia`（克隆、push 禁用、S5 推理流 48/48 校验）、清点；文档路径改为实际路径，推敲检出改用最新提交；git 改由 Claude 执行；加参考文献与绘图规则；写阶段 0–9 计划 |
| 2026-12-17 | 本机 | 阶段 1：独立审阅（`reports/2026-12-17-onsite-review.md`）；新增 `microsim/review_checks.py`（驱动参考实现，每流 RTT、多跳）；按原文核对 OSCAR/DCTCP/DCQCN/Varys；发现公平收敛问题与多跳压低；修正设计概述 3 处 |
| 2026-12-17 | 本机 | 阶段 2：补丁审阅；F1–F3；两次完整编译与 `check.sh --infer` 全部通过；阶段计划按用户决定调整 |
| 2026-12-17 | 本机 | 阶段 3：候选 (b)、(c) 进参考实现与补丁（`PRONOIA_FAIR`，默认不变，`check.sh --infer` 通过）；微模型 `review_checks.py fair/fair-diag`；SimAI `rc1-pronoia-fair` 240 次；两候选都不成立，按约束停下；发现 SimAI 中 RTT 不公平（0.5 BDP 86 : 1）；新增 `make_core.py`、`fairness.py`。用户定 Q5：收敛必须解决，并入阶段 4 在 SimAI 中做 |
| 2026-12-17 | 本机 | 阶段 4 补充：用户要求平台缺陷在主环境修复——FIX-032（SimAI `8d4d801`、根 `888f941`），检出快进与重新部署，`expected.txt` 更新；重跑 fair 600 + Incast 240 + mb2-rr 20 次；更正阶段 2/3 报告、FIX 草稿改 033、design-overview、Q5/Q6；CLAUDE.md 规则 1 加平台缺陷例外 |
| 2026-12-17 | 本机 | 阶段 4 第一部分：插桩键 `PRONOIA_TRACE` 与 `trace.py`；查出平台强制 `GLOBAL_T 1`（RTT 不公平根因）与补丁包头少 12 B，修正键 `PRONOIA_PAIR_RTT`、`PRONOIA_WIRE`；微模型 `base-rtt` 复现；候选 `PRONOIA_FAIR` 3–12（诊断约 150 次）；正式 `rc1-pronoia-fair4`（law/pw/k 330 次 + l 220 次，规则 9 场景对应）；候选 l 解决所有用例份额收敛但有四个遗留问题；`check.sh --infer` 通过、默认不变；停下等用户决定 |
| 2026-12-18 | 本机（会话 A） | 第 ③ 步：0.5 BDP 基线 435 次；mb2-rr 插桩（KV 机理）；`PRONOIA_TRACE 2` 与参考实现逐批对照测试；候选 23–28（约 2000 次运行）；反向时延机制实验 280 次；停在 Q7 |
| 2026-12-17/18 | 本机 | 阶段 4 第二部分：F4；WIRE 默认；候选 13–22（约 1500 次 SimAI 运行），m22；不能变差检查（Incast 480、mb2-rr 40）；用户决定 Q1–Q6 与工作方式；微模型归档；补丁迁移到 `pronoia` 分支并验证 |

## 8. 新会话提示词（模板；换会话时 Claude 按当前进度填好发给用户）

```
这是 Pronoia（RC1 拥塞控制）推敲工作的接力会话。工作区在 ~/research/projects/SimAI-Pronoia（本会话 cwd 是 ~/research/projects/network-sim，课题主环境，推敲期只读）。
先按顺序读：
1. ~/research/projects/SimAI-Pronoia/Pronoia/CLAUDE.md（硬规则，本会话不会自动加载，必须遵守）
2. ~/research/projects/SimAI-Pronoia/Pronoia/HANDOFF.md（进度、阶段计划、已知问题）
3. ~/research/projects/SimAI-Pronoia/Pronoia/docs/experiments.md 及其列出的主环境文档（至少 network-sim/docs/scenario-plan.md 第 2–4 节、s5-matrix.md 第 4–5 节；设计实验前必读，CLAUDE.md 规则 9）
4. <本阶段需要的报告/文件>
本次任务：阶段 <N>：<目标>。
具体要求：<要做的事、比较什么、通过标准>
约束：<不许做的事；何时【停】>
完成后：更新 HANDOFF.md、提交并推送 Pronoia 仓库（git 由你执行，保持干净），向我汇报，并给出下一个会话的提示词。
```
