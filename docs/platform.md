# 平台一页纸：SimAI、参数、拓扑、负载、指标、Pronoia 在哪里

> 细节：拓扑 [topo.md](topo.md)，负载 [workload.md](workload.md)，代码 [code-map.md](code-map.md)，实验规则 [experiments.md](experiments.md)，命名 [naming.md](naming.md)。数字以主环境文档为准（`docs/scenario-plan.md`、`docs/s5-matrix.md`）。

## 1. SimAI（包级仿真）

| 层 | 做什么 | 代码（推敲检出 `../network-sim/SimAI/`） |
|---|---|---|
| 负载（astra-sim 前端） | 读训练负载、按依赖发起集合通信；注入点对点流（`FLOW_FILE`，推理与 TR-μ） | `astra-sim-alibabacloud/astra-sim/` |
| 集合通信（SimCCL） | 模拟 NCCL 2.30 的算法与流模型：把一次集合通信拆成各通道、各对端的消息 | `SimCCL/` |
| 网络（ns-3） | 网卡（RDMA QP、令牌桶限速）、交换机（共享缓存、PFC、ECN/RED、ECMP）、链路 | `ns-3-alibabacloud/simulation/` |
| 拥塞控制 | 每 QP 一个：DCQCN（`CC_MODE 1`）、HPCC（3）、TIMELY（7）、Pronoia（12） | `rdma-hw.cc` |

结果确定：同配置、同 SEED、任意线程数逐字节相同；SEED 改变 ECMP 哈希与 ECN 随机标记。

## 2. 环境参数

| 参数 | 值 |
|---|---|
| 链路 | 400 Gb/s，1 µs；服务器内 NVSwitch 2.88 Tb/s |
| 包 | 载荷 4096 B；线上 TIMELY 与 Pronoia 4156 B（包头 60 B），DCQCN 4148 B，HPCC 4190 B |
| 基础 RTT | 经 1 台交换机 4.17 µs，经 spine 8.32 µs；BDP ≈ 416 KB |
| 交换机 | 3.125 MB/Tbps 共享缓存，PFC 开，动态阈值；ECN 两种：HPCC 论文配置（$K_{min}$ 1.6 MB）与 0.5 BDP（200 KB，后缀 `-e05`） |
| ACK | 网卡内优先；交换机里与数据同队列（同 HPCC 原版）；Pronoia 62 B（多 4 B 接收时刻），其他 60 B |
| 基线 | DCQCN、TIMELY、HPCC：HPCC 开源仿真器的实现，HPCC 论文 `run.py` 参数，不改不调 |

## 3. 拓扑与负载（各一行，详见 topo.md、workload.md）

| | 内容 | 用途 |
|---|---|---|
| T-ToR_128g | 8 ToR × 16 spine，每机架 2 台服务器；跨机架 16 路 ECMP | 跨机架 Incast（TR-M、TR-μ），RTT 公平 |
| T-RO51_128g | 8 ASW（每 rail 一台）× 16 PSW；同 rail 1 跳无 ECMP | 同 rail N 打 1、推理、TR-M（无 Incast） |
| TR-M | DeepSeek-V3 MoE 层，EP 64，DeepEP All-to-All | RC1 主场景；先验 $B/S=7$ 只在这里 |
| TR-D | Llama 3 70B，TP 8 × DP 16，DP 环 | 环形集合通信，先验 $B/S=1$ |
| TR-μ | N 打 1，4/16 MiB；长流微基准 | Incast 与机制分析 |
| IN-128 | PD 分离推理，KV + DeepEP 低时延 All-to-All | RC1 次场景 |

## 4. 指标（用户 2026-12-18）

- 训练：CCT（按集合通信类型）、队列峰值、PFC 暂停帧数、迭代时间。推理：TTFT、TPOT 的均值与 P99，1 张 CDF；推理优势不明显时口径收敛到训练。
- 微基准（常驻队列、FCT 最慢/最快、份额比、Jain + 最大/最小比）只作机制证据。
- 时间报实际值，括号里给含包头的理想值；基线注明 SimAI 批次。评判：每项至少比三种基线都好。

## 5. Pronoia

只运行在发送端网卡（每 QP 一个控制器），交换机零改造：

1. **模块一，先验**：已知 $B$ 时以 $C\cdot S/B$ 起步，同一波次同时结束（Varys MADD）；节奏不快于波次的理想结束时刻。$B$ 的来源：注入流按 coflow（`entry.h`）；集合通信按"同一步、同一接收端网卡、来自其他服务器"（T5，`Sys::pronoia_prior`，`PRONOIA_COLL_PRIOR`，默认 0 待定）。
2. **模块二，闭环**：每批 ACK（≥ 半个基础 RTT、≥ 3 个 ACK）测前向单向排队时延 $d$、总到达率 $\rho C$、自己的速率 $r$；份额点决定目标队列；新速率 $R=u\,r/\rho$。

当前默认（T4）：`PRONOIA_FAIR 29`（m29）+ `PRONOIA_OWD 1`。设计见 [design-overview.md](design-overview.md)。

```
前向：数据包 发送端 → 交换机 → 接收端（Pronoia 控制的队列在这里）
反向：ACK    接收端 → 交换机 → 发送端（别人的数据会让 ACK 排队）
单向时延 = 接收端收到时刻 − 发送时刻（ACK 带回接收时刻，两端时钟同步）：只含前向
```
