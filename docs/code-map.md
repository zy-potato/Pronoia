# 代码地图：Pronoia 在 SimAI 中改了哪些文件、哪些函数

> 以 `git diff --stat e2e-main...pronoia` 为准（2026-12-18 T5 方案 A–D：SimAI-Sender `pronoia` `9ed03d5`，ns-3-alibabacloud-e2e `pronoia` `feb8b33`；A 单独为 `4aab8d3` / `1722b04`）。SimCCL 没有改动。
> 权威的代码在两条 `pronoia` 分支上，本文只是索引；看代码用 `git -C ../network-sim/SimAI diff origin/e2e-main...pronoia -- <文件>`。分支改了文件或函数时同步更新本文（CLAUDE.md 规则 8）。
> 算法的可读规格是 [`src/reference/pronoia.py`](../src/reference/pronoia.py)，函数对应见第 4 节。

## 1. ns-3-alibabacloud-e2e（`SimAI/ns-3-alibabacloud/simulation/src/`）：网卡上的控制律

| 文件 | 函数 / 成员 | 作用 |
|---|---|---|
| `point-to-point/model/rdma-hw.cc` | `RdmaHw::GetTypeId` | 新属性 `PronoiaKmin`、`PronoiaKmax`、`PronoiaPmax`（接收端交换机端口的 ECN 配置）、`PronoiaWire`、`PronoiaFair`（0–32） |
| | `RdmaHw::AddQueuePair(..., prior)` | **模块一，先验起步**（`cc_mode 12`）：$B$ 取参数 `prior`（集合通信消息，T5）或 `s_pnPrior`（注入流）；$R_0=C\cdot S/B$；初始化批状态 `qp->pn`；波次理想结束时刻 `t_dl`（m29 的节奏上限）；`PRONOIA_WIN` 时按 $R_0$ 设窗口；`PRONOIA_TRACE 2` 写 `S` 行 |
| | `RdmaHw::PostMessage(..., prior)` | 持久 QP 上来了新消息（FIX-025）：QP 已发空 → 记 `t_post`；带先验且 $B>S$（T5；方案 B 起 $B=S$ 与无先验相同）且空闲 → 按 $C\cdot S/B$ 重新起步、开新批、设窗口；忙 → 取 2 时节奏上限顺延 $B/C$；`PRONOIA_TRACE 2` 写 `P` 行 |
| | `RdmaHw::GetNxtPacket` | `cc_mode 12`：在途包的（末序号，发送时刻）记入 `qp->pn.tx`（T5 A） |
| | `RdmaHw::RecoverQueue` | `cc_mode 12`：清空 `pn.tx`（回退重传会重新登记；本平台不发生） |
| | `RdmaHw::ReceiveUdp` | 接收端：`PRONOIA_OWD 1` 时把数据包到达时刻写进 ACK（`SetRxTime`）；`PRONOIA_TRACE 2` 且 OWD 0 时以 ACK 序号为键记 ACK 生成时刻（只供插桩） |
| | `RdmaHw::ReceiveAck` | `cc_mode 12` 分派到 `HandleAckPronoia` |
| | `RdmaHw::HandleAckPronoia` | **模块二，闭环**：按 ACK 序号从 `pn.tx` 取发送时刻（`PRONOIA_TX_TS 0` 时断言等于回显值）；NACK 不作样本；累积一批 ACK（≥ RTT₀/2 且 ≥ 3 个）→ ① 测 $d,\rho,r,T$ → ② 目标负载 $u$ → ③ 新速率 $R$（`ChangeRate`）与窗口；`PRONOIA_FAIR` 0–32 的各候选结构都在这里（默认 29 = m29；30 C3-b、31 C3-b + C2、32 C3-a）；记 $y_{rev}$；`PRONOIA_TRACE 1/2` 写插桩（T5 起末列 `win`） |
| | `RdmaHw::PronoiaTarget` | 目标排队时延 $D$（$K_{min}/C$，25 起不超过半个网络基础 BDP） |
| | `RdmaHw::PronoiaWin` | T5 C1：速率 $R$ 下的窗口（`PRONOIA_WIN` 1–3，字节；0 = 无窗口） |
| | `RdmaHw::PronoiaFastDecrease` | T5 C2（`PRONOIA_FAIR 31`）：m29 跳过的 ACK 组成的批，$d>D$ 且 $\rho>1$ 时 $R\leftarrow\min(R,ur/\rho)$；插桩行 `inc` = 2 |
| | `RdmaHw::PronoiaEcnCap` | ECN 能证实的最大排队时延 $\bar d$（RED 曲线反函数，EWMA 增益 1/16） |
| | 静态成员定义（`GetNxtPacket` 之后） | `s_pnPrior`、`s_pnTrace`、`s_pnAcks`、`s_pnAckGen`、`s_pnNetRtt`、`s_pnOwd`、`s_pnColl`、`s_pnFwdBase`、`s_pnTxTs`、`s_pnWin`；常数 `PN_W 0.5`、`PN_A 0.001`、`PN_G 1/16`、`PN_N_MIN 3` |
| `point-to-point/model/rdma-hw.h` | 声明 | 上述成员；`AddQueuePair`/`PostMessage` 的 `prior` 参数（默认 0） |
| `point-to-point/model/rdma-queue-pair.h` | `RdmaQueuePair::pn` | 每 QP 的批与状态：`b0, t_upd, una, t_post, p, n, n_ecn, wire, x1, x2, a1, y1, y2, r_bar, rho_bar, t_dl`；`tx`（在途包的末序号与发送时刻，T5 A）；`y_rev`（C1）；`c2n, c2x1, c2a1, c2wire, c2y1, c2b0`（C2 的跳过批） |
| `point-to-point/model/qbb-header.cc/.h` | `qbbHeader::SetRxTime/GetRxTime`、`GetSerializedSize`、`Serialize`、`Deserialize` | ACK 携带接收时刻 4 B（只在 `CustomHeader::ackCarriesRxTime` 时序列化）；T5 A 起 Pronoia 的 ACK 不带发送时刻（INT NONE），54 B 补齐到 60 B |
| `network/utils/custom-header.cc/.h` | `CustomHeader::ackRxTime`、`ackCarriesRxTime`；`Serialize`、`Deserialize`、`GetAckSerializedSize` | 同上，交换机与网卡解析 ACK 的一侧；`PRONOIA_TX_TS 0` 时 Pronoia 的 ACK 62 B |

