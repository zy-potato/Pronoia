# 阶段 2：SimAI 补丁审阅、实现缺陷修复与部署检查（2026-12-17，本机）

> 对象：`src/simai/patches/ns-3-alibabacloud-e2e.patch`、`src/simai/patches/SimAI-Sender.patch`，打在推敲检出 `~/research/projects/SimAI-Pronoia/network-sim`（SimAI-E2E `42d3d81`；SimAI `d855c03`、ns-3 `2d84199`）上。
> 范围：只修实现缺陷，不改控制律（CLAUDE.md 规则 7、8）。控制律层面的公平收敛问题在阶段 3 处理。

## 结论摘要

| # | 检查项 | 结论 |
|---|---|---|
| 1 | 补丁能否干净打上；`cc_mode ≠ 12` 的路径是否一行未改 | 确认无问题 |
| 2 | 无符号运算下溢、除零 | 一处可能下溢 → **已修（F2）**；其余有保护 |
| 3 | `R_0` 未夹到 `MIN_RATE` 以上 | **是问题 → 已修（F1）** |
| 4 | NACK 也进入 `HandleAckPronoia` | 确认无害（说明见 2.4） |
| 5 | ECN 回显依赖逐包 ACK | 是隐含前提 → **已加配置检查（F3）** |
| 6 | 线路字节的包头大小 | 确认无问题 |
| 7 | 先验表 `s_pnPrior`：键冲突、MTP 安全、集合通信 QP | 确认无问题 |
| 8 | ECN 映射按网卡速率取值 | 缺条目时静默得到 $D=0$ → **已加检查（F3）** |
| 9 | `pronoia.conf` 的平台键 | 确认与算法假设一致 |
| 10 | 编译警告 | 见第 4 节 |
| 11 | `check.sh --infer` | 见第 5 节 |

## 1. 补丁的范围

ns-3 补丁改 3 个文件：`rdma-hw.h`（属性、先验表、函数声明）、`rdma-queue-pair.h`（每 QP 的 `pn` 状态）、`rdma-hw.cc`。`rdma-hw.cc` 中改动的位置：

| 位置 | 改动 | 对其他 CC 的影响 |
|---|---|---|
| `GetTypeId` | 新增 3 个属性 `PronoiaKmin/Kmax/Pmax` | 无（只新增） |
| `AddQueuePair` | `else if (m_cc_mode == 12)` 分支 | 无（新分支） |
| `PostMessage` | `if (m_cc_mode == 12 && …)` 记录 `t_post` | 无（条件含 cc_mode） |
| `ReceiveAck` | `else if (m_cc_mode == 12)` 分派 | 无（新分支） |
| 文件末尾 | `s_pnPrior` 定义、`PronoiaEcnCap`、`HandleAckPronoia` | 无（新函数） |

SimAI-Sender 补丁改 2 个文件：`common.h` 中 `IntHeader::TS` 的条件加上 `cc_mode == 12`，以及 `if (cc_mode == 12)` 下的 3 个属性设置；`entry.h` 中 `if (cc_mode == 12)` 下的先验计算。**`cc_mode ≠ 12` 时执行的代码一行未变**（第 5 节的确定性测试与基线逐项比对是对此的实测确认）。

## 2. 逐项核对

### 2.1 无符号运算与除零（`HandleAckPronoia`）

| 表达式 | 何时可能出错 | 结论 |
|---|---|---|
| `now - s.a1` | `a1` 是本批第一个 ACK 的到达时刻，≤ now | 安全 |
| `s.x2 - s.b0` | 前面已有 `s.x2 <= s.b0` 时返回 | 安全 |
| `s.x2 - s.x1`（$\rho$） | 三元表达式先判断 `s.x2 <= s.x1` | 安全 |
| `s.x1 - (s.x2 - s.x1) / (s.n - 1)`（持久 QP 规则） | 若 `x2 < x1`（被确认包的发送时间不单调，例如 go-back-N 之后），`x2 - x1` 下溢为极大值，`b0` 被写成错误值 | **F2：加条件 `s.x2 > s.x1`**。正常情况下 `x2 ≥ x1`，结果不变 |
| `/(s.n - 1)` | `n ≥ 3` | 安全 |
| `now - s.b0`、`now - s.t_upd` | `b0 ≤ x2 < now`；`t_upd ≤ now` | 安全 |
| `PronoiaEcnCap` 中 `/m_pn_pmax` | `pmax = 0` 时 `f ≥ 0` 恒成立，先返回 ∞，不会除零 | 安全 |
| `AddQueuePair` 中 `/qp->m_rate.GetBitRate()` | $R_0$ 截断成 0 bit/s 时除零（见 2.2） | 由 F1 消除 |

### 2.2 起步速率未夹到 `MIN_RATE`（F1）

