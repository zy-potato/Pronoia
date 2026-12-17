# Pronoia 实验的场景依据（设计任何实验前必读）

> 拓扑、负载、指标都由课题主环境的文档规定，**以主环境文档为准**，本文件只是索引与 RC1 的对照。主环境路径：`~/research/projects/network-sim/`（下文简称 `E2E/`）。CLAUDE.md 规则 9。

## 1. 设计实验前要读的主环境文档

| 文档 | 读什么 |
|---|---|
| `E2E/docs/scenario-plan.md` | 第 2 节（真实集群调研、跨 rail 流量的现实条件：PXN、DeepEP 低时延模式）；第 3.1 节（每个拓扑的用途）；第 4 节（训练 TR-D/TR-M/TR-μ、推理 IN-128/IN-512、训推混合 MX-sep/MX-shared；**4.4 节研究内容 × 场景 × 拓扑 × 指标**） |
| `E2E/docs/s5-matrix.md` | 第 4 节（基线矩阵：每个问题的实验 id、拓扑、负载、case、SEED）；第 5 节（公共设置：`AS_SEND_LAT 3000`、各类负载的监控间隔）；第 6、9 节（原型发现与结果，例如推理 TTFT 由 Prefill 排队决定、双微批下 TPOT 对网络不敏感） |
| `E2E/docs/s3-workload.md` | 负载生成器与验收（`train_workload.py`、`infer_flows.py`、流级驱动） |
| `E2E/docs/s2-network.md` | 第 2 节（基线规则：HPCC 仿真器实现 + `run.py` 参数，不调参）；环境参数 |
| `E2E/docs/research-plan.md` | 第 0 节（研究内容与验证口径）、第 2.3 节（流属性先验通道） |
| `E2E/SimAI-exp/README.md`、`E2E/SimAI-runs/README.md` | 实验规格写法、监控文件格式与使用规则 |

## 2. RC1 的场景（`scenario-plan.md` 4.4 节）与 Pronoia 现有实验

RC1：场景 TR-M（Incast）、TR-μ（N 打 1）、IN（多个 Prefill 打一个 Decode）；拓扑 T-RO51、T-ToR；指标 CCT、队列峰值、PFC 暂停帧数、TTFT。T-HPN 用于验证"RC1 不依赖单 ToR"（3.1 节）。

| Pronoia 实验 | 对应主环境基线批次 | 拓扑 | 负载 | 状态 |
|---|---|---|---|---|
| `rc1-pronoia-incast` | `p0-s5-incast` | T-RO51_128g（同 rail，N=4/8/15）、T-ToR_128g（跨机架，N=16/32/64） | TR-μ，4 / 16 MiB | 云端 1 SEED |
| `rc1-pronoia-train` | `p0-s5-trm`、`p0-s5-ecmp` | T-RO51_128g、T-ToR_128g | TR-M（DeepEP）、TR-D | 云端 1 SEED；集合通信无先验（Q3） |
| `rc1-pronoia-infer` | `p0-s5-infer`（及 `p0-s5-inferkv`） | T-RO51_128g | IN-128：目前只有 `in-mb2` 网卡轮转 | 云端 1 SEED；缺 `in-mb1`、`in-mb1-ch`、TTFT、P90/P95 |
| （未建） | `p0-s5-mixed`、`p0-s5-mixed-tor` | T-RO51_128g、T-ToR_128g | MX-sep、MX-shared | 未做 |
| `rc1-pronoia-fair`（阶段 3） | S2 C2 式两流微基准 | T-RO51_128g | TR-μ 式两流（机制分析） | `rtt` 用例是跨 rail 流（只在 DeepEP 低时延模式出现）；RTT 公平的主验证应在 T-ToR（机架内 vs 跨机架） |
| （未建） | — | T-HPN | Incast / TR-M | 未做（"不依赖单 ToR"） |

## 3. 规则

1. 新实验先写明它对应 `scenario-plan.md` 4.4 节的哪一行、对应哪个 `p0-s5-*` 基线批次；输入（拓扑、负载、`AS_SEND_LAT`、监控间隔）与该批次相同，对照才有效。
2. 微基准（TR-μ、两流测试）只用于机制分析；它用到的流量若在真实栈中通常不出现（例如 T-RO51 跨 rail），在规格 README 与报告中写明条件，主结论放到符合现实的拓扑上。
3. 基线结果优先引用主环境 `p0-s5-*` 的 5-SEED 批次（只重跑少数 case 确认逐项相同），不重跑、不调参。
4. 指标按 4.4 节给全：RC1 要 CCT、队列峰值、PFC、TTFT；推理另报 TPOT、KV 传输时间、dispatch/combine 完成时间，分位数 P50/P90/P95/P99。
