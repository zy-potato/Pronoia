# Pronoia 最终控制律与 SimAI 初步验证（2026-12-17）

> 本文接续 [`2026-12-16-v11-review.md`](2026-12-16-v11-review.md)。目的只是**初步确认算法逻辑是否有效、可靠**，正式实验（≥5 个 SEED、你的另一台机器）另行安排。
>
> 数字的两种来源严格分开：
> - **微模型**（`microsim/pronoia_microsim.py` + `microsim/exp_d.py`，按 SimAI Spectrum-X 400G 校准：RTT₀ 4.3 µs、MTU 4 KB、RED 800/3200 KB、$P_{max}$ 0.2）：只用来检查逻辑、做 D1–D6 的取舍，**不是实验结论**；
> - **SimAI**（你的 SimAI-Sender e2e-main `d855c03` + ns-3 `2d84199` + 本文的补丁，SimAI-E2E 的拓扑与负载）：Pronoia 每个配置 1 个 SEED（Incast 2 个），基线为你 S5 批次的 5 个 SEED 均值（推理的逐 coflow 数据为本次重跑的 SEED 1）。**仍是初步结果**。

>
> **更正（阶段 4，2026-12-17）**：本文的全部 SimAI 结果都是在平台强制 `GLOBAL_T 1`（所有 QP 的基线 RTT = 全网最大）下得到的；T-ToR 的跨机架流不受影响（其 `pairRtt` 就是最大值），T-RO51 同 rail 流与推理流受影响。修正（SimAI FIX-032）后的复核见 `reports/2026-12-17-stage4.md` 第 7 节。
---

## 1. 结论摘要

1. **D1–D6 已全部定下**（第 2 节），最终控制律只有 **4 个常数，全部有文献出处**：$W=\text{RTT}_0/2$、批内至少 3 个 ACK、$a=0.001$（OSCAR）；$g=1/16$（DCTCP）。其余全部来自拓扑与交换机配置（$C$、$\text{RTT}_0$、$K_{min}$、$K_{max}$、$P_{max}$）和先验。相对 v11 又删掉了 $\eta$、$N_{prior}$ 进入 AI、独立的空队列探测分支、最小二乘。
2. **算法一句话**：每批 ACK 测出"末包排队时延 $d$（由 ECN 证实上界）"和"总到达率 / 容量 $\rho$"，把总到达率设为 $u\cdot C$，其中 $u=1-(d-D)/T$ 把队列在一个回路 $T$ 内拉回目标 $D=K_{min}/C$；每条流取 $R=u\,r/\rho$（按自己实测速率等比例缩放），增速步再加一个公共的 $aC$。先验只决定起点：$R_0=C\cdot S/B$（$B$ 为同一波次流入该接收端的总字节，$N$ 条等长流时即 $C/N$）。
3. **SimAI 结果（初步）**：
   - **Incast**（12 组，2–64 打 1，4/16 MB）：CCT/理想 **1.011–1.020**，峰值队列 0.6–5.1 MB，**0 次 PFC**；DCQCN 1.06–1.78、TIMELY 1.01–1.36（多数场景有 PFC，最多 1.5 万次）、HPCC 1.065–1.165。
   - **训练**（MoE/Dense，ECMP）：trm-tor-ecmp 训练窗口 **184–186 ms**，DCQCN 230.7、TIMELY 214.9、HPCC 203.3；trd-tor-ecmp 与 DCQCN/HPCC 持平（180 ms 级），TIMELY 205；trm-ro51 与 TIMELY 持平、优于 HPCC。
   - **推理**（PD 分离，mb2）：KV 传输减速比 **1.18**（基线 1.50–1.71），0 次 PFC；TPOT 五种 CC 相同。All-to-All 是短板：修正起步后 dispatch coflow 与 DCQCN/TIMELY 相当、落后 HPCC；combine 落后三个基线（第 6.3 节）。
4. **SimAI 暴露了两个问题，均已定位并给出无新参数的修正**：
   - **训练中的 PFC**：目标队列 $=K_{min}$，而 HPCC 论文的 400G 配置 $K_{min}=1.6$ MB，ECMP 碰撞时多个入端口各自的常驻队列越过动态 PFC 阈值（trm-tor-ecmp 2.9 万次）。把交换机 ECN 设为 $K_{min}=0.5\,\text{BDP}$（OSCAR 的 $D_{target}=1.5\,\text{RTT}_{base}$ 推出）后 PFC 降到 0–9 次，训练时间变化 <1%。
   - **MoE dispatch 的 coflow 尾部**：同一接收端的 dispatch 流大小相差 6 倍，等分的 $C/N$ 让最大的流比理想慢 2.45 倍，而整个 coflow 只有约 4 个 RTT，闭环来不及纠正。改为按字节占比起步（Varys 的 MADD），等长时与 $C/N$ 完全相同。
