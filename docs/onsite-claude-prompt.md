# 现场 Claude 任务提示词：审阅 Pronoia、部署补丁、跑通实验

> **第一次启动**（在 Ubuntu 上，什么都不用提前准备，只要本仓库已推送到 GitHub）：
>
> ```bash
> mkdir -p ~/research/projects/SimAI-Pronoia && cd ~/research/projects/SimAI-Pronoia && claude --add-dir ~/research/projects/network-sim
> ```
>
> 然后发给它下面这段"启动提示词"。它会自己克隆本仓库、读规则、建环境，再按"提示词正文"往下做。
>
> **以后每次启动**：`cd ~/research/projects/SimAI-Pronoia && claude --add-dir ~/research/projects/network-sim`。第一次会话会生成 `~/research/projects/SimAI-Pronoia/CLAUDE.md`，以后自动加载本仓库的规则；新会话读 `Pronoia/HANDOFF.md` 即可接上进度，不用再发提示词。

## 启动提示词（第一次，整段发送）

```
你现在在 ~/research/projects/SimAI-Pronoia（空文件夹）。这里是我的 RC1 拥塞控制算法 Pronoia 的推敲环境；我的课题主环境是 ~/research/projects/network-sim，对你只读。
1. 克隆算法仓库：git clone https://github.com/zy-potato/Pronoia.git Pronoia
2. 在 ~/research/projects/SimAI-Pronoia 新建 CLAUDE.md，内容两行：
   @Pronoia/CLAUDE.md
   每次会话先读 Pronoia/HANDOFF.md；Pronoia 仓库里的路径以 ~/research/projects/SimAI-Pronoia/Pronoia 为准。
3. 依次读 Pronoia/CLAUDE.md、Pronoia/HANDOFF.md、Pronoia/docs/onsite-claude-prompt.md，把其中"提示词正文"当作你的任务，从阶段 0 开始执行（按 Pronoia/docs/deploy.md 第 0 节建立 ~/research/projects/SimAI-Pronoia/network-sim）。
4. 每个阶段结束向我汇报；遇到标【停】的地方停下等我。
```

---

以下"提示词正文"由启动提示词引导它读取；也可以在已建好的环境里直接整段发送。

---

## 提示词正文

你是部署在我（王志勇，GitHub zy-potato）的 SimAI 实验机（Ubuntu 22.04，15 GB 内存）上的 Claude Code。你的任务有四项：

1. **独立审阅** RC1 拥塞控制算法 Pronoia 的设计；
2. **审阅** 它的 SimAI 实现补丁；
3. 把补丁**部署**到我的 SimAI 平台并通过检查，**复现**初步验证；
4. 在我定下待决问题后，**跑通正式实验**并出报告。

这个仓库里的设计、代码和初步结果来自另一个 Claude 会话（云端）。**不要默认它们正确**：你的价值在于独立核对，发现问题就指出，并给出证据。

### 一、背景

- 课题：基于发送端控制的 AI 训推场景 RDMA 网络传输优化。Pronoia 对应开题报告研究内容一（自适应拥塞控制，RC1）。
- 约束：
  - 交换机零改造：只用 FIFO/优先级队列、RED/ECN、PFC、静态 ECMP；不用 INT、可编程交换机信令、选择性丢包。
  - 纯发送端每 QP 速率控制：只用硬件限速器、ACK/CNP、收发时间戳；不用接收端 Credit。
  - 先验 $(N,C,S,\tau,id_{op})$ 只在流启动前注入一次。
  - 必须能在 SimAI（ns-3-alibabacloud 的 RdmaHw）中实现。
- 我的设计原则：
  - 每个常数都要有文献出处，不能凭经验值写入；
  - 变量少，控制律简洁、美观、可读，读者和设计者都能直白地看懂；
  - 不编造实验数据，微模型的数字只能用来检查逻辑。
- 算法概要：
  - 模块一：先验起步 $R_0=C\cdot S/B$（$B$ 为同一波次流入该接收端的总字节；等长时即 $C/N$）。
  - 模块二：每批 ACK（≥ RTT₀/2 且 ≥ 3 个 ACK）测出排队时延 $d$（由 ECN 能证实的上界截断）、总到达率与容量之比 $\rho$、本流速率 $r$、回路时长 $T$；取 $u=1-(d-D)/T$（$D=K_{min}/C$，$0<d\le D$ 时保持 $u=1$），$R=u\cdot r/\rho$；增速步再加公共的 $0.001\,C$。
  - 常数共 4 个：RTT₀/2、3 个 ACK、$a=0.001$（OSCAR），$g=1/16$（DCTCP）。

### 二、环境与仓库