原代码 $R_0=C\cdot S/B$ 直接写入 `qp->m_rate`，之后的所有速率都夹在 `[MIN_RATE, C]`，唯独起步没有。$S/B<\text{MIN\_RATE}/C=1/400$（400G、1 Gb/s）时起步低于网卡最低速率；极端时（$S/B<1/(400\times10^9)$）截断成 0，`gap` 的计算除零。推理负载中同一 coflow 内的小流（几 KB）与大流（MB 级）同属一个接收端，第一种情况会出现。

修正：$R_0=\text{clip}(C\cdot S/B,\ \text{MIN\_RATE},\ C)$，与之后每次更新的夹紧一致。参考实现 `start()` 同步修改。只影响 $S/B<1/400$ 的流。

### 2.3 持久 QP 与 `PostMessage`

`qp->snd_nxt >= qp->m_size`（已无数据可发）时记录 `t_post`，语义正确。

### 2.4 NACK

`ReceiveAck` 对 ACK 与 NACK（`l3Prot == 0xFD`）都调用 CC 处理函数；`snd_una` 在调用前更新。NACK 携带乱序到达那个包的发送时间戳（`ReceiveUdp` 中 `seqh.SetIntHeader(ch.udp.ih)`），其时延样本是真实的；NACK 不推进 `snd_una`，所以 `acked = 0`，不计入字节。go-back-N 重传的包时间戳更晚，发送时间仍单调。实验中误码率为 0、ECMP 按流哈希，NACK 不出现。**无害**。

### 2.5 ECN 回显（F3 的一半）

接收端只把**本包**的 ECN 位回显到它触发的 ACK 上（`ReceiveUdp`：`if (ecnbits) seqh.SetCnp()`），不累积。`L2_ACK_INTERVAL 1`（`base.conf`）时每包一个 ACK，比例 $f$ 正确；若改为每 k 个包一个 ACK，未被确认的包上的标记会丢失，$f$ 被系统性低估。**F3：`cc_mode == 12` 且 `L2_ACK_INTERVAL ≠ 1` 时拒绝运行并说明原因。**

### 2.6 线路字节

`GetNxtPacket` 依次加 `SimpleSeqTsHeader`、`UdpHeader`、`Ipv4Header`、`PppHeader`（2 B）；`CustomHeader::GetStaticWholeHeaderSize() = 14 + 20 + GetUdpHeaderSize()`（按以太网 14 B 计）。补丁用 `GetStaticWholeHeaderSize() - 12`，即 PPP 2 B，与实际发出的包一致。每消息末包较短时 `ceil(acked/mtu)` 按批计算，可能与按消息计算差一个包头（几十字节），可忽略。

### 2.7 先验表 `s_pnPrior`

- **何时写、何时读**：`start_injected_flows()`（`entry.h:1073`，在 `Simulator::Run()` 之前）一次写完所有注入流的条目，包括 DAG 中之后才启动的流；运行中只在 `AddQueuePair` 里 `find`。多线程（MTP）下只有并发读，`std::map` 并发只读是安全的。
- **键冲突**：键为 `(sip, dip, sport)`。注入流的 sport 由 `portNumber[src][dst]++` 分配并登记在 `injected_keys`；集合通信 QP 的 sport 由 `alloc_port` 分配，**分配时跳过 `injected_keys` 中已有的端口**（`entry.h:300-310`），理想 sport 计划也检查冲突（`entry.h:1014`）。所以集合通信 QP 不会误取注入流的先验。
- **集合通信 QP**：没有条目，`B = S`，线速起步（与基线相同）。
- **已知限制**：`FW_SCHED`（RC3 的框架层基线）下注入流按块提交，`AddQueuePair` 收到的 `size` 是第一块，先验会低估起步速率。RC1 实验不与 `FW_SCHED` 同时用；RC1+RC3 联合评估时再处理。

### 2.8 ECN 映射（F3 的另一半）

`common.h` 用 `rate2kmin[nic_rate]` 等取接收端口的 ECN 配置。这三个表是 `unordered_map`，`operator[]` 在缺条目时插入 0：`KMIN_MAP` 没有网卡速率这一项时，$D=0$、$K_{max}=0$，算法静默退化。**F3：缺条目时拒绝运行。** 本课题拓扑中瓶颈端口与网卡同为 400G，映射里有该项。

### 2.9 `pronoia.conf` 的平台键

| 键 | 值 | 与算法假设 |
|---|---|---|
| `CC_MODE` | 12 | — |
| `GLOBAL_T` | 0 | 每对主机各自的基线 RTT（`m_baseRtt`），排队时延 = RTT − 本对的基线，~~正确~~ **更正（阶段 4）：配置意图正确，但平台读入后强制改为 1，从未生效；本次审阅只看了配置与公式，没核对 QP 实际的 `m_baseRtt`。SimAI FIX-032 修复，见 `reports/2026-12-17-stage4.md` 第 2.1 节** |
| `HAS_WIN`、`VAR_WIN` | 0 | 纯速率控制，与设计一致 |
| `RATE_BOUND` | 1 | 按速率发包（令牌桶，FIX-031） |
| `ACK_HIGH_PRIO` | 1 | 与 DCQCN、TIMELY 的配置相同；反向时延小，是 ECN 门控"未证实的时延被截掉"的前提之一 |
| `MIN_RATE` | 1000Mb/s | 与三个基线相同 |
| `L2_ACK_INTERVAL` | 1（来自 `base.conf`） | 逐包 ACK，ECN 比例正确（F3 现在强制） |
| ECN 映射 | 与基线相同（HPCC 论文） | 对照环境一致；`pronoia-ecn-halfbdp.conf` 另作敏感性 |

