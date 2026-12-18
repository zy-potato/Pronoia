# 负载：TR-M、TR-D、TR-μ、IN-128、长流微基准

> 依据：主环境 `docs/scenario-plan.md` 4.1、4.2、4.4 节，`docs/s3-workload.md`，`docs/s5-matrix.md` 第 4、5 节，`SimAI-exp/workloads/generated/{s3-train,s5}/`（`README.md`、`manifest.json`、`make.sh`）。负载都在主环境生成并校验，本仓库只引用；变化时以主环境为准。
> 图：`simai/analysis/workload_figs.py` 从 `1218-rc1-pronoia-t5-screen` 的 `trm-tor-c1`、`trd-tor-c1` 两个运行的 SimCCL 流导出（`raw/ncclFlowModel_detailed_flows.csv`）画出。流导出只取决于负载与 rank 放置，与 CC、拓扑无关。

## 1. 总表

| 负载 | 生成方式（主环境 `SimAI-exp/workloads/`） | 通信结构 | 4.4 节 | 基线批次（主环境 `SimAI-runs/202612/`） | Pronoia 用例名 |
|---|---|---|---|---|---|
| **TR-M** | `generators/train_workload.py tr-m --gpus 128`（2 层，DeepEP 式 All-to-All）→ `generated/s3-train/tr-m_128g` | EP All-to-All（跨服务器、同 rail）+ DP / DP_EP 的 ReduceScatter、AllGather 环 | RC1 主场景（训练中的同步 Incast） | `1212-p0-s5-train`（`trm-ro51-*`、`trm-tor-ecmp-*`，5 SEED） | `trm-tor`、`trm-ro51` |
| **TR-D** | `train_workload.py tr-d --gpus 128`（4 层）→ `s3-train/tr-d_128g` | TP ReduceScatter/AllGather（NVLink，不上网）+ DP ReduceScatter/AllGather 环（跨服务器） | RC2 主场景；RC1 的环形集合通信对照 | `1212-p0-s5-train`（`trd-tor-ecmp-*`、`trd-ro51-*`） | `trd-tor` |
| TR-μ（Incast） | `generators/incast_flows.py`（`generated/s5/make.sh`）→ `s5/incast-{ro51,tor}-n<N>-<S>m` | N 打 1，同时开始；T-RO51 同 rail N = 4/8/15，T-ToR 跨机架 N = 16/32/64；每流 4 或 16 MiB | RC1 主场景（N 打 1） | `1213-p0-s5-incast`；0.5 BDP 基线 `runs/202612/1218-rc1-pronoia-base05`（本仓库） | `inc<N>x<S>m-{ro51,tor}` |
| **IN-128** | `generators/infer_flows.py --load 0.8 --steps 2`（`make.sh`）→ `s5/in-mb2`、`in-mb1`、`in-mb1-ch` | PD 分离：KV Cache 从 Prefill 到 Decode（每请求一次，14–290 MB）；Decode 每层每步一次 DeepEP 低时延 All-to-All（dispatch/combine，KB 级） | RC1 次场景（多个 Prefill 打一个 Decode） | `1213-p0-s5-infer`（mb2、mb1）、`1214-p0-s5-inferkv`（KV 加重） | `mb2rr-ro51`、`mb1rr-ro51`、`mb1ch-ro51` |
| 长流微基准 | 本仓库 `simai/experiments/rc1-pronoia-fair*/flows/`、`rc1-pronoia-rev/flows/` | 2–4 条 128 MiB 长流打 1 个接收端（同 RTT、不同 RTT、先后加入、反向流量） | 只作机制分析（份额、收敛、反向时延） | 无主环境批次；基线在本仓库 `1218-rc1-pronoia-base05`（`stagger*`、`join*`、`rail3`、`rtt*`） | `stagger0-ro51` 等（`naming.md` 第 3 节） |

公共设置（`s5-matrix.md` 第 5 节）：`AS_SEND_LAT 3000`；监控 Incast 与长流 `QLEN 1`、`BW 10`、`QP 10` µs，`MON_END 100000`；训练 `QLEN 1`、`BW 100`、`QP 1000`；推理 `QLEN 10`、`BW 100`、`QP 1000`；训练与推理 `MON_END 1000000`。

## 2. 训练

### TR-M（DeepSeek-V3 的 MoE 层，`s3-train/tr-m_128g/manifest.json`）

- 128 GPU 上 DeepSeek-V3 训练的一个 PP stage：EP 64（8 台服务器）、注意力 DP、专家 DP 2，序列 4096；只仿真最后一个微批（窗口），2 层，每层通信量与完整模型相同。
- All-to-All 按 DeepEP：同 rail RDMA、每 token 最多去 4 个节点、每节点去重（平均每 token 去 3.46 台远端服务器）。计算时间按 FLOPs × H100 峰值 × 公开 MFU（dense 0.43、MoE 0.438），每个窗口 85.2 ms。
- 每 GPU 网络字节 2.83 GB，NVLink 0。