5. **需要你决定的**：第 8 节（ECN 配置是否作为部署前提、对基线是否同样调整；开题"不低于按 N 设定的最小速率"的表述；先验从 $N$ 推广到 $B$ 的写法）。

---

## 2. D1–D6 的决定

所有取舍实验都在校准后的微模型里做（`results-2026-12-17-decisions.txt`），场景对应 AI 负载：T1 MoE All-to-All（16/128 打 1）、T2 ECMP 碰撞（k 条流挤到一条上行）、T3 PD 推理（KV 大流 + decode 小流）、T4 先验低估、T5 两个集合通信交叉、T7 小消息波次、T8 后加入流。

| # | 问题 | 决定 | 关键数据（微模型） | 理由 |
|---|---|---|---|---|
| E0 | 批内估计 | **两点法**（批首、批末两个样本）替代最小二乘 | 9 个场景 CCT 差 ≤1%（T5 反而两点更好：峰值 752 vs 1230 KB） | 少 5 个状态量，物理含义直接 |
| D1 | AI 形式 | **公共 $a=0.001$**（OSCAR $U_{AI}$），删除 $\eta$ 与先验缩放 | T3 decode 平均时延 13.3 vs 16.0 µs；加入流 Jain 0.937 vs 0.921；其余持平 | 先验缩放的 AI 让不同集合通信按先验分份额，而 RC1 需要每流公平；且多一个 $\eta$ |
| D2 | 目标队列 | **$D=K_{min}/C$**，不单设 $d_t$ | 单设 0.5 BDP 目标：反向时延 10 µs 时 ECMP 场景 CCT 1.83×（棘轮）；$K_{min}$ 目标 1.01× | 目标低于 ECN 能证实的下沿时，反向时延无法与前向队列区分 |
| D2b | 交换机 $K_{min}$ 本身 | 由运营商配置；**训练/推理网络建议 0.5 BDP**（见 6.2） | 800→200 KB：decode 时延 12.8→7.6 µs，但反向时延下 CCT 1.01→1.24 | 时延与鲁棒性的取舍在交换机配置里，不在算法里 |
| D3 | 高估（ECMP）的通过标准 | **排空时间 ≤ $(Q_{peak}-K_{min})/C+3(\text{RTT}_0+K_{min}/C)$** | k=4/8/16：实测比物理下界多 12–15 RTT₀ ≈ 3 个回路时间常数；CCT 1.00–1.01 | 原"8× 高估 x RTT 内恢复"在物理上不可达；3 个时间常数是一阶系统 95% 收敛 |
| D4 | 开题的"不低于 $C/N$ 下界" | **删除** | 有下界时 ECMP 峰值 12.3 / 28.7 MB，无下界 1.65 / 2.96 MB | 先验高估（ECMP 碰撞）时下界让闭环无法纠正 |
| D5 | 起步速率 | **按字节占比 $C\,S/B$**（$B$ = 同一波次流入该接收端的总字节；等长即 $C/N$） | 微模型中 A（$C/N$）≈ C（包络式），B（$\eta C/N$）更差；SimAI 推理中 dispatch coflow 均值 75.6 → **47.6 µs**，包络式与发送端字节均无进一步改善（6.3、7） | 第 3.6 节：波次理想完成时间 $B/C$ 的唯一同时完成分配（Varys MADD） |
| D6 | 空队列探测幅度 | **不单设**：同一公式 $u=1-(d-D)/T$ 在 $d\approx0$ 时即为 $1+K_{min}/(CT)$ | 与 $K_{max}$ 探测相比 CCT 差 <1.5% | 少一个分支、少一个常数 |

---

## 3. 最终控制律

### 3.1 思想

一条流要回答的只有一个问题："整个瓶颈下一阶段应该承接多少流量？"答案是 $u\cdot C$：队列在目标以上就少于 $C$，以下就多于 $C$，按一个回路把偏差消掉。每条流只需按自己实测速率在总到达率中的比例去缩放，就自然得到总到达率 $u\cdot C$，**不需要知道 $N$**。先验只用于第一个 RTT（那时还没有任何测量）。

### 3.2 符号（全部来自拓扑、交换机配置或测量）

