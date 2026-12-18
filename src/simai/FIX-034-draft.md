## FIX-034 新增：RC1 Pronoia 拥塞控制（`CC_MODE 12`）——发送端每 QP 速率控制、按先验字节起步

> 状态：已完成（初步验证） ｜ 仓库与提交：ns-3 `（待提交）`、SimAI `（待提交）`、根仓库 `（待提交）` ｜ 日期：2026-12-17 ｜ 验证：`determinism.py --compare` 三种基线 PASS；基线重跑与 S5 summary 逐项相同；见第 5 节末尾

> **2026-12-18 更新（T4）**：默认控制律改为 m29、排队时延改为前向单向时延（`PRONOIA_OWD 1`：接收端把数据包到达时刻的低 32 位写进 ACK，ACK 由 60 B 变为 62 B，只在 `CC_MODE 12` 时；涉及 `custom-header`、`qbb-header`）；下面第 5 节的控制律是最初版本，并入时按 `docs/design-overview.md` 重写。

### 1. 标题

RC1 的研究算法 Pronoia 需要在 RdmaHw 中实现：只用 ACK 回显的发送时间戳与 ECN 标记、交换机零改造；流启动前注入一次先验，按先验起步，之后闭环控制。原平台没有该算法，也没有把先验传到 QP 的通道。

### 2. 出错位置

ns-3 `rdma-hw.h/.cc`（`AddQueuePair`、`PostMessage`、`ReceiveAck` 的分派、新函数 `HandleAckPronoia`、`PronoiaEcnCap`）、`rdma-queue-pair.h`（每 QP 状态 `pn`）；SimAI `common.h`（TS 模式、ECN 配置传入 RdmaHw）、`entry.h`（注入流的先验）。

### 3. 出错原因

上游只有 DCQCN、HPCC、TIMELY、DCTCP、HPCC-PINT。

### 4. 出错后果

RC1 无法在 SimAI 中与基线对比。

### 5. 修改方案

- **控制律**（`HandleAckPronoia`，每批：时长 ≥ RTT₀/2 且 ≥ 3 个 ACK）：由批首、批末两个被确认包的发送时间与排队时延，算出末包排队时延 $d$（由出队 RED 曲线的反函数截断）、总到达率与容量之比 $\rho$（时延斜率 + 1）、本 QP 实测发送速率 $r$、回路时延 $T$；目标负载 $u=1-(d-D)/T$（$0<d\le D$ 时保持为 1，$D=K_{min}/C$）；新速率 $R=u\,r/\rho$，增速步（$u\ge\max(1,\rho)$）取 $\max(R_{cur},R)$ 再加 $0.001\,C$ 每 $1.5\,\text{RTT}_0$。常数只有 4 个：RTT₀/2、3 个 ACK、0.001（OSCAR），ECN 比例 EWMA 增益 1/16（DCTCP）。
- **起步**（`AddQueuePair`）：$R_0=C\cdot S/B$，$B$ = 该流所在波次流入同一接收端的总字节（含本流），由前端写入静态表 `RdmaHw::s_pnPrior[(sip, dip, sport)]`；没有条目时 $B=S$（线速）。$R_0$ 夹在 `[MIN_RATE, C]`（2026-12-17 本机审阅 F1）。`cc_mode 12` 时 ECN 映射缺网卡速率的条目、或 `L2_ACK_INTERVAL ≠ 1`，前端拒绝运行（F3）。等长 $N$ 条流时与 $C/N$ 在浮点上完全一致。
- **先验**（`entry.h`，只对注入流）：有 `COFLOW_FILE` 时按 coflow 分组（独立于 `FW_SCHED` 读取），否则按"同一接收端 + 同一起始时刻、无依赖"分组；有依赖且无 coflow 的流不写先验。集合通信 QP 不写先验（线速起步，与基线相同）。
- **持久 QP**（FIX-025）：`PostMessage` 在 QP 已发空时记录新消息时刻；若一批的首包发于该时刻之后，参考点改为批首包之前一个平均发送间隔，避免把空闲时间算进 $r$。
- **平台键**：cc_mode 12 打开 IntHeader TS 模式（同 TIMELY）；按网卡速率把 `KMIN_MAP/KMAX_MAP/PMAX_MAP` 传给属性 `PronoiaKmin/PronoiaKmax/PronoiaPmax`。排队时延 = RTT − 本对主机的基线 RTT，所以 `pronoia.conf` 配 `GLOBAL_T 0`；它**依赖 FIX-032**（平台原来读入后强制为 1，配 0 也不生效，所有 QP 用全网最大 RTT——2026-12-17 阶段 4 发现，此前 Pronoia 的全部 SimAI 结果都是在最大 RTT 下得到的）；CC_MODE 12 配 `GLOBAL_T 1` 时打印警告。线路字节 = 确认字节 + 包数 × 包头：补丁初版按 44 B（误以为 PPP 头 2 B），本 ns-3 的 `PppHeader` 是 14 B、包头共 56 B，`PRONOIA_WIRE 1` 按 56 B（阶段 4；2026-12-17 起默认 1）。
- **推敲期试验键** `PRONOIA_FAIR`（阶段 3，2026-12-17）：0（默认）= 设计的控制律；1、2 = 公平收敛候选 (b)、(c)，只供对比（Pronoia 仓库 `reports/2026-12-17-fairness.md`）。默认值下与加键之前逐流相同（`check.sh --infer` 通过）。定型时按用户的决定保留或删除。
- 配置文件 `configs/cc/pronoia.conf`（ECN 同基线）、`configs/cc/pronoia-ecn-halfbdp.conf`（$K_{min}=0.5$ BDP，$K_{max}=4K_{min}$）。

