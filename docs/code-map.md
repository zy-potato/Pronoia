# 代码地图：Pronoia 在 SimAI 中改了哪些文件、哪些函数

> 以 `git diff --stat e2e-main...pronoia` 为准（2026-12-19 T5 代码收敛后：只保留最终控制律；SimAI-Sender `pronoia` `8687415`，ns-3-alibabacloud-e2e `pronoia` `668fb9a`）。SimCCL 没有改动。
> 权威的代码在两条 `pronoia` 分支上，本文只是索引；看代码用 `git -C ../network-sim/SimAI diff origin/e2e-main...pronoia -- <文件>`。分支改了文件或函数时同步更新本文（CLAUDE.md 规则 8）。
> 算法的可读规格是 [`src/reference/pronoia.py`](../src/reference/pronoia.py)，函数对应见第 4 节。收敛前的历史候选（`PRONOIA_FAIR` 0–34、`PRONOIA_ABL`、`PRONOIA_WIN` 0–4、`PRONOIA_OWD 0`、`PRONOIA_TX_TS 0`、`PRONOIA_WIRE 0`、`ACK_SWITCH_PRIO`）由收敛前的提交复现（SimAI-Sender `f5ffb54`、ns-3 `bb9481f`；旧批次的 `pronoia-deploy.json` 记有各自的提交）。

## 1. ns-3-alibabacloud-e2e（`SimAI/ns-3-alibabacloud/simulation/src/`）：网卡上的控制律

| 文件 | 函数 / 成员 | 作用 |
|---|---|---|
| `point-to-point/model/rdma-hw.cc` | `RdmaHw::GetTypeId` | 属性 `PronoiaKmin`（接收端交换机端口的 $K_{min}$，$D=K_{min}/C$） |
| | `RdmaHw::AddQueuePair(..., prior)` | **模块一，先验起步**（`cc_mode 12`）：$B$ 取参数 `prior`（集合通信消息）或 `s_pnPrior`（注入流）；$R_0=C\cdot S/B$；批状态 `qp->pn`；波次理想结束时刻 `t_dl`（节奏上限 M）；起步窗口；`PRONOIA_TRACE 2` 写 `S` 行 |
| | `RdmaHw::PostMessage(..., prior)` | 持久 QP 上来了新消息（FIX-025）：QP 已发空 → 记 `t_post`；带先验且 $B>S$ 且空闲 → 按 $C\cdot S/B$ 重新起步、开新批、设窗口；忙 → `PRONOIA_COLL_PRIOR 2` 时节奏上限顺延 $B/C$；`PRONOIA_TRACE 2` 写 `P` 行 |
| | `RdmaHw::GetNxtPacket` | 在途包的（末序号，发送时刻）记入 `qp->pn.tx` |
| | `RdmaHw::RecoverQueue` | 清空 `pn.tx`（回退重传会重新登记；本平台不发生） |
| | `RdmaHw::ReceiveUdp` | 接收端把数据包到达时刻写进 ACK（`SetRxTime`，4 B） |
| | `RdmaHw::ReceiveAck` | `cc_mode 12` 分派到 `HandleAckPronoia` |
| | `RdmaHw::HandleAckPronoia` | **模块二，闭环**：按 ACK 序号取发送时刻；前向单向排队时延 $y$ 与 ACK 回程排队 $y_{rev}$；新鲜批（≥ RTT₀/2 且 ≥ 3 个 ACK）→ ① 测 $d,\rho,\rho_m,r,T$ → ② $d_q$、份额点 $D_t$、目标负载 $u$（空队列探测）→ ③ 新速率 $R$（增速不倒退、$aC$、截断、节奏上限 M）与窗口；`PRONOIA_TRACE 1/2` 写插桩 |
| | `RdmaHw::PronoiaTarget` | 目标排队时延 $D=\min(K_{min}/C,\ \text{RTT}_{max}/2)$ |
| | `RdmaHw::PronoiaWin` | 速率 $R$ 下的在途字节窗口 $\max(R(T_0+D),CT_0)+R\,y_{rev}$（OSCAR Alg. 2 第 12 行） |
| | 静态成员定义（`GetNxtPacket` 之后） | `s_pnPrior`、`s_pnTrace`、`s_pnAcks`、`s_pnNetRtt`、`s_pnColl`、`s_pnFwdBase`；常数 `PN_W 0.5`、`PN_A 0.001`、`PN_N_MIN 3` |
| `point-to-point/model/rdma-hw.h` | 声明 | 上述成员；`AddQueuePair`/`PostMessage` 的 `prior` 参数（默认 0） |
| `point-to-point/model/rdma-queue-pair.h` | `RdmaQueuePair::pn` | 每 QP 的批与状态：`b0, t_upd, una, t_post, n, wire, x1, x2, a1, y1, y2, t_dl, tx, y_rev` |
| `point-to-point/model/qbb-header.cc/.h` | `qbbHeader::SetRxTime/GetRxTime`、`GetSerializedSize`、`Serialize`、`Deserialize` | ACK 携带接收时刻 4 B（只在 `CustomHeader::ackCarriesRxTime` 时序列化）；Pronoia 的 ACK 54 B 补齐到 60 B |
| `network/utils/custom-header.cc/.h` | `CustomHeader::ackRxTime`、`ackCarriesRxTime`；`Serialize`、`Deserialize`、`GetAckSerializedSize` | 同上，交换机与网卡解析 ACK 的一侧 |

