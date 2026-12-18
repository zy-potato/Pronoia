# Pronoia 工作流程

> **注意（2026-12-18）**：本文的图与表画的是最初设计的控制律（`PRONOIA_FAIR 0`、RTT 测排队时延）。当前默认是 m29 + 前向单向时延（接收端把到达时刻写进 ACK），模块划分不变，控制律细节见 [design-overview.md](design-overview.md) 第 5 节。

本文有两张图：图 3 是算法本身每个 ACK 的处理流程；图 4 是在另一台机器上从审阅到正式实验的验证流程。

## 图 3　算法流程（每个 QP）

![算法流程](figures/workflow-algorithm.svg)

（源文件：[`figures/workflow-algorithm.mmd`](figures/workflow-algorithm.mmd)，图中 `d_ecn` 即正文的 $\bar d$。）

逐步说明，括号内为 [`src/reference/pronoia.py`](../src/reference/pronoia.py) 中的对应位置：

1. **流启动**（`start`）：$R\leftarrow C\cdot S/B$；参考点 $b_0$ 设在首包之前一个发送间隔，使第一批的 $r$ 不被高估；$\hat p\leftarrow0$。
2. **每个 ACK**（`on_ack`）：记下被确认包的发送时间 $x$、排队时延 $y=\max(0,\text{RTT}-\text{RTT}_0)$、ECN 回显、确认字节。批首包另记 ACK 到达时刻。
3. **批是否已满**：时长 ≥ $\text{RTT}_0/2$ 且 ≥ 3 个 ACK，并且批末包发于 $b_0$ 之后。否则继续等待。
4. **持久 QP 规则**（`_update` 开头）：若 QP 发空后来了新消息，且本批首包发于其后，参考点改为批首包之前一个平均发送间隔，避免把空闲时间算进 $r$ 的分母。
5. **① 测量**（`ecn_cap`、`_update` 第 1 段）：由本批 ECN 比例更新 $\hat p$ 并算出上界 $\bar d$；$d=\min(y_2,\bar d)$，$r$ = 本批字节/$(x_2-b_0)$，$\rho=\max(r/C,\ 1+(d-y_1)/(x_2-x_1))$（批首或批末超出 $\bar d$ 时斜率项取 1），$T=t_{now}-b_0$。
6. **② 目标负载**：一个包 $<d\le D$ 时 $u=1$（保持）；否则 $u=1-(d-D)/T$（$d>D$ 排空，$d\approx0$ 探测）。
7. **③ 速率**：$R_{new}=u\cdot r/\rho$；若 $u\ge\max(1,\rho)$，则 $R_{new}\leftarrow\max(R,R_{new})+aC\cdot\min(t_{now}-t_{upd},T)/(\text{RTT}_0+W)$。
8. **收尾**：$R\leftarrow\text{clip}(R_{new},R_{min},C)$，$t_{upd}\leftarrow t_{now}$，$b_0\leftarrow x_2$，清空本批，回到第 2 步。

## 图 4　验证与实验流程（在你的 Ubuntu 机器上，`~/research/projects/SimAI-Pronoia`）

![验证流程](figures/workflow-validation.svg)

（源文件：[`figures/workflow-validation.mmd`](figures/workflow-validation.mmd)；逐条命令见 [deploy.md](deploy.md)。）

| 步骤 | 做什么 | 通过标准 | 产物位置 |
|---|---|---|---|
| 1 审阅 | 读 design-overview → architecture → workflow；对照参考实现与 `pronoia_core.cc` | 能逐行对上 | — |
| 2 准备推敲环境 | `~/research/projects/SimAI-Pronoia/{Pronoia, network-sim}`：独立克隆、对齐提交、禁用 push、复制 S5 推理流（deploy.md 第 0 节） | 三个仓库都在已验证的提交上（或补丁能干净打上） | — |
| 3 部署 | `deploy/deploy.sh` | 切到 `pronoia` 分支、编译成功 | network-sim 的 SimAI 与 ns-3（`pronoia` 分支） |
| 4 检查 | `deploy/check.sh --infer` | 确定性测试 PASS；基线与 p0-s5 逐项相同；Pronoia 与已验证的运行逐流相同 | 本仓库 `runs/` |
| 5 复现初步验证 | `deploy/run.sh` 跑三个实验（每配置 1 个 SEED） | 与 [`results/simai/2026-12-17-simai.txt`](../results/simai/2026-12-17-simai.txt) 一致 | 本仓库 `runs/` |
| 6 定下待决问题 | [decisions.md](decisions.md) | 你的决定写入该文件 | 本仓库 `docs/` |
| 7 正式实验 | `deploy/run.sh … --repeats 5` | ≥5 个 SEED；基线同样 ≥5 个 | 本仓库 `runs/` |
| 8 分析与归档 | `simai/analysis/rc1_pronoia.py` | — | 本仓库 `results/`、`reports/` |
| 9 撤销 | `deploy/undeploy.sh --build` | SimAI 与 ns-3 的 `git status` 恢复原状 | — |
