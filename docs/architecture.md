# Pronoia 架构

> **注意（2026-12-18）**：本文的图与表画的是最初设计的控制律（`PRONOIA_FAIR 0`、RTT 测排队时延）。当前默认是 m29 + 前向单向时延（接收端把到达时刻写进 ACK），模块划分不变，控制律细节见 [design-overview.md](design-overview.md) 第 5 节。

## 图 1　算法架构

![Pronoia 算法架构](figures/architecture.svg)

| 组件 | 位置 | 输入 | 输出 | 何时运行 |
|---|---|---|---|---|
| 作业层通信计划 | 训练/推理框架（不属于 Pronoia） | 集合通信步、MoE 路由、KV 调度 | 每条流的 $(C,S,B)$ | 流启动前 |
| 模块一 · 先验起步 | 发送端网卡，每 QP | $(C,S,B)$ | $R_0=C\cdot S/B$ | 流启动时一次 |
| 模块二 · 闭环控制 | 发送端网卡，每 QP | ACK 中被确认包的发送时间、RTT、ECN、确认字节；拓扑与交换机配置 | 新速率 $R$ | 每批 ACK 一次（≥ RTT₀/2 且 ≥ 3 个 ACK） |
| 硬件限速器 | 发送端网卡 | $R$ | 按 $R$ 发包 | 持续 |
| 网络 | 交换机（不改动） | 数据包 | 出队时按 RED 打 ECN 标记；PFC；静态 ECMP | 持续 |
| 接收端网卡 | 不改动（与 TIMELY 相同的时间戳回显） | 数据包 | ACK：回显发送时间戳与 ECN | 每个数据包 |

**数据流向**：先验只从作业层到模块一走一次；之后只有"数据包 → 交换机 → 接收端 → ACK → 模块二 → 限速器"这一个闭环。

**模块二内部**（详细流程见 [workflow.md](workflow.md) 图 3）：

| 步骤 | 输入 | 输出 | 作用 |
|---|---|---|---|
| ① 测量 | 批首/批末两个包，本批 ECN 比例 | $d$、$\rho$、$r$、$T$ | 现在有多少排队（只认 ECN 能证实的部分）、总到达率是容量的几倍、自己发了多快、回路多长 |
| ② 目标负载 | $d$、$T$、$D=K_{min}/C$ | $u$ | 下一阶段总负载应为 $u\cdot C$，一个回路内把队列拉回 $D$ |
| ③ 速率 | $u$、$r$、$\rho$ | $R$ | 本流取 $u\cdot r/\rho$；增速步再加公共的 $a\cdot C$ |

**每 QP 状态**（13 个标量）：$b_0$、$t_{upd}$、una、$t_{post}$、$\hat p$、$n$、$n_{ecn}$、wire、$x_1$、$x_2$、$a_1$、$y_1$、$y_2$。

## 图 2　在 SimAI 中的落点与部署关系

![部署关系](figures/architecture-simai.svg)

| 代码位置（`pronoia` 分支） | 作用 | 对应设计 |
|---|---|---|
| ns-3 `rdma-queue-pair.h`：`struct pn` | 每 QP 13 个状态量 | 图 1 中的每 QP 状态 |
| ns-3 `rdma-hw.cc`：`AddQueuePair`（`cc_mode 12` 分支） | 查先验表 `s_pnPrior`，$R_0=C\cdot S/B$，初始化状态 | 模块一 |
| ns-3 `rdma-hw.cc`：`PostMessage` | QP 已发空后来了新消息，记下时刻 $t_{post}$ | 模块二的持久 QP 规则 |
| ns-3 `rdma-hw.cc`：`ReceiveAck` → `HandleAckPronoia` → `ChangeRate` | 批的累积与①②③ | 模块二 |
| ns-3 `rdma-hw.cc`：`PronoiaEcnCap` | ECN 上界 $\bar d$ | 模块二 ① |
| SimAI `common.h` | `CC_MODE 12`；ACK 回显发送时间戳（与 TIMELY 同一机制）；按网卡速率把 `KMIN_MAP/KMAX_MAP/PMAX_MAP` 交给 RdmaHw | 接收端回显；交换机配置输入 |
| SimAI `entry.h` | 每条注入流的先验 $B$：同一 coflow（有 `COFLOW_FILE` 时），否则同一起始时刻、流入同一接收端的字节和 | 作业层通信计划 → 先验 |
| 交换机、qbb 网卡队列 | **未改动** | 交换机零改造 |

全部算法相关代码汇总在 [`src/simai/pronoia_core.cc`](../src/simai/pronoia_core.cc)（只供阅读）。权威、可编译的形式是 fork SimAI-Sender 与 ns-3-alibabacloud-e2e 的 `pronoia` 分支（2026-12-17 起；之前为补丁）。

### 仓库边界

| 放在哪里 | 内容 |
|---|---|
| **Pronoia 仓库（本仓库）** | 设计文档、参考实现、Pronoia 配置、实验规格、部署脚本、分析脚本、微模型、全部结果与报告 |
| **推敲用的 `~/research/projects/SimAI-Pronoia/network-sim` 工作区** | `SimAI/` 与 `SimAI/ns-3-alibabacloud/` 在 `pronoia` 分支上，只提交、推送该分支；根仓库不提交；`deploy/undeploy.sh` 切回 SimAI-E2E 指向的提交 |
| 该检出中只读使用的部分 | 运行器 `SimAI-exp/tools/run_experiment.py`、拓扑、负载、基线配置；`SimAI-runs/analysis/s5.py` 的指标定义；p0-s5 基线结果（作对照） |

运行器支持 `--spec`（规格不必放在 `SimAI-exp/experiments/` 下）和 `--runs-root`（输出写到指定目录）。`deploy/run.sh` 用这两个参数把规格和输出都留在本仓库。Pronoia 的两个配置文件以绝对路径写入生成的规格。

### 已知的平台层限制

- **集合通信 QP 没有先验**：它们由 SimCCL 创建，前端拿不到"该接收端在这一步收多少字节"，所以以线速起步（与基线相同）。只有注入流（推理负载、Incast）有先验。
- **持久 QP 上的新消息不重新起步**：QP 还有未确认数据时，新消息直接追加，沿用当前的闭环速率。