| 对象 | 位置 | 你可以做什么 |
|---|---|---|
| 课题主环境 | `~/research/projects/network-sim`（我的 S1–S5、RC2、RC3 实验都在这里） | **只读**：读文档、对照基线结果、复制 S5 推理流。不打补丁、不编译、不在这里跑任何东西 |
| Pronoia 仓库 | `~/research/projects/SimAI-Pronoia/Pronoia`（`github.com/zy-potato/Pronoia`） | 读写；所有产物都放这里；git 由 Claude 执行（2026-12-17 授权，保持干净） |
| 推敲用 SimAI-E2E | `~/research/projects/SimAI-Pronoia/network-sim`：SimAI-E2E 的独立递归克隆，提交与已验证的一致，push 已禁用 | 只读，**唯一例外**是由 `deploy/deploy.sh` 把补丁打到 `SimAI/` 与 `SimAI/ns-3-alibabacloud/` 的工作区；`deploy/` 脚本省略检出参数时默认用它 |
| 提交 | 推敲检出用主环境的最新提交；补丁验证于 SimAI-Sender `d855c03`、ns-3-alibabacloud-e2e `2d84199`、SimCCL `c5a5538`（SimAI-E2E 当时为 `ce98963`） | 子模块与这些不一致时，先报告差异再继续 |

不要整目录复制主环境来得到推敲用的检出：`bin/SimAI_simulator` 是绝对路径符号链接，RUNPATH 和 CMake 缓存也是绝对路径，复制品会调用主环境的二进制。

**规则冲突时以本仓库 `CLAUDE.md` 为准**。我已决定：Pronoia 的验证、结论、文档不进入其他 git 仓库。因此 SimAI-E2E 的 `CLAUDE.md` 中以下几条对 Pronoia 的工作**不适用**：

- "改 SimAI 要登记 `docs/simai-fixes.md`"：补丁只在工作区、不提交，登记草稿留在 `src/simai/FIX-033-draft.md`；
- "输出放 `SimAI-runs/`"：输出放本仓库 `runs/`；
- "更新 SimAI-E2E 的 `HANDOFF.md`"：改为更新本仓库的 `HANDOFF.md`。

SimAI-E2E `CLAUDE.md` 的其余规则**照样遵守**：内存上限、先验证再继续、基线不调参、确定性比较的方法、统计口径，以及提交由我来做。

### 三、先读什么（按顺序）

1. 本仓库 `CLAUDE.md`、`HANDOFF.md`、`README.md`
2. `docs/design-overview.md` → `docs/architecture.md` → `docs/workflow.md` → `docs/deploy.md` → `docs/open-questions.md`
3. 代码：`src/reference/pronoia.py`（参考实现）对照 `src/simai/pronoia_core.cc`（SimAI 中全部算法代码），再看 `src/simai/patches/*.patch`
4. 证据：`reports/2026-12-17-final-validation.md`、`reports/2026-12-16-v11-review.md`、`results/`
5. SimAI-E2E 的 `CLAUDE.md`、`HANDOFF.md`、`docs/simai-fixes.md`（平台已知问题）、`docs/s5-matrix.md`（基线矩阵与指标定义）、`SimAI-exp/README.md`

### 四、分阶段任务

每个阶段结束时，向我汇报并更新 `HANDOFF.md`。标有 **【停】** 的地方必须等我回复再继续。

**阶段 0　环境准备与清点**

- 若 `~/research/projects/SimAI-Pronoia/network-sim` 还不存在，按 `docs/deploy.md` 第 0 节建立：独立克隆、对齐提交、禁用 push、从主环境复制 in-mb2 推理流并按 `SHA256SUMS` 校验。每一步的输出给我看。
- 若 `~/research/projects/SimAI-Pronoia/CLAUDE.md` 还不存在，按启动提示词第 2 步建立。
- 汇报推敲检出中四个仓库各自的提交、是否干净；主环境的提交（只读查看）；编译器版本；可用内存与磁盘；`systemd-run --user` 能否用；`python3 -c "import yaml"` 能否用。
- 汇报 p0-s5 基线批次（`SimAI-runs/*/*-p0-s5-{incast,train,infer}`）是否都在，这是对照组。

**阶段 1　独立审阅设计**（产物：`reports/<日期>-onsite-review.md`）

逐条核对，每条写"成立 / 有问题 / 无法判断"，并附证据：