## 2. SimAI-Sender（`SimAI/astra-sim-alibabacloud/astra-sim/`）：配置、先验的来源

| 文件 | 函数 / 成员 | 作用 |
|---|---|---|
| `network_frontend/ns3/common.h` | 全局变量、`ReadConf` | 读配置键（第 3 节） |
| | `SetConfig` | 键的合法性检查（非 Pronoia 设了 Pronoia 键就报错退出；非 Pronoia 时 FAIR、OWD 强制为 0，基线不受影响；FAIR 30、31 要求 OWD 1；`PRONOIA_WIRE 0` 要求 `PRONOIA_TX_TS 0`；`PRONOIA_PRIOR 0` 时 COLL_PRIOR 记为 0）；打印生效的 FAIR、OWD、TX_TS、WIN、PRIOR；打开插桩文件；`GLOBAL_T 1` 时警告 |
| | `SetupNetwork` | `cc_mode 12`：按网卡速率把 `KMIN_MAP/KMAX_MAP/PMAX_MAP` 交给 RdmaHw，要求 `L2_ACK_INTERVAL 1`；OWD 时按拓扑算每对主机的前向基础时延 `s_pnFwdBase`；`s_pnNetRtt = maxRtt`；`ACK_SWITCH_PRIO` 时交换机 ACK 优先 |
| | （`cc_mode == 7 \|\| (12 && !pronoia_tx_ts)`） | INT TS 模式（数据包带发送时刻、ACK 回显）：TIMELY；Pronoia 只在 `PRONOIA_TX_TS 0` 时（T5 A 起默认 NONE） |
| `network_frontend/ns3/entry.h` | `start_injected_flows` | 注入流（推理、TR-μ）的 $B$：同一 coflow（有 `COFLOW_FILE`）或同一起始时刻、流入同一接收端的字节和 → `s_pnPrior`（`PRONOIA_PRIOR 0` 时不填） |
| | `conn_post` | `PRONOIA_COLL_PRIOR` 非 0 时把消息的 `flowTag.prior_bytes` 传给 `PostMessage`（T5） |
| `system/Sys.cc/.hh` | `Sys::pronoia_prior`；`generate_collective_phase` 中 4 处 | 集合通信的 $B$（T5）：各 rank 流模型的全集上，按（接收端，chunk，父流链深度）对跨服务器流求和；NVLink 流为 0；表共享、只读 |
| `system/collective/NcclFlowModel.cc/.hh` | `NcclFlowModel::pn_prior`；`ready`、`phy_ready` | 发消息时查表，写 `snd_req.flowTag.prior_bytes` |
| `system/AstraNetworkAPI.hh` | `ncclFlowTag::prior_bytes` | 消息的 $B$（0 = 无先验） |
| `ns-3-alibabacloud`（子模块指针） | — | 指向 ns-3 `pronoia` 的提交 |

## 3. 配置键（只对 `CC_MODE 12` 有效；其他 CC 设置这些键会报错退出，`ACK_SWITCH_PRIO` 除外）