| 符号 | 含义 | 来源 |
|---|---|---|
| $C$ | 瓶颈（接收端网卡）速率 | 拓扑 |
| $\text{RTT}_0$ | 该主机对的基线 RTT（含一个 MTU 串行化；SimAI `GLOBAL_T 0` 的 `m_baseRtt`。**更正（阶段 4）**：本报告的 SimAI 结果运行时平台强制 `GLOBAL_T 1`，实际用的是全网最大 RTT，见 SimAI FIX-032 与 `reports/2026-12-17-stage4.md`） | 拓扑 |
| $K_{min},K_{max},P_{max}$ | 交换机 RED/ECN 配置；$D=K_{min}/C$ 为目标排队时延 | 交换机配置 |
| $S$；$B$ | 本流字节数；同一波次流入该接收端的总字节（$N$ 条等长流时 $B=NS$） | 先验（流启动前一次） |
| $x_1,y_1$；$x_2,y_2$ | 批内第一个、最后一个被确认包的发送时间与排队时延 $\max(0,\text{RTT}-\text{RTT}_0)$ | 测量 |
| $b_0$ | 上一批最后一个包的发送时间 | 状态 |
| $f$ | 本批 ACK 中 ECN 回显的比例 | 测量 |

### 3.3 常数（4 个，全部有出处）

| 常数 | 值 | 出处 |
|---|---|---|
| $W$（批的最短时长） | $\text{RTT}_0/2$ | OSCAR Table 4：$\tau=0.5\,\text{RTT}_{base}$ |
| 批的最少 ACK 数 | 3 | OSCAR Alg. 1：不足 3 个 ACK 不计算 |
| $a$（加性增量，占 $C$ 的比例） | 0.001 | OSCAR $U_{AI}=0.001$ |
| $g$（ECN 比例的 EWMA 增益） | 1/16 | DCTCP Eq.(1) 的 $g$；DCQCN 同 |

被删除的（相对 v8 / v11）：$d_t$ 系数 0.6、$T_d$、$U_{AI}$ 常数、$\beta_e$、$p_0$、$u$ 与 $u_{tx}$ 的上下限、空管三常数、紧急降速两常数、AI 门限 1.02、$0.25\hat p$；v11 的 $\eta$、$N_{prior}$ 进 AI、$K_{max}$ 探测分支、最小二乘。

### 3.4 方程（每批：时长 ≥ $W$ 且 ≥ 3 个 ACK）

**① 测量**
$$\hat p\leftarrow\hat p+g\,(f-\hat p),\qquad p=\begin{cases}1,&f\ge P_{max}\\ \max(f,\hat p),&\text{否则}\end{cases},\qquad \bar d=\begin{cases}\infty,&p\ge P_{max}\\ D+\dfrac{p}{P_{max}}\Big(\dfrac{K_{max}}{C}-D\Big),&\text{否则}\end{cases}$$
$$d=\min(y_2,\bar d),\qquad r=\frac{\text{本批字节}}{x_2-b_0},\qquad \rho=\max\!\Big(\frac{r}{C},\ 1+\frac{d-y_1}{x_2-x_1}\Big)\ \ (\text{若 }y_1\text{ 或 }y_2>\bar d\text{，括号内第二项取 }1),\qquad T=t_{now}-b_0$$

- $\bar d$：出队 RED 曲线的反函数，ECN 标记能证实的最大前向排队时延。反向路径的时延不会带来标记，因此被截掉。
- $\rho$：排队时延的斜率 $+1$ = 总到达率 / $C$；自己发得比 $C$ 还快时至少是 $r/C$。

**② 目标负载**
$$u=\begin{cases}1,&\text{一个包} < d\le D\quad(\text{链路已满、队列未超目标：保持})\\[2pt] 1-\dfrac{d-D}{T},&\text{否则}\quad(d>D\text{ 排空；}d\approx0\text{ 时为 }1+K_{min}/(CT)\text{，即探测})\end{cases}$$

**③ 速率**
$$R=\frac{u\,r}{\rho};\qquad\text{若 }u\ge\max(1,\rho):\ R\leftarrow\max(R_{cur},R)+a\,C\cdot\frac{\min(t_{now}-t_{upd},\,T)}{\text{RTT}_0+W};\qquad R\leftarrow\text{clip}(R,R_{min},C)$$

**④ 起步**（流启动时一次）
$$R_0=\frac{C\,S}{B}\qquad(\text{等长 }N\text{ 条流时 }=C/N)$$

### 3.5 伪代码（与 SimAI `RdmaHw::HandleAckPronoia` 一一对应）

