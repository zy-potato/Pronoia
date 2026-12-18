# 实验平台、拓扑、负载、指标与 Pronoia 的位置（一页纸）

> 依据：主环境 `docs/scenario-plan.md` 第 3–4 节、`docs/s5-matrix.md`、`SimAI-exp/topo/s1/`、`SimAI-exp/experiments/p0-s5-*`。数字都来自这些文件或本仓库的 SimAI 运行；变化时以主环境文档为准。

## 1. 仿真平台：SimAI（包级）

| 层 | 做什么 | 代码（推敲检出 `~/research/projects/SimAI-Pronoia/network-sim`） |
|---|---|---|
| 负载层（astra-sim 前端） | 读训练负载（每层的计算时间与集合通信），按依赖发起；也可注入点对点流（`FLOW_FILE`，推理流量用它） | `SimAI/astra-sim-alibabacloud/.../network_frontend/ns3/`（`entry.h`、`common.h`） |
| 集合通信层（SimCCL） | 模拟 NCCL：把一次 AllReduce / All-to-All 拆成各通道、各对端的点对点消息（ring、tree、DeepEP 式 All-to-All）。不是 NCCL 本身，而是 NCCL 算法与流模型的仿真实现（`SimCCL/src/mock/v2.30` 对应 NCCL 2.30） | `SimAI/SimCCL/` |
| 网络层（ns-3） | 逐包仿真：网卡（RDMA QP、令牌桶限速）、交换机（共享缓存、PFC、ECN/RED、ECMP 哈希）、链路 | `SimAI/ns-3-alibabacloud/simulation/src/point-to-point/model/` |
| 拥塞控制 | 网卡上每个 QP 一个控制器：DCQCN（CC_MODE 1）、HPCC（3）、TIMELY（7）、Pronoia（12） | `rdma-hw.cc`（Pronoia 在 `HandleAckPronoia`） |

结果确定：同配置、同 SEED、任意线程数逐字节相同；不同 SEED 改变 ECMP 哈希与 ECN 随机标记。

## 2. 环境参数

| 参数 | 值 | 来源 |
|---|---|---|
| 网卡 / 链路 | 400 Gb/s，链路传播时延 1 µs | `topo/s1/gen.sh` |
| 包 | 载荷 4096 B；线上每包 = 载荷 + 包头：TIMELY 与 Pronoia 60 B（4156 B），DCQCN 52 B，HPCC 94 B（INT 占位） | `base.conf`，`CustomHeader` |
| 交换机缓存 | 3.125 MB/Tbps，PFC 开启（无损），动态阈值 | `base.conf` |
| ECN（两种，Q1 决定都跑） | HPCC 论文配置：$K_{min}$ 1.6 MB、$K_{max}$ 6.4 MB（400G）；0.5 BDP：$K_{min}$ 200 KB、$K_{max}$ 800 KB | `configs/cc/*.conf`，`simai/configs/` |
| 基础 RTT | 同交换机（同 rail / 同机架）4.17 µs；经 spine 8.32 µs | 拓扑计算 |
| ACK | 网卡内优先发送（`ACK_HIGH_PRIO 1`）；**交换机里与数据同队列**（HPCC 原版即如此）。线上 60 B；Pronoia（单向时延，T4 起默认）62 B：多 4 B 接收时刻 | `common.h`、`switch-node.cc`、`custom-header` |
| 基线 | DCQCN、TIMELY、HPCC：HPCC 开源仿真器的实现，参数取 HPCC 论文 `run.py`，不改不调 | 主环境 CLAUDE.md 规则 7 |

## 3. 拓扑（128 GPU 版本：16 台服务器 × 8 GPU，每台服务器一个 NVSwitch）

| 拓扑 | 对应真实集群 | 结构 | 路径 |
|---|---|---|---|
| **T-RO51_128g** | NVIDIA Spectrum-X / 阿里 HPN 式 rail-optimized | 8 台 ASW（每个 rail 一台，接 16 台服务器的该 rail 网卡），16 台 PSW（spine） | 同 rail：GPU → ASW → GPU，1 台交换机；跨 rail：经 PSW，多路 ECMP（真实栈因 PXN 通常避开，DeepEP 低时延模式会出现） |
| **T-ToR_128g** | Meta AI Zone 式，每机架一台 ToR | 8 台 ToR（每台接 2 台服务器的 16 张网卡），16 台 spine，1:1 | 机架内 1 跳；跨机架 16 路 ECMP |

服务器内 GPU 之间走 NVLink（2.88 Tb/s），不经网卡。

## 4. 负载（都在主环境 `SimAI-exp/workloads/generated/` 里生成并校验）

