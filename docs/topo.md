# 拓扑：T-ToR_128g 与 T-RO51_128g

> 依据：主环境 `SimAI-exp/topo/s1/`（`gen.sh`、`README.md`）、`docs/scenario-plan.md` 3.1 节、`docs/s1-topology.md`。结构由拓扑文件统计核对（2026-12-18）。拓扑文件不手改，以主环境为准。
> 图的源文件：`figures/topo-tor.drawio`、`figures/topo-ro51.drawio`（由 `figures/topo_drawio.py` 写出，可在 draw.io 中编辑）；导出 `*.drawio.pdf`、`*.drawio.png`。

## 1. 共同参数

| 参数 | 值 | 来源 |
|---|---|---|
| 规模 | 16 台服务器 × 8 张 H100 = 128 GPU；每台服务器 8 张网卡（每 GPU 一张） | 拓扑文件头 `168 8 16 24 384`：168 个节点（128 GPU + 16 NVSwitch + 24 台交换机），384 条链路 |
| 服务器内 | 8 块 GPU 经 1 台 NVSwitch 互连，2.88 Tb/s、25 ns，不经网卡 | 拓扑文件 |
| 网络链路 | 400 Gb/s，传播时延 1 µs（256 条） | `gen.sh` `LINK_LATENCY=0.001ms`（HPCC 论文仿真的取值） |
| 上下行比 | 1:1（leaf 下行 16、上行 16） | `gen.sh` |
| 基础 RTT | 经 1 台交换机 4.17 µs；经 spine（3 台交换机）8.32 µs | 拓扑计算（4 或 8 段链路的传播 + 包的串行化） |
| BDP | 400 Gb/s × 8.32 µs ≈ 416 KB | |
| 路由 | 静态 ECMP，按五元组哈希；SEED 改变哈希种子 | SimAI |
| 交换机缓存 | 3.125 MB/Tbps，PFC 开启（无损），动态阈值 | `configs/base.conf` |

## 2. 交换机 ECN（两种都跑，U1）

| 配置 | $K_{min}$ / $K_{max}$ / $P_{max}$（400G 端口） | 文件 | 用例后缀 |
|---|---|---|---|
| HPCC 论文配置 | 1.6 MB / 6.4 MB / 0.2 | 主环境 `configs/cc/*.conf`（基线）；本仓库 `simai/configs/pronoia.conf` | （无） |
| 0.5 BDP | 200 KB / 800 KB / 0.2 | 本仓库 `pronoia-ecn-halfbdp.conf`；基线加 `ecn-halfbdp.conf`（只替换 ECN 三张表） | `-e05` |

RED 在出队时打标记。Pronoia 读同一组 ECN 参数算目标队列 $D=K_{min}/C$（不超过半个 BDP）与 ECN 上界 $\bar d$，所以两种配置下的目标几乎相同。

## 3. T-ToR_128g

![T-ToR_128g](figures/topo-tor.drawio.png)

| 项 | 内容 |
|---|---|
| 对应真实网络 | Meta AI Zone 式，每机架一台 ToR，非 rail 优化 |
| 结构 | 8 台 ToR（交换机 144–151），每台下接 2 台服务器的 16 张网卡、上接 16 台 spine 各 1 条；16 台 spine（152–167），各接 8 台 ToR |
| 机架 | 机架 k = 服务器 2k、2k+1 = GPU 16k … 16k+15 |
| 路径 | 机架内：GPU → ToR → GPU，1 条，4.17 µs；跨机架：GPU → ToR → spine → ToR → GPU，**16 条等价路径**，8.32 µs |
| 用途 | RC2 主拓扑（任何跨机架流量都有 ECMP 冲突）；**RC1 的跨机架 Incast**：TR-M 的 All-to-All（T-ToR 上 DCQCN 每个训练窗口平均约 24 万个 PFC 暂停帧，`1212-p0-s5-train` 5 SEED）、TR-μ N = 16/32/64；RTT 公平用例（机架内 4.17 µs 对跨机架 8.32 µs） |
| Pronoia 用例 | `trm-tor`、`trd-tor`、`inc{16,32,64}x{4,16}m-tor`、`rtt-tor`、`rtt4-tor`、`join4-tor` |

## 4. T-RO51_128g

![T-RO51_128g](figures/topo-ro51.drawio.png)

| 项 | 内容 |
|---|---|
| 对应真实网络 | NVIDIA Spectrum-X / 阿里 HPN 式 rail 优化、单 segment（51.2T 交换机） |
| 结构 | 8 台 ASW（144–151），ASW r 接每台服务器的第 r 张网卡（GPU 8s + r），上接 16 台 PSW 各 1 条；16 台 PSW（152–167） |
| 路径 | 同 rail（GPU i、j，i ≡ j mod 8）：GPU → ASW → GPU，1 条，**没有 ECMP**，4.17 µs；跨 rail：ASW → PSW → ASW，16 条等价路径，8.32 µs |
| 跨 rail 流量何时出现 | 真实栈中 NCCL 的 PXN 先在服务器内经 NVLink 换到目标 rail 再发，所以通常没有；关闭 PXN 或 DeepEP 低时延模式时出现（`scenario-plan.md` 第 2 节）。用到跨 rail 的用例只作机制分析 |
| 用途 | RC1、RC3、推理、训推混合的主拓扑；同 rail 的 N 打 1（N ≤ 15）；TR-M 的 DeepEP All-to-All 走同 rail 并按节点去重，这里**没有 Incast**（队列峰值 0.03 MB，`1218-rc1-pronoia-t5-screen`）；IN-128 推理 |
| Pronoia 用例 | `trm-ro51`、`inc{4,8,15}x{4,16}m-ro51`、`mb2rr-ro51` 等推理用例、`stagger*`、`join`、`rail3`、`rev*`（同 rail）、`rtt-ro51`（跨 rail，机制分析） |

## 5. 未用到的拓扑

主环境还有 T-HPN（双 ToR，验证"RC1 不依赖单 ToR"，尚未做）、T-RO25（RC2 用）以及 256/512 GPU 版本；规模变化时等价路径数随之变化，比较时要注明（`topo/s1/README.md`）。