```text
on flow start:   R = C * S / B;  b0 = now - 1 packet at R;  t_upd = now
on ACK (send time x, delay y, ECN e):
    if batch empty: x1, y1, a1 = x, y, now
    x2, y2 = x, y;  n += 1;  ne += e;  bytes += acked bytes
    if now - a1 < W or n < 3: return
    # 1. measure
    cap = ecn_cap(ne / n)                      # inverse RED curve, g = 1/16
    d   = min(y2, cap)
    r   = bytes / (x2 - b0)
    rho = 1 if (y1 > cap or y2 > cap) else 1 + (d - y1) / (x2 - x1)
    rho = max(rho, r / C);   T = now - b0
    # 2. target load
    u = 1 if (one packet < d <= D) else 1 - (d - D) / T
    # 3. rate
    R_new = u * r / rho
    if u >= max(1, rho): R_new = max(R, R_new) + a * C * min(now - t_upd, T) / (RTT0 + W)
    R = clip(R_new, R_min, C);  t_upd = now;  b0 = x2;  reset batch
```

每 QP 状态 13 个标量（`rdma-queue-pair.h` 的 `pn`）。持久 QP（FIX-025）上新消息在 QP 已发空后到来时，本批的参考点改为批首包之前一个平均发送间隔（否则空闲时间会被算进 $r$ 的分母），见 5.2 节。

### 3.6 为什么稳定、为什么公平（要点；完整推导见 v11 复核 §4）

- **稳定**：所有流都执行 $R_i=u\,r_i/\rho$，而 $\sum r_i=\rho C$，所以下一阶段总到达率就是 $uC$，与当前到达率无关（速率环没有积分器）。只剩排队积分器加反馈时延：$\dot e=-e(t-\Delta)/T$，$e=d-D$。$\Delta$ 是"被测包入队"到"新速率的包入队"的时间，而 $T=t_{now}-b_0\ge\Delta$，故 $\Delta/T\le1<\pi/2$，对任意 RTT、队列深度、扇入都稳定（时滞积分器的标准判据）。
- **公平**：降速步各流乘同一个因子 $u/\rho$（保持比例），增速步各流加同一个 $aC$（缩小差距），即 Chiu–Jain 的 AIMD，收敛到等分。
- **目标取 $K_{min}/C$**：低于 $K_{min}$ 没有标记，时延在这一段无法与反向时延区分；目标正好在 ECN 能证实的下沿，未被证实的时延被截到 $D$，落在保持区上沿，不会棘轮下降（D2 的反例）。
- **起步取 $C\,S/B$**：一个波次的 $B$ 字节至少需要 $B/C$ 才能流进接收端；每条流按 $S/B$ 分得容量时所有流恰好在 $B/C$ 同时结束，这就是该波次的理想完成时间，也是 Varys MADD（最小分配、同时完成）的规则。等长时退化为 $C/N$，首个 RTT 的总到达率恰为 $C$、不产生队列。

---

## 4. 微模型中的最终版本

`microsim/pronoia_microsim.py` 的 `Pronoia` 类（名字 `pronoia`）即上面的控制律；`CtlPronoiaAblation`（`pronoia_abl`）可逐项切换 E0/D1–D6 的变体，用于复现第 2 节。v1_1/v8/v10/v11 的旧结果仍可逐字节复现。复现命令：`cd microsim && python3 exp_d.py {E0|D1|D1b|D1j|D2|D2b|D3|D4|D5|D6}`。参考实现 `src/reference/pronoia.py` 与该类的对照：`python3 microsim/check_reference.py`（结果见 `results/microsim/check-reference.txt`；两者只在 RTT₀ 是否含一个 MTU 串行化上有约定差别，CCT 相差 ≤1%，T1-moe128 为 1.01 vs 1.06）。

微模型的已知简化：单瓶颈 + 一跳上行；ACK 每包、不合并；PFC 为单阈值；反向时延只注入固定值。所以它适合做"哪种设计逻辑上对"的比较，不适合给最终数字。

---

## 5. SimAI 实现

### 5.1 改动的文件

| 仓库 | 文件 | 内容 |
|---|---|---|
| ns-3-alibabacloud-e2e | `rdma-queue-pair.h` | 每 QP 的 `pn` 状态（13 个标量） |
| | `rdma-hw.h/.cc` | `CC_MODE 12`；属性 `PronoiaKmin/Kmax/Pmax/PronoiaStart`；`AddQueuePair` 中按先验起步；`PostMessage` 记录持久 QP 的新消息时刻；`ReceiveAck` 分派到 `HandleAckPronoia`；静态表 `s_pnPrior` |
| SimAI-Sender | `network_frontend/ns3/common.h` | cc_mode 12 打开 IntHeader TS 模式（与 TIMELY 相同）；把接收端网卡速率对应的 `KMIN_MAP/KMAX_MAP/PMAX_MAP` 传给 RdmaHw；配置键 `PRONOIA_START` |
| | `network_frontend/ns3/entry.h` | 注入流的先验 $B$：同一 coflow（有 `COFLOW_FILE` 时）或同一起始时刻（无依赖的流）流入同一接收端的字节和 |
| 本仓库 | `simai/configs/pronoia.conf`、`pronoia-ecn-halfbdp.conf` | 选择算法与平台键；后者把 ECN 设为 0.5 BDP |
| | `simai/experiments/rc1-pronoia-{incast,train,infer}/` | 本次验证的实验（由 `deploy/run.sh` 以 `--spec` 交给 SimAI-E2E 的运行器） |
| | `simai/analysis/rc1_pronoia.py` | 用 S5 的指标定义（`s5.run_metrics`）出结果，加 Incast 的 makespan/理想、推理的逐 coflow 完成时间 |

