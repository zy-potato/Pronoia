# 代码地图：闭环 Pronoia 在 SimAI 里的位置

> 以 `git diff e2e-main...pronoia-closed-loop` 为准，SimAI-Sender 和 ns-3-alibabacloud-e2e 各有一条同名分支。算法见 [design-overview.md](design-overview.md)，可读规格见 [`src/reference/pronoia.py`](../src/reference/pronoia.py)。先验的代码在 `pronoia` 分支。

## ns-3-alibabacloud-e2e（`simulation/src/`）

| 文件 | 位置 | 作用 |
|---|---|---|
| `point-to-point/model/rdma-hw.cc` | `HandleAckPronoia` | 控制律：取发送时刻，攒一批，然后测量、目标、速率三步 |
| | `PronoiaSendTime` | 按 ACK 序号取包的发送时刻 |
| | `PronoiaStart` | 新 QP：线速起步，只发第一批（$T_0/4$） |
| | `PronoiaResume`（`PostMessage` 调用） | QP 发空后又来消息时重新开始一批 |
| | `GetNxtPacket`、`RecoverQueue` | 记录、清空在途包的发送时刻 `pn.tx` |
| | `ReceiveUdp` | 接收端把到达时刻写进 ACK |
| `point-to-point/model/rdma-hw.h` | `PronoiaConfig s_pn` | 四个常数、$RTT_{max}$、各主机对的 $F_0$、插桩文件 |
| `point-to-point/model/rdma-queue-pair.h` | `RdmaQueuePair::pn` | 每 QP 状态：`tx`、`t_upd`、`n`、`x1`、`rx1`、`s1` |
| `point-to-point/model/qbb-header.*`、`network/utils/custom-header.*` | `RxTime`、`ackCarriesRxTime` | ACK 里 4 字节的接收时刻，只在 `CC_MODE 12` 时有 |

`INIT_RATE_N`（DCQCN、HPCC 的静态 $C/N$ 起步）也在这条分支上，只供基线对照，与 Pronoia 无关。

## SimAI-Sender（`astra-sim-alibabacloud/astra-sim/network_frontend/ns3/common.h`）

读配置键；按拓扑算 $F_0$ 与 $RTT_{max}$；要求 `L2_ACK_INTERVAL 1`（每包一个 ACK）。

| 配置键 | 默认 | 作用 |
|---|---|---|
| `CC_MODE 12` | | 选 Pronoia |
| `PRONOIA_W`、`PRONOIA_N_MIN`、`PRONOIA_D_FRAC`、`PRONOIA_LOOPS` | 0.25、3、1/7、2 | 四个常数，敏感性实验用 |
| `PRONOIA_START`、`PRONOIA_P` | 0、0.5 | 只供消融：起步窗口（BDP 的倍数，0 为一批）、目标的指数（0 为各流目标相同） |
| `PRONOIA_TRACE` | 0 | 1：每次更新一行 `pronoia_trace.txt`；2：另写每次起步、恢复发送和每个 ACK `pronoia_acks.txt` |

## 核对

`simai/tests/ref_vs_trace.py <运行目录>`：把 `PRONOIA_TRACE 2` 的 ACK 逐个喂给参考实现，要求在同一个 ACK 上更新，并算出相同的 $y,\mu,q^*,T,u,R$。