| 负载 | 内容 | 生成器 / 目录 | 用途 |
|---|---|---|---|
| **TR-D** | Llama 3 70B，TP 8（机内）× DP 16；DP 的 ReduceScatter/AllGather 是跨机 MB 级大流 | `train_workload.py`，`s3-train/tr-d_128g` | 训练主负载之一（RC2 主场景） |
| **TR-M** | DeepSeek-V3 的 MoE 层（EP 跨机），DeepEP 式 All-to-All | `train_workload.py`，`s3-train/tr-m_128g` | **训练中的 Incast**：T-ToR 上 DCQCN 平均 24 万个 PFC 暂停帧（`1212-p0-s5-train`）；T-RO51 上 DeepEP 同 rail 发送与去重，没有 Incast |
| TR-μ | 微基准：N 打 1（T-RO51 同 rail N = 4/8/15，T-ToR 跨机架 N = 16/32/64，每流 4/16 MiB，同时开始）；两流/多流长流（份额与收敛） | `incast_flows.py`，`s5/incast-*`；本仓库 `rc1-pronoia-fair/flows` | 机制分析（`scenario-plan.md` 4.4 节允许 RC1 用），不是训练负载 |
| **IN-128** | PD 分离推理：2 个 Prefill 实例 × 32 GPU + 1 个 Decode 实例 × 64 GPU；请求按 Azure LLM 轨迹到达；KV Cache（每请求约 14–290 MB）从 Prefill 发往 Decode；Decode 每层每步一次 DeepEP 低时延 All-to-All（dispatch/combine，KB 级小流） | `infer_flows.py`，`s5/in-mb2`（双微批）、`in-mb1`（不重叠）、`in-mb1-ch`（KV 加重，缓存命中 0.563） | 推理主负载 |
| MX | 训推混合（分用 / 共用网卡） | `s5/mxsep-*` 等 | 联合评估 |

先验（Pronoia 模块一）：注入流（推理、TR-μ）由前端按 coflow 文件给出 $B$（同一接收端、同一批的字节和）；**训练的集合通信还没有先验**（SimCCL 创建 QP，拿不到 $B$；打通是待办 Q3），所以目前训练结果只检验闭环。

## 5. 指标（用户 2026-12-18 初定）

- 训练：CCT（集合通信完成时间，按类型拆分）、队列峰值、PFC 暂停帧数、SimAI 原生迭代时间。
- 推理：TTFT、TPOT 的均值与 P99，加 1 张 CDF。负载 0.8 时 TTFT 主要由 Prefill 排队决定、双微批下 TPOT 与 CC 无关（`s5-matrix.md` 9.3 节），所以推理优势要在 mb1、KV 加重（inferkv）上看；若推理优势不明显，算法口径收敛到 AI 训练场景（用户 2026-12-18）。
- 微基准的指标（常驻队列、FCT 最慢/最快、两流份额比、Jain）只作机制证据。
- 时间一律报实际值，括号里给含包头的理想值；基线注明 SimAI 批次。

## 6. Pronoia 在哪里、测什么

Pronoia 只运行在**发送端网卡**上（每个 QP 一个控制器），交换机不需要改动：

1. 起步（模块一）：先验 $B$ 已知时以 $C\cdot S/B$ 起步，同一批流同时结束（Varys MADD）。
2. 闭环（模块二）：每批 ACK（≥ 半个基础 RTT、≥ 3 个 ACK）测三样东西——排队时延 $d$、总到达率 $\rho C$（由 $d$ 的斜率）、自己的速率 $r$；份额 $s=r/(\rho C)$ 决定自己的目标队列 $D_i$；新速率 $R=u\,r/\rho$。

**时延的三个概念**（与反向时延的解法有关）：

```
发送端 ──数据包──▶ 交换机 ──▶ 接收端          前向：数据包从发送端到接收端（Pronoia 要控制的队列在这里）
发送端 ◀──ACK──── 交换机 ◀── 接收端          反向：ACK 从接收端回到发送端（别人的数据会让 ACK 在这里排队）
RTT = 前向 + 反向                              最初的 Pronoia 用 RTT − 基础 RTT 作排队时延，反向排队也被算进去
单向时延（OWD）= 接收端收到时刻 − 发送时刻     只含前向；ACK 带回接收端时间戳、两端时钟同步（T4 起默认）
```

当前默认（T4 定型，2026-12-18）：控制律 m29（`PRONOIA_FAIR 29`：份额点、新鲜批、空队列探测 E、目标不超过半个 BDP K、每次更新加 aC A、按先验的节奏上限 M）+ 前向单向排队时延（`PRONOIA_OWD 1`：接收端把到达时刻写进 ACK，4 B）。旧值（`PRONOIA_FAIR 0–28`、`PRONOIA_OWD 0`）保留为配置键，只用于复现。诊断键：`ACK_SWITCH_PRIO`（交换机侧 ACK 优先）、`PRONOIA_TRACE 1/2`。见 `docs/design-overview.md`、`reports/2026-12-18-t4.md`。