### TR-D（Llama 3 70B，`s3-train/tr-d_128g`）

- TP 8（机内，序列并行）× DP 16，分布式优化器，序列 8192；最后一个微批，4 层；计算 57.2 ms。
- 每 GPU 网络字节 2.41 GB（DP 环），NVLink 3.76 GB（TP）。

### 流量矩阵

![流量矩阵](figures/workload-matrix.png)

（`figures/workload-matrix.pdf`）一个训练窗口里服务器之间的跨服务器字节数，对数色标；NVLink 流量不在图中。

- **TR-M**：两个 EP 组（服务器 0–7、8–15）内部全互连（All-to-All，每对 1.63 GB）；服务器 i → i+1 另有 DP 环（2.75 GB，组内相加为 4.39 GB）；i ↔ i+8 是专家 DP（DP_EP，8.46 GB）。每个窗口 362 GB 跨服务器。
- **TR-D**：只有一个环 i → i+1（16 台服务器首尾相接，每对 19.25 GB），每个窗口 308 GB。

### 消息大小

![消息大小](figures/workload-sizes.png)

（`figures/workload-sizes.pdf`）跨服务器消息大小的累积分布：(a) 按条数，(b) 按字节。TR-M 15360 条，其中 3.3% 是 DP_EP 的消息（168、336 MiB），占约 37% 的字节；TR-D 30720 条，全部在 2.2–21 MiB。

## 3. 先验 $B$ 在训练负载里的取值（T5）

![每步 B](figures/workload-prior.png)

（`figures/workload-prior.pdf`，数据 `figures/workload-prior.csv`）每类集合通信的消息大小 $S$ 与先验 $B$（同一集合通信、同一步、流入同一接收端网卡、来自其他服务器的字节和）。

- **只有 TR-M 的 EP All-to-All 的 $B/S=7$**：每个接收端网卡同时收 EP 组内其他 7 台服务器的消息，先验起步 $C/7$。
- DP、DP_EP 的环每步每个接收端只收一条跨服务器消息，$B=S$，先验即线速起步。
- TR-D 的 TP 走 NVLink，不带先验。

所以训练里模块一（先验起步）只在 TR-M 的 All-to-All 上有作用；TR-D 主要检验闭环（`reports/2026-12-18-t5.md`）。

## 4. 推理 IN-128（`s5/in-*`，`infer_flows.py`）

- 部署：2 个 Prefill 实例 × 32 GPU（GPU 0–63）+ 1 个 Decode 实例 × 64 GPU（GPU 64–127），T-RO51_128g。
- 请求：Azure LLM inference trace 2023 的长度，泊松到达，负载 0.8，2 个解码步。
- KV Cache：DeepSeek-V3（MLA）约 69 KB/token，每请求 14–290 MB，从 Prefill 发往 Decode（P → D 的 Incast）。
- Decode：每层每步一次 DeepEP 低时延 All-to-All（dispatch + combine，FP8，每 token 每专家约 7 KB），KB 级小流。
- 变体：`in-mb2` 双微批（计算与通信重叠）、`in-mb1` 不重叠、`in-mb1-ch` 不重叠 + KV 加重（缓存命中 0.563）；`-dec` 只有 Decode、`-pg` 带优先级类别（RC3 用）。
- 先验：`COFLOW_FILE` 给出 coflow（一次 All-to-All 步或一次 KV 传输），$B$ = 同一 coflow 流入同一接收端的字节和（`entry.h` `start_injected_flows`）。
- 负载 0.8 时 TTFT 主要由 Prefill 排队决定，双微批下 TPOT 与 CC 无关（`s5-matrix.md` 9.3 节），所以推理的差别要在 mb1 与 KV 加重上看。

## 5. TR-μ 与长流微基准

- **Incast**（`incast_flows.py`）：T-RO51 发送端 GPU 8, 16, …, 8N → GPU 0（同 rail，经 1 台 ASW）；T-ToR 发送端 GPU 16 … 15+N → GPU 0（其他机架，跨 spine）。同时开始、无依赖，先验 $B=NS$，起步 $C/N$。
- **长流**（每流 128 MiB）：`stagger*`、`join`、`rail3`、`rtt` 在 T-RO51，`rtt-tor`、`rtt4-tor`、`join4-tor` 在 T-ToR，`rev<k>` 测 ACK 回程排队；定义见 `naming.md` 第 3 节与各实验 README。只用于机制分析（份额比、Jain、收敛时间），不作训推结论。