补丁在 `src/simai/patches/`，在干净的 `2d84199` / `d855c03` 上 `git apply --check` 通过。部署时只打到工作区、不提交（`deploy/deploy.sh`，见 `docs/deploy.md`）。若以后决定并入 SimAI，SimAI-E2E 中 `docs/simai-fixes.md` 的登记草稿见 `src/simai/FIX-032-draft.md`。

### 5.2 实现中发现并处理的问题

| 问题 | 处理 |
|---|---|
| 时间戳回显只对 cc_mode 7 打开，其他模式 `GetTs` 断言 | `common.h` 中 cc_mode 12 一并设 TS 模式 |
| 数据包头是 PPP（2 B），不是以太网（14 B） | 线路字节 = 确认字节 + 包数 ×（`GetStaticWholeHeaderSize()` − 12） |
| 持久 QP（FIX-025）：QP 发空后再来新消息，空闲时间被算进 $r$ 的分母，误判为"发得慢" | `PostMessage` 记录 $t_{post}$；若本批第一个包发于 $t_{post}$ 之后，参考点取批首包之前一个平均发送间隔。最初按"间隔大于两倍"判断的写法在升速后误触发，已换成按语义判断；改后 Incast 与第一版逐字节相同 |
| 先验：只按"同一接收端 + 同一起始时刻"分组时，推理 DAG 中的流 $N\approx19{,}000$ | 有 `COFLOW_FILE` 时按 coflow 分组（独立于 `FW_SCHED` 读取）：dispatch/combine $N\approx58$，KV $N=1$ |

### 5.3 平台一致性检查

- 三个基线（tor-n16-4m-dcqcn、ro51-n8-4m-hpcc、tor-n32-4m-timely）以及推理 mb2-rr 的三个基线在本次构建上重跑，**与你 S5 批次的 summary 逐项相同**（end_ns、PFC、CNP、峰值队列）。补丁不改变 cc_mode ≠ 12 的任何路径。
- 同一 Pronoia 配置跑 5 次，所有轨迹（fct、qlen、rate、pfc）逐字节相同。曾有一次 `meta.csv` 的 end_ns 与 summary 不一致（1365923 vs 1365507），追查到只是该文件的记录口径，轨迹本身一致，属于平台报告的小问题，不是不确定性。
- 先验从 $N$ 改为 $B$ 后：等长波次（全部 Incast，HPCC 与 0.5 BDP 两种 ECN）与改动前逐字节相同（`fct.txt` 排序后比较；多线程下行序不同），因为 $C/(NS/S)$ 与 $C/N$ 在浮点上完全一致。
- 最终构建上 `SimAI-exp/tests/regress/determinism.py --compare determinism-ref.txt`：**DCQCN、TIMELY、HPCC 全部 PASS**（1/8 线程、与你保存的参考哈希相同）。云端没有 systemd，用一个只设 `ulimit -v 6G` 的 `systemd-run` 替身跑；在你的机器上原样运行即可。

---

## 6. SimAI 验证结果

拓扑与负载均为 SimAI-E2E S5 的现成输入（400G Spectrum-X 级配置；T-RO51 为 128 GPU 轨道优化，T-ToR 为 ToR/Spine ECMP）。基线参数为 HPCC 论文参数、未调。

### 6.1 Incast（`rc1-pronoia-incast`）

指标：makespan / 理想（理想 = 单流 FCT + 其余字节按线速），峰值出口队列（最大值），PFC 暂停次数（最大值）。Pronoia 每组 2–4 次运行（结果确定），基线 5 个 SEED。"Pronoia-0.5BDP"为同一算法、交换机 ECN 设为 $K_{min}=0.5$ BDP（400G 为 200 KB）。