## 3. 修复（F1–F3，不改控制律）

| # | 文件 | 修改 | 对结果的影响 |
|---|---|---|---|
| F1 | `rdma-hw.cc` `AddQueuePair`；`src/reference/pronoia.py` `start` | $R_0=\min(C,\max(\text{MIN\_RATE},C\cdot S/B))$ | 只影响 $S/B<1/400$ 的流；`check.sh` 的三个 Pronoia 用例逐流不变（其中没有这样的流） |
| F2 | `rdma-hw.cc` `HandleAckPronoia`；参考实现 `_update` | 持久 QP 规则加条件 `x2 > x1` | 正常情况下不触发；结果不变 |
| F3 | `common.h` `SetupNetwork` | `cc_mode 12` 时：ECN 映射缺网卡速率条目、或 `L2_ACK_INTERVAL ≠ 1`，打印原因并退出 | 不影响合法配置 |

同步：`src/simai/patches/` 由工作区 `git diff` 重新生成（反向 `git apply --check` 确认与工作区一致）；`src/simai/pronoia_core.cc`、`docs/design-overview.md`（第 4 节加夹紧说明）、`src/simai/FIX-032-draft.md` 同步修改。`microsim/check_reference.py` 重跑与 `results/microsim/check-reference.txt` 逐行相同。`deploy/expected.txt` 不需要改。

**F3 的实测**：把 `tor-n64-4m-pronoia` 的 `run.conf` 改为 `L2_ACK_INTERVAL 2`，模拟器打印 "CC_MODE 12 (Pronoia) needs L2_ACK_INTERVAL 1 …" 并以 1 退出。把 `KMIN_MAP` 删到只剩 25G 一项时，平台原有的交换机端口断言（`common.h:1106` "must set kmin for each link speed"）先于 F3 触发；F3 补的是"网卡速率与所有交换机端口速率都不同"的情形，本课题拓扑中构造不出，按代码审阅确认。

## 4. 编译警告

完整编译共 249 条警告。按文件与行号对照补丁新增的代码块（`rdma-hw.cc` 327–342、366–367、628–629、1402–1478；`rdma-hw.h`、`rdma-queue-pair.h` 的新增结构；`common.h` 876、1185–1197；`entry.h` 242–272）：**没有一条落在补丁代码中**。涉及这些文件的警告（如 `rdma-hw.cc` 的 `unused variable 'sid'`、`'new_incStage' may be used uninitialized`，`common.h:1076` 的 `-Wformat-overflow`，`entry.h:635` 的 `unused variable 'pg'`）都在原有代码上，行号因插入而后移。

## 5. 部署检查

两次 `deploy/check.sh --infer`，全部通过：

| 项 | 修复前（原补丁，批次 `1217-*-check-153203`） | 修复后（F1–F3，批次 `1217-*-check-154016`） |
|---|---|---|
| 1 部署 | 已部署，模拟器是新编译的 | 同 |
| 2 确定性（DCQCN/TIMELY/HPCC，1 与 8 线程） | PASS，哈希与 `determinism-ref.txt` 相同 | PASS，同 |
| 3 基线（ro51-n8-4m-hpcc、tor-n16-4m-dcqcn、tor-n32-4m-timely） | 与 `1213-p0-s5-incast` 的 summary **逐项相同** | 同 |
| 4 Pronoia（tor-n64-4m、ro51-n8-16m-e05、mb2-rr-e05） | 与云端已验证的运行**逐流相同**（排序后 `fct.txt` 的 sha256） | 同 |

结论：补丁在本机上部署正确；`cc_mode ≠ 12` 的行为与平台原版逐字节相同；本机的 Pronoia 与云端结果逐流相同，修复不改变这些结果。推敲检出保持部署状态（阶段 3 起在其上试验）。

## 6. 本阶段改动（Pronoia 仓库）

- `src/reference/pronoia.py`、`src/simai/patches/*.patch`、`src/simai/pronoia_core.cc`：F1–F3。
- `docs/design-overview.md`、`src/simai/FIX-032-draft.md`：夹紧与配置检查的说明。
- `runs/202612/1217-rc1-pronoia-{incast,infer}-check-{153203,154016}/`：两次检查的 manifest、summary（raw 不入库）。
- `HANDOFF.md`：阶段计划按用户 2026-12-17 的决定调整（阶段 3 公平收敛对比、阶段 4 多跳与稳定性量化；不以复现云端结果为目标；每 1–2 个阶段换会话）。