| 键 | 取值（默认） | 作用 | 用途 |
|---|---|---|---|
| `CC_MODE 12` | — | 选 Pronoia | |
| `PRONOIA_FAIR` | 0–32（**29**） | 控制律：29 = m29（T4 定型）；0 = 最初设计；1–28 = 历次候选；30 = 29 + C3-b（单向时延下无 ECN 上界，要求 OWD 1），31 = 30 + C2，32 = 29 + C3-a（T5 候选，筛选中） | 复现旧结果 / T5 |
| `PRONOIA_OWD` | 0/1（**1**） | 1 = 前向单向排队时延（ACK 带接收时刻 4 B）；0 = RTT − 基础 RTT | T4 定型 |
| `PRONOIA_COLL_PRIOR` | 0/1/2（**0**，待定） | 集合通信消息的先验：1 = 空闲 QP 按 $C\cdot S/B$ 重新起步（方案 B 起只在 $B>S$ 时）；2 = 再加按消息的节奏上限 | T5 |
| `PRONOIA_WIRE` | 0/1（**1**） | 速率测量计入整个包头（52 B；TX_TS 0 时 60 B）；0 = 最初补丁的少 12 B（只能与 TX_TS 0 同用） | 复现旧结果 |
| `PRONOIA_TX_TS` | 0/1（**1**） | 1 = 发送端自己记录发送时刻（数据包头 52 B、ACK 60 B）；0 = 数据包带发送时刻（60 B、ACK 62 B），每个 ACK 断言记录 = 回显 | T5 A（0 复现 T4 到 A 之前的结果） |
| `PRONOIA_WIN` | 0–3（**0**，筛选中） | 在途字节窗口：1 = $\max(R(T_0+D),CT_0)+R\,y_{rev}$（OSCAR）；2 = $R(T_0+D)+R\,y_{rev}$；3 = $R\,T_0+R\,y_{rev}$ | T5 C1 |
| `PRONOIA_PRIOR` | 0/1（**1**） | 0 = 模块一整体关闭（无先验，$R_0=C$，无节奏上限；COLL_PRIOR 记为 0） | T5 D 消融 |
| `PRONOIA_TRACE` | 0/1/2（**0**） | 1 = 每批一行 `pronoia_trace.txt`（T5 起末列 `win`；C2 的跳过批 `inc` = 2）；2 = 另写每个 ACK、流启动、消息投递 `pronoia_acks.txt`（只读，不影响仿真） | `ref_vs_trace.py`、`coll_prior_check.py` |
| `ACK_SWITCH_PRIO` | 0/1（**0**） | 交换机里 ACK 进最高优先级队列（诊断键，对所有 CC 生效） | T3 反向时延诊断 |
| `GLOBAL_T` | `pronoia.conf` 设 0 | 每对主机自己的基础 RTT（平台键，FIX-032） | |
| `KMIN_MAP`、`KMAX_MAP`、`PMAX_MAP` | 交换机 ECN | Pronoia 也读它们算 $D=K_{min}/C$ 与 $\bar d$ | `simai/configs/` |

## 4. 参考实现 ↔ C++

| `src/reference/pronoia.py` | C++ |
|---|---|
| `Pronoia.__init__` / `start` | `AddQueuePair`（`cc_mode 12` 分支） |
| `on_post` | `PostMessage`（`cc_mode 12` 分支） |
| `window` | `PronoiaWin` |
| `_pre_ack` | `PronoiaFastDecrease` |
| `on_ack` | `HandleAckPronoia` 的批累积部分 |
| `_update` | `HandleAckPronoia` 的 ①②③ |
| `ecn_cap` | `PronoiaEcnCap` |

逐批核对：`simai/tests/ref_vs_trace.py`（读 `PRONOIA_TRACE 2` 的插桩）；集合通信 $B$ 的独立核对：`simai/tests/coll_prior_check.py`。

## 5. 本仓库里其他与代码有关的文件

| 文件 | 作用 |
|---|---|
| `deploy/lib.sh` | `PN_FILES_NS3`、`PN_FILES_SIMAI`：分支改动的文件（`binary_current` 判断二进制是否最新）；`BASE_*`：合并进分支的 `e2e-main` 提交 |
| `deploy/expected.txt` | 默认配置下 3 个 Pronoia 运行的指纹（排序后 `fct.txt` 的 sha256） |
| `simai/configs/pronoia.conf`、`pronoia-ecn-halfbdp.conf`、`ecn-halfbdp.conf` | Pronoia 的 CC 配置（HPCC 论文 ECN / 0.5 BDP ECN）；基线在 0.5 BDP 下只替换 ECN 三张表 |
| `src/simai/FIX-034-draft.md` | 将来并入主环境时 `docs/simai-fixes.md` 的登记草稿 |