验证（2026-12-17，云端完整构建）：

| 测试 | 结果 |
| --- | --- |
| `determinism.py --compare`（修改前的参考） | DCQCN、TIMELY、HPCC 1/8 线程全部与参考相同 |
| 基线重跑（tor-n16-4m-dcqcn、ro51-n8-4m-hpcc、tor-n32-4m-timely、mb2-rr-dcqcn/timely/hpcc） | 与 `p0-s5-*` 的 summary 逐项相同 |
| Pronoia 同一配置 5 次 | fct、qlen、rate、pfc 轨迹逐字节相同 |
| 先验由 $N$ 改为 $B$ | 等长波次（Incast 全部用例）逐字节相同 |
| `rc1-pronoia-incast/train/infer` | 结果见 Pronoia 仓库 `reports/2026-12-17-final-validation.md` 第 6 节（初步，单 SEED） |

### 6. 原代码与修复后的代码

```cpp
// 原代码（rdma-hw.cc ReceiveAck）
	}else if (m_cc_mode == 10){
		HandleAckHpPint(qp, p, ch);
	}
```

```cpp
// 修复后
	}else if (m_cc_mode == 10){
		HandleAckHpPint(qp, p, ch);
	}else if (m_cc_mode == 12){
		HandleAckPronoia(qp, p, ch);
	}
// AddQueuePair：按先验起步
	}else if (m_cc_mode == 12){
		auto it = s_pnPrior.find(std::make_tuple(sip.Get(), dip.Get(), sport));
		double S = (double)size, B = (it == s_pnPrior.end() || it->second < size) ? S : (double)it->second;
		double R0 = m_bps.GetBitRate() / (B / S);
		qp->m_rate = DataRate((uint64_t)R0);
		/* 初始化 qp->pn */
	}
// HandleAckPronoia 的完整代码见 pronoia 分支（ns-3 `rdma-hw.cc` `HandleAckPronoia`，见 docs/code-map.md）
```

```cpp
// SimAI common.h
  if (cc_mode == 7 || cc_mode == 12)  // Pronoia (12) also needs the send timestamp echoed in ACKs
      if (cc_mode == 12) {  // Pronoia: ECN config of a switch port at the NIC rate (the receiver's downlink)
        rdmaHw->SetAttribute("PronoiaKmin", UintegerValue(rate2kmin[nic_rate] * 1000));
        rdmaHw->SetAttribute("PronoiaKmax", UintegerValue(rate2kmax[nic_rate] * 1000));
        rdmaHw->SetAttribute("PronoiaPmax", DoubleValue(rate2pmax[nic_rate]));
      }
```