| 场景 | Pronoia | Pronoia-0.5BDP | DCQCN | TIMELY | HPCC |
|---|---|---|---|---|---|
| ro51 4 打 1，4 MB | **1.011** / 2.56 MB / 0 | 1.021 / 0.88 / 0 | 1.784 / 4.46 / 0 | 1.011 / 12.65 / 4 | 1.165 / 1.11 / 0 |
| ro51 4 打 1，16 MB | **1.011** / 2.56 / 0 | 1.013 / 0.88 / 0 | 1.429 / 4.46 / 0 | 1.269 / 12.65 / 5 | 1.102 / 1.11 / 0 |
| ro51 8 打 1，4 MB | 1.014 / 3.86 / 0 | 1.029 / 0.83 / 0 | 1.730 / 8.48 / 0 | **1.013** / 19.29 / 104 | 1.121 / 2.36 / 0 |
| ro51 8 打 1，16 MB | **1.013** / 3.86 / 0 | **1.013** / 0.83 / 0 | 1.357 / 8.48 / 0 | 1.261 / 19.29 / 115 | 1.090 / 2.36 / 0 |
| ro51 15 打 1，4 MB | **1.015** / 5.06 / 0 | 1.029 / 0.87 / 0 | 1.433 / 22.47 / 55 | 1.342 / 25.68 / 28 | 1.113 / 4.73 / 0 |
| ro51 15 打 1，16 MB | **1.014** / 5.06 / 0 | **1.014** / 0.87 / 0 | 1.278 / 22.47 / 55 | 1.355 / 25.68 / 28 | 1.084 / 4.73 / 0 |
| tor 16 打 1，4 MB | **1.020** / 0.57 / 0 | 1.036 / 0.54 / 0 | 1.318 / 18.05 / 172 | 1.202 / 21.58 / 558 | 1.129 / 5.61 / 0 |
| tor 16 打 1，16 MB | **1.015** / 2.08 / 0 | 1.019 / 0.54 / 0 | 1.278 / 18.18 / 413 | 1.316 / 21.58 / 592 | 1.087 / 5.61 / 0 |
| tor 32 打 1，4 MB | **1.018** / 2.67 / 0 | 1.029 / 0.91 / 0 | 1.126 / 24.91 / 799 | 1.086 / 25.70 / 1437 | 1.090 / 12.08 / 0 |
| tor 32 打 1，16 MB | **1.015** / 2.67 / 0 | 1.019 / 0.91 / 0 | 1.267 / 24.91 / 1954 | 1.178 / 25.70 / 4336 | 1.077 / 12.08 / 0 |
| tor 64 打 1，4 MB | **1.017** / 4.58 / 0 | 1.024 / 1.12 / 0 | 1.064 / 26.94 / 2432 | 1.036 / 26.34 / 3805 | 1.071 / 23.37 / 32 |
| tor 64 打 1，16 MB | **1.015** / 4.58 / 0 | 1.016 / 1.12 / 0 | 1.146 / 26.94 / 8840 | 1.069 / 26.34 / 15495 | 1.065 / 23.37 / 32 |

（格式：makespan/理想 / 峰值队列 MB / PFC 次数）

读法：先验 $C/N$ 让首个 RTT 不形成队列，闭环把队列稳定在 $K_{min}$ 附近，所以 12 组全部在理想的 1–2% 以内、无 PFC。峰值队列 2.6–5.1 MB 来自 ro51 上行的 ECMP 汇聚与 $K_{min}=1.6$ MB 的常驻目标；改成 0.5 BDP 后降到 0.5–1.1 MB，代价是 CCT 多 0–1.6%。

### 6.2 训练（`rc1-pronoia-train`）

窗口 = 训练结束时刻；未掩盖通信 = 各集合通信未被计算掩盖部分之和（S5 定义）。集合通信 QP 不带先验（线速起步，与基线一致），所以**训练只检验闭环**。

| 场景 | 指标 | Pronoia | Pronoia-0.5BDP | DCQCN | TIMELY | HPCC |
|---|---|---|---|---|---|---|
| trm-tor-ecmp（MoE，ECMP） | 窗口 ms | **184.33** | 185.77 | 230.69 | 214.86 | 203.25 |
| | 未掩盖通信 ms | **93.7** | 97.6 | 128.0 | 112.0 | 107.9 |
| | PFC 次数 | 29,407 | **9** | 240,347 | 41,419 | 0 |
| | 峰值队列 MB | 7.59 | 1.74 | 13.08 | 9.24 | 1.12 |
| trd-tor-ecmp（Dense，ECMP） | 窗口 ms | 180.41 | 180.12 | **179.81** | 205.12 | 181.43 |
| | 未掩盖通信 ms | 82.7 | 103.8 | 93.3 | 118.8 | **81.5** |
| | PFC 次数 | 5,062 | **0** | 9 | 122 | **0** |
| | 峰值队列 MB | 2.83 | 1.42 | 3.82 | 8.85 | 0.75 |
| trm-ro51（MoE，轨道优化） | 窗口 ms | **119.63** | — | **119.56** | **119.63** | 123.64 |
| | PFC 次数 | 0 | — | 0 | 0 | 0 |