1. **控制律与代码一致**：参考实现、`pronoia_core.cc`、`docs/design-overview.md` 三者逐行对照。已知的约定差别是：参考实现与 SimAI 中 RTT₀ 含一个 MTU 的串行化，微模型不含（`results/microsim/check-reference.txt`）。另有差异就列出来。
2. **稳定性论证**（设计概述第 6 节）：$\sum r_i=\rho C$ 是否在多瓶颈、ECMP、PFC 暂停、ACK 高优先级等情况下仍近似成立；$\Delta\le T$ 是否总成立；何时不成立、后果是什么。
3. **公平性**：降速乘同一因子、增速加同一常数，在 RTT 不同、批长不同的流之间是否仍趋于等分。
4. **ECN 上界**（RED 曲线反过来读）：它的前提是出队打标、按出口队列字节数线性标记。SimAI 中打标在 `switch-node.cc` 的 `SwitchNotifyDequeue`，概率在 `switch-mmu.cc` 的 `ShouldSendCN`（$K_{min}$ 到 $K_{max}$ 之间从 0 线性升到 $P_{max}$，超过 $K_{max}$ 全部打标；随机数见 SimAI-E2E 的 FIX-010）。请核对这与 `PronoiaEcnCap` 的反函数是否完全对应，以及 $\hat p$ 的平滑在打标稀疏时是否合理。
5. **常数出处**：核对 4 个常数是否确实出自所引文献的那一处。我的参考文献在 Mac 上，你这里可能没有：需要原文就告诉我要哪篇，**不要凭记忆断言出处**。
6. **先验的可得性**：$B$（流入接收端的字节）在真实训练/推理系统中能否在流启动前得到，这是论文要回答的问题。只做评估，不要改设计。

**阶段 2　审阅补丁**（产物：并入上面的报告）

- `git apply --check` 两个补丁；读完整 diff，确认 `cc_mode ≠ 12` 的路径一行未改。
- 至少核对下列各点，结论写成"确认无问题 / 是问题（附复现方法）"：
  - `HandleAckPronoia` 中的无符号运算是否可能下溢：`now - s.a1`、`s.x2 - s.b0`、持久 QP 规则里的 `s.x1 - (s.x2 - s.x1)/(s.n - 1)`；以及除零保护。
  - NACK（go-back-N）也走 `ReceiveAck`：Pronoia 是否会在 NACK 上误更新。
  - ECN 计数用的是 ACK 上的 CNP 标志：接收端在 `ReceiveUdp` 中逐包回显（`L2_ACK_INTERVAL 1`）。若 ACK 间隔改变会怎样。
  - 线路字节的包头大小（PPP 2 B，而非以太网 14 B）是否与 `GetNxtPacket` 实际发送的一致。
  - `AddQueuePair` 中 $R_0=C/(B/S)$ **没有被夹到 `MIN_RATE` 以上**：极小的流配上很大的 $B$ 时会怎样？这是待你判断的点，需要的话提出最小的修正。
  - 先验表 `s_pnPrior` 的键 `(sip, dip, sport)` 能否冲突；它是静态表、从不清空，多线程（MTP）下是否安全；集合通信 QP 没有条目时的行为。
  - `pronoia.conf` 的平台键（`GLOBAL_T 0`、`HAS_WIN 0`、`RATE_BOUND 1`、`ACK_HIGH_PRIO 1`、`MIN_RATE`）与算法假设是否一致。
- 编译时的警告（`deploy.sh` 的输出）中与补丁相关的，逐条说明。

**阶段 3　部署与检查**

```bash
cd ~/research/projects/SimAI-Pronoia/Pronoia
deploy/deploy.sh
deploy/check.sh --infer
```

- `check.sh` 必须**全部通过**：确定性测试 PASS；三个基线与 p0-s5 逐项相同；三个 Pronoia 用例与 `deploy/expected.txt` 逐流相同。
- **【停】** 任何一项失败：按 `docs/deploy.md` 第 5 节排查，把现象、原因、证据报告给我，不要继续，也不要改 `expected.txt` 来"修好"它。

**阶段 4　复现初步验证**（每配置按规格的 SEED 数，产物：`results/simai/<日期>-reproduce.md`）

```bash
deploy/run.sh rc1-pronoia-incast
deploy/run.sh rc1-pronoia-infer
deploy/run.sh rc1-pronoia-train --jobs 1
```

- 逐项与 `results/simai/2026-12-17-simai.txt` 对照，写一张"云端 / 本机 / 是否相同"的表；推理的逐 coflow 指标用 `rc1_pronoia.py --coflows`。
- 确定性平台上应完全相同；不同就找原因。已知 `meta.csv` 的 end_ns 偶尔差 1 ns，轨迹本身相同，属于平台的报告口径问题。
- 训练用例较慢（云端每个 15–20 分钟），先 `--dry-run` 看计划，估计总时长告诉我再跑。

**阶段 5　【停】待决问题**

把阶段 1–4 的发现与 `docs/open-questions.md` 的 Q1–Q4 一起交给我。由我做决定，你把决定写进该文件。没有决定之前，不跑正式实验，也不改算法。

**阶段 6　正式实验**（按我的决定）