## 2. SimAI-Sender（`SimAI/astra-sim-alibabacloud/astra-sim/`）：配置、先验的来源

| 文件 | 函数 / 成员 | 作用 |
|---|---|---|
| `network_frontend/ns3/common.h` | 全局变量、`ReadConf` | 读配置键（第 3 节） |
| | `SetConfig` | 键的合法性检查（非 Pronoia 设了 Pronoia 键就报错退出）；`PRONOIA_PRIOR 0` 时 COLL_PRIOR 记为 0；打印生效值；Pronoia 的 ACK 带接收时刻（`ackCarriesRxTime`）；打开插桩文件 |
| | `SetupNetwork` | `cc_mode 12`：按网卡速率把 `KMIN_MAP` 交给 RdmaHw，要求 `L2_ACK_INTERVAL 1`；按拓扑算每对主机的前向基础时延 `s_pnFwdBase`；`s_pnNetRtt = maxRtt` |
| `network_frontend/ns3/entry.h` | `start_injected_flows` | 注入流（推理、TR-μ）的 $B$：同一 coflow（有 `COFLOW_FILE`）或同一起始时刻、流入同一接收端的字节和 → `s_pnPrior`（`PRONOIA_PRIOR 0` 时不填） |
| | `conn_post` | `PRONOIA_COLL_PRIOR` 非 0 时把消息的 `flowTag.prior_bytes` 传给 `PostMessage` |
| `system/Sys.cc/.hh` | `Sys::pronoia_prior`；`generate_collective_phase` 中 4 处 | 集合通信的 $B$：各 rank 流模型的全集上，按（接收端，chunk，父流链深度）对跨服务器流求和；NVLink 流为 0；表共享、只读 |
| `system/collective/NcclFlowModel.cc/.hh` | `NcclFlowModel::pn_prior`；`ready`、`phy_ready` | 发消息时查表，写 `snd_req.flowTag.prior_bytes` |
| `system/AstraNetworkAPI.hh` | `ncclFlowTag::prior_bytes` | 消息的 $B$（0 = 无先验） |
| `ns-3-alibabacloud`（子模块指针） | — | 指向 ns-3 `pronoia` 的提交 |

## 3. 配置键（只对 `CC_MODE 12` 有效；其他 CC 设置这些键会报错退出）

| 键 | 取值（默认） | 作用 | 用途 |
|---|---|---|---|
| `CC_MODE 12` | — | 选 Pronoia（最终控制律，无候选键） | |
| `PRONOIA_COLL_PRIOR` | 0/1/2（**0**） | 集合通信消息的先验：1 = 空闲 QP 按 $C\cdot S/B$ 重新起步（只在 $B>S$ 时）；2 = 再加按消息的节奏上限（训练用例都用 2） | 模块一 |
| `PRONOIA_PRIOR` | 0/1（**1**） | 0 = 模块一整体关闭（无先验，$R_0=C$，无节奏上限；COLL_PRIOR 记为 0） | 先验消融（E3′） |
| `PRONOIA_TRACE` | 0/1/2（**0**） | 1 = 每批一行 `pronoia_trace.txt`（`now node dip sport n x1 y1 x2 y2 b0 d r rho u inc R_old R ai win`）；2 = 另写每个 ACK、流启动、消息投递 `pronoia_acks.txt`（只读，不影响仿真） | `ref_vs_trace.py`、`coll_prior_check.py` |
| `GLOBAL_T` | `pronoia.conf` 设 0 | 每对主机自己的基础 RTT（平台键，FIX-032） | |
| `KMIN_MAP` | 交换机 ECN | Pronoia 读它算 $D=K_{min}/C$ | `simai/configs/` |

## 4. 参考实现 ↔ C++

| `src/reference/pronoia.py` | C++ |
|---|---|
| `Pronoia.__init__` / `start` | `AddQueuePair`（`cc_mode 12` 分支） |
| `on_post` | `PostMessage`（`cc_mode 12` 分支） |
| `window` | `PronoiaWin` |
| `on_ack` | `HandleAckPronoia` 的批累积部分 |
| `_update` | `HandleAckPronoia` 的 ①②③ |

逐批核对：`simai/tests/ref_vs_trace.py`（读 `PRONOIA_TRACE 2` 的插桩）；集合通信 $B$ 的独立核对：`simai/tests/coll_prior_check.py`。

## 5. 本仓库里其他与代码有关的文件

| 文件 | 作用 |
|---|---|
| `deploy/lib.sh` | `PN_FILES_NS3`、`PN_FILES_SIMAI`：分支改动的文件（`binary_current` 判断二进制是否最新）；`BASE_*`：合并进分支的 `e2e-main` 提交 |
| `deploy/expected.txt` | 默认配置下 3 个 Pronoia 运行的指纹（排序后 `fct.txt` 的 sha256） |
| `simai/configs/pronoia.conf`、`pronoia-ecn-halfbdp.conf`、`ecn-halfbdp.conf` | Pronoia 的 CC 配置（HPCC 论文 ECN / 0.5 BDP ECN）；基线在 0.5 BDP 下只替换 ECN 三张表 |
| `src/simai/FIX-034-draft.md` | 将来并入主环境时 `docs/simai-fixes.md` 的登记草稿 |