读法：
- **trm-tor-ecmp** 是唯一网络真正成为瓶颈的训练场景：Pronoia 窗口比最好的基线（HPCC）短 9.3%，比 DCQCN 短 20%。
- **PFC 来源已定位**：trd-tor-ecmp 的 5,062 次全部是 spine 163 → leaf 146。ECMP 碰撞时多个入端口各自保持 $K_{min}=1.6$ MB 的常驻队列，越过了按入端口的动态 PFC 阈值。把 $K_{min}$ 设为 0.5 BDP 后两个 ECMP 场景的 PFC 降到 0 和 9 次，窗口变化 −0.2% / +0.8%。
- trd-tor-ecmp 0.5BDP 的"未掩盖通信"增加了 21 ms 但窗口反而略短，说明通信与计算的重叠方式变了、关键路径没变；正式实验时需要看逐集合通信的分解再下结论。
- trm-ro51 上没有拥塞，Pronoia 与 DCQCN/TIMELY 相同（都以线速发送），HPCC 因 $\eta=0.95$ 留 5% 余量而慢 3.4%。

### 6.3 推理（`rc1-pronoia-infer`，PD 分离，mb2，轮转）

全部为 SEED 1（基线是 `p0-s5-infer` SEED 1 的重跑，summary 与你的批次逐项相同）。coflow = 一个 All-to-All 步（层 × 微批）或一次 KV 传输；coflow 减速比的分母 = 最忙网卡的字节按线速。

| 指标 | Pronoia | Pronoia-0.5BDP | DCQCN | TIMELY | HPCC |
|---|---|---|---|---|---|
| TPOT 均值 / P99（ms） | 47.617 / 47.626 | 47.617 / 47.630 | 47.618 / 47.623 | 47.618 / 47.624 | 47.618 / 47.624 |
| KV 减速比 均值 / P99 | **1.18 / 1.22** | 1.21 / 1.27 | 1.50 / 2.16 | 1.71 / 2.57 | 1.68 / 2.76 |
| dispatch coflow 均值 / P99（µs） | 47.6 / 83.9 | 43.2 / 56.8 | 45.2 / 95.6 | 41.3 / 88.7 | **37.2 / 42.4** |
| combine coflow 均值 / P99（µs） | 81.5 / 122.3 | 82.1 / 112.0 | 72.5 / 125.6 | 70.7 / 129.1 | **58.7 / 63.9** |
| PFC / 峰值队列 | 0 / 2.77 MB | 0 / 1.28 MB | 0 / 2.95 MB | 0 / 4.29 MB | 0 / 0.73 MB |

读法：
- **KV 传输**（大流）明显最好；**TPOT 五者相同**，即在这个负载里 decode 关键路径不受网络影响，All-to-All 的差距没有传到端到端指标上。
- **起步先验在推理里起作用**。最初的 $C/N$ 起步下 dispatch coflow 为 75.6 µs（最差），原因见第 1 节第 4 条。改为 $C\,S/B$ 后为 47.6 µs，0.5 BDP 时 43.2 µs（P99 56.8，只比 HPCC 差，好于 DCQCN/TIMELY）。
- **combine 仍落后**（均值比 HPCC 多 23 µs）。已排除"流起步不同时"（同一接收端的流起始时刻完全相同）和"发送端是瓶颈"（按两端较忙一端取 $B$ 只改善到 78.7 µs）。目前的解释是公平性取舍：HPCC 的 $\eta=0.95$ 余量和逐跳利用率控制让长流（KV）让出更多带宽（KV 减速比 1.68 vs 1.18），All-to-All 小流因此更快；Pronoia 在共享链路上对每流公平。这是假设，正式实验中需要按"与 KV 共享链路 / 不共享"拆分 combine 来验证。
- 按 S5 的逐流 FCT 减速比（目的端无 KV），Pronoia 的 dispatch/combine 均值高于基线（4.8 / 7.7 vs 三个基线均为 3.0 / 4.4）。这是按字节占比起步的预期结果：小流被故意放慢，和同一波次的大流同时结束。All-to-All 的语义是"最后一条流到达才能继续"，所以本文用 coflow 完成时间作为主指标；两种口径都应在论文中报告。

---

## 7. 局限与风险