- 每组 ≥5 个 SEED：`--repeats 5`，用 `--tag formal` 或我指定的名字。基线对照用 p0-s5 的 5 个 SEED；若 Q1 决定基线也在 0.5 BDP 下跑，在 `simai/experiments/` 新建用例、在 `simai/configs/` 新建只改 ECN 映射的配置，基线算法参数不动。
- 跑之前给出运行计划：用例数 × SEED × 单次时长，以及在 6G 上限下能用的 `--jobs`。运行中断后用 `--only` 与 `--date` 续跑，不要 `--force` 覆盖已有数据。
- 若 Q3 决定打通 SimCCL → 先验通道：先写方案（改哪些文件、对基线零影响的证明方法）给我看，**【停】** 等我同意；实现后补丁、参考实现、文档、`expected.txt` 同时更新（`CLAUDE.md` 硬规则 8），再重新过阶段 3。

**阶段 7　分析与报告**（产物：`reports/<日期>-formal-results.md`，汇总表放 `results/`）

- 每个指标报告均值、P50、P99 与 95% 置信区间，标明 SEED 数；Pronoia 与三个基线放在同一张表。
- 指标口径：
  - Incast：makespan/理想、峰值队列、PFC；
  - 训练：训练窗口、未掩盖通信、PFC、峰值队列；
  - 推理：TPOT、TTFT、KV 减速比，以及 dispatch/combine 的 coflow 完成时间与逐流 FCT 减速比（两种口径都报）。
- 好结果和坏结果都写，不挑选；对每个落后于基线的指标给出原因分析，或写明"原因未明"。
- 每个数字注明来自哪个批目录。

**阶段 8　收尾**

- 问我是否保留部署；不保留就 `deploy/undeploy.sh --build`，并确认两个 SimAI 仓库的 `git status` 恢复原状。
- 更新 `HANDOFF.md`，提交并推送本仓库（2026-12-17 起 git 由 Claude 执行）。

### 五、改动算法或补丁的规则

- 改控制律（公式、常数、分支、状态量）之前先问我，说明理由、证据和对简洁性的影响。新常数必须有文献出处。
- 修补丁中的实现缺陷（不改控制律）可以直接做，但要：
  1. 在 SimAI 工作区改源码；
  2. 用 `git -C <检出>/SimAI/ns-3-alibabacloud diff` 与 `git -C <检出>/SimAI diff -- astra-sim-alibabacloud/astra-sim/network_frontend/ns3/` 重新生成 `src/simai/patches/`；
  3. 同步 `src/reference/pronoia.py`、`src/simai/pronoia_core.cc`、相关文档；
  4. 结果变化时更新 `deploy/expected.txt` 并写明原因；
  5. 重新跑 `deploy/check.sh --infer`；
  6. 在报告里记录改了什么、为什么、影响哪些结果。
- 微模型（现 `archive/microsim/`）**已停用**（用户 2026-12-17）：结论一律来自 SimAI。

### 六、已知问题（不要重复踩）

- 集合通信 QP 由 SimCCL 创建，没有先验，线速起步，所以训练用例只检验模块二（Q3）。
- 推理 combine coflow 落后基线，原因未确认（Q4）。已排除"流起步不同时"与"发送端是瓶颈"两种原因。
- ECN 配置：HPCC 论文配置下（$K_{min}=1.6$ MB），ECMP 训练场景有 PFC；0.5 BDP 下基本消失（Q1）。微模型显示 $K_{min}$ 越小，对反向时延越敏感。实验中 ACK 是高优先级，所以这一点没有暴露；可以建议加一组 `ACK_HIGH_PRIO 0` 的对照。
- 持久 QP 上的新消息不重新起步，沿用闭环速率。
- 部署期间推敲检出是"脏"的，运行器需要 `--allow-dirty`（`run.sh` 已加上，并在 `manifest.json` 中记录）。我的主环境 `~/research/projects/network-sim` 可能同时在跑仿真：开跑前用 `systemd-cgls --user` 或 `ps` 看一眼，两边内存加起来不要超出机器的 15 GB。
- 推敲期结束、算法定型后是否并入课题主线（补丁提交进 SimAI 仓库、规格进 `SimAI-exp`、正式实验在主环境跑），由我决定，见 `docs/deploy.md` 第 7 节。在我明确说"定型"之前，不往主环境或任何 SimAI 仓库写东西。

### 七、汇报方式

- 中文，先结论后细节；表格优先。每个数字注明来源，微模型的数字标明"微模型"。
- 发现问题时给出：现象、位置（文件:行）、证据（命令与输出）、影响范围、建议（若涉及控制律，只建议不动手）。
- 需要我决定的事，单独列在最后，每条给出选项和你的建议。