1. **SEED 数**：Pronoia 每个训练/推理配置只有 1 个 SEED。运行本身是确定的，但不同 SEED 的到达抖动不同，正式实验必须按规则跑 ≥5 个。
2. **训练未检验先验**：SimAI 的集合通信 QP 由 SimCCL 创建，前端拿不到"该接收端在这一步有多少字节"，所以训练用例全部线速起步。要检验模块一在训练中的作用（尤其 MoE 训练的 All-to-All），需要把 SimCCL 每步的流量矩阵传到 `s_pnPrior`，这是正式实验前最大的一项实现工作。
3. **ECN 配置与基线的公平性**：0.5 BDP 的结果改了交换机配置，而基线仍用 HPCC 论文的配置。可以有两种写法：把 ECN 配置当作 Pronoia 的部署前提（目标队列 = $K_{min}$，算法本身没有队列参数），或者让基线也在 0.5 BDP 下跑一遍。后者更不易被质疑，但 DCQCN 在小 $K_{min}$ 下会更早降速，需要你定（第 8 节 Q1）。
4. **反向时延下的鲁棒性**：微模型中 $K_{min}$ 从 800 KB 降到 200 KB 时，反向时延 10 µs 的 ECMP 场景 CCT 从 1.01 变为 1.24（D2b）。SimAI 里 ACK 是高优先级（`ACK_HIGH_PRIO 1`），反向时延小，所以没有暴露；正式实验应加一组 `ACK_HIGH_PRIO 0` 的对照。
5. **All-to-All 与 HPCC 的差距**（6.3）：原因尚未确认。
6. **持久 QP 上的新消息**：QP 还有未确认数据时新消息直接追加，不重新起步（沿用当前闭环速率）。这对推理注入流几乎不发生，对 SimCCL 的集合通信（FIX-025 持久 QP）是正常情况。
7. **微模型的简化**：单瓶颈、每包 ACK、单阈值 PFC、固定反向时延，只用于逻辑比较。
8. **平台小问题**：`meta.csv` 的 end_ns 偶有一次与 summary 不一致（只发生在该文件，轨迹一致）。建议登记到 SimAI-E2E 的 `docs/simai-fixes.md`"待处理问题"。

---

## 8. 需要你决定的问题

**Q1 交换机 ECN 配置**
- A. 把 $K_{min}=0.5$ BDP（OSCAR $D_{target}=1.5\,\text{RTT}_{base}$）写成 Pronoia 的部署配置，基线保持 HPCC 论文配置。
- B. 正式实验中基线在两种 ECN 配置下各跑一遍，各取较好者。**（建议：审稿时最稳）**
- C. 全部用 HPCC 论文配置，接受 ECMP 训练中的 PFC。

**Q2 开题报告研究内容一的两处表述**
- "速率不低于按 N 设定的最小速率"：建议删除（D4）。
- 先验从"$N$"推广为"流入接收端的字节 $B$"：等长时就是 $N$；MoE 的 dispatch 在发送前本来就要交换每个专家的 token 数（如 DeepEP 的 notify 步骤），所以 $B$ 在流启动前可得。建议写成"先验 $(N, C, S, \tau, id_{op})$，其中 $N\cdot S$ 在流大小不等时取实际字节和 $B$"。

**Q3 正式实验前是否先打通 SimCCL → 先验通道**（第 7 节第 2 条）。不打通，训练部分只能论证闭环；打通后才能展示模块一在 MoE 训练中的效果。

**Q4 combine 的差距是否需要在算法层面处理**。若 Q3 后正式实验仍显示差距，可选方向是部署层面的优先级（FIX-029 的 pg，把 All-to-All 放在高于 KV 的队列），不改控制律。

---

## 9. 文件位置

本报告与全部验证材料都在 Pronoia 仓库，不进入 SimAI-E2E、SimAI-Sender、ns-3 任何一个仓库：

| 路径 | 内容 |
|---|---|
| `reports/2026-12-17-final-validation.md` | 本文 |
| `microsim/pronoia_microsim.py`、`microsim/exp_d.py` | 微模型与 D1–D6 取舍实验 |
| `results/microsim/results-2026-12-17-decisions.txt` | D1–D6 取舍结果 |
| `results/simai/2026-12-17-simai.txt` | SimAI 结果（本文第 6 节的全部数字） |
| `src/simai/patches/` | SimAI 实现（ns-3 基于 `2d84199`，SimAI-Sender 基于 `d855c03`） |
| `simai/` | 配置、实验规格、分析脚本 |
| `deploy/` | 部署、检查、运行、撤销脚本 |

在你的机器上部署、检查、复现与正式实验的步骤见 [`docs/deploy.md`](../docs/deploy.md)。
