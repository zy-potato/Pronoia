# 命名规则（用户 2026-12-18）

> 新实验、新用例一律按本文命名；**旧批次与旧规格不改名**（报告、结果表、`expected.txt` 都按旧名引用），旧名的含义查第 3 节。

## 1. 实验与批次

| 对象 | 格式 | 例 |
|---|---|---|
| 实验 id（`simai/experiments/<id>/`） | `rc1-<T编号>-<目的>`，全小写；目的一个词：`prior`、`screen`、`base05`、`train`、`infer`、`incast`、`fair`、`ablate`、`verify` 等 | `rc1-t5-prior`、`rc1-t6-train` |
| 批次目录（运行器生成） | `runs/<年月>/<月日>-<实验 id>[-<tag>]` | `runs/202612/1219-rc1-t5-prior` |
| tag（`--tag`） | 只在同一实验分几批跑时用，写清区别：`s2-5`（SEED 范围）、`check-<时分秒>`（`check.sh` 自动加） | `1219-rc1-t5-prior-s2-5` |
| 运行目录 | `<批次>/<用例>/s<SEED>` | `…/trm-tor-pronoia_cp1-e05/s3` |

## 2. 用例：`<负载>-<拓扑>-<CC 或变体>[-<配置后缀>…]`

字段之间用 `-`，字段内部不用 `-`（Pronoia 变体内部用 `_`）。

| 字段 | 取值 | 含义 |
|---|---|---|
| 负载 | `trm`、`trd` | 训练 TR-M、TR-D（[workload.md](workload.md)） |
| | `inc<N>x<大小>` | TR-μ：N 个发送端各发一条流打 1 个接收端，同时开始，如 `inc8x4m`、`inc64x16m` |
| | `mb2rr`、`mb1rr`、`mb1ch` | IN-128：双微批 / 不重叠 / 不重叠 + KV 加重（缓存命中 0.563），网卡轮转 |
| | `stagger<ns>`、`join`、`join4`、`rail3`、`rtt`、`rtt4`、`rev<k>` | 长流微基准（第 3 节） |
| 拓扑 | `ro51`、`tor`、`hpn` | T-RO51_128g、T-ToR_128g（ECMP）、T-HPN_128g（[topo.md](topo.md)） |
| CC 或变体 | `dcqcn`、`timely`、`hpcc` | 三种基线（SimAI-E2E `configs/cc/<cc>.conf`，不调参） |
| | `pronoia` | Pronoia 当前默认（`PRONOIA_FAIR 29`、`PRONOIA_OWD 1`、`PRONOIA_COLL_PRIOR 0`） |
| | `pronoia_<键><值>…` | 与默认不同的配置键，按下表缩写，如 `pronoia_cp1`、`pronoia_f0_owd0` |
| 配置后缀 | （无） | 交换机 ECN = HPCC 论文配置（$K_{min}$ 1.6 MB @400G） |
| | `e05` | 交换机 ECN $K_{min}$ = 0.5 BDP（200 KB @400G），基线与 Pronoia 相同 |
| | `maxrtt` | `GLOBAL_T 1`（每个 QP 的基础 RTT 取全网最大，只用于复现 FIX-032 之前） |
| | `trace1`、`trace2` | `PRONOIA_TRACE 1/2`（插桩，只读） |
| | `ackprio` | `ACK_SWITCH_PRIO 1`（诊断） |

Pronoia 配置键缩写：`f<N>` = `PRONOIA_FAIR N`，`owd<0|1>` = `PRONOIA_OWD`，`cp<0|1|2>` = `PRONOIA_COLL_PRIOR`，`w<0|1>` = `PRONOIA_WIRE`，`tx<0|1>` = `PRONOIA_TX_TS`，`win<0-3>` = `PRONOIA_WIN`，`pr<0|1>` = `PRONOIA_PRIOR`（T5，2026-12-18）。例：`join4-tor-pronoia_win1_f30-e05`、`trm-tor-pronoia_cp2_win1_f31`、`inc64x4m-tor-pronoia_tx0`。

## 3. 现有缩写与新旧对照（旧名保留不改）

**负载与拓扑**

| 旧写法 | 含义 | 新写法 |
|---|---|---|
| `ro51-n<N>-<S>m` | T-RO51 同 rail 的 N 打 1（GPU 8, 16, … → GPU 0），每流 S MiB，S5 `incast-ro51-*` | `inc<N>x<S>m-ro51-…` |
| `tor-n<N>-<S>m` | T-ToR 跨机架 N 打 1（GPU 16… → GPU 0），S5 `incast-tor-*` | `inc<N>x<S>m-tor-…` |
| `trm-tor-ecmp`、`trd-tor-ecmp`（主环境）；`trm-tor`、`trd-tor`（T5） | TR-M / TR-D 在 T-ToR 上，静态 ECMP | `trm-tor`、`trd-tor` |
| `ideal`、`qp4`（主环境 `p0-s5-train`） | 理想 sport 分配；`QPS_PER_CONNECTION 4` + `QP_SPLIT 1` | （RC2 用，RC1 不用） |
| `mb2-rr` | IN-128 双微批（`in-mb2`）、网卡轮转（RC3 基线一） | `mb2rr-ro51` |
| `in-mb1`、`in-mb1-ch` | 不重叠；`ch` = KV 加重（`--cache-hit 0.563`） | `mb1rr-ro51`、`mb1ch-ro51` |
| `-dec`、`-pg`（S5 流目录） | 只有 Decode（`--no-kv`）；带优先级类别（`--pg dispatch=1,combine=1,kv=3`） | 不变（流目录名） |
| `stagger0`、`stagger300`、`stagger1234` | T-RO51 同 rail：GPU 8、16 → 0，各 128 MiB，第二条晚 0 / 300 / 1234 ns，一个 coflow（各 $C/2$ 起步） | `stagger0-ro51-…` |
| `join` | T-RO51：GPU 8 → 0 在 0 时刻，GPU 16 → 0 在 500 µs 加入，无先验 | `join-ro51-…` |
| `rail3` | T-RO51：GPU 8、16、24 → 0（同 rail），先验 $C/3$ | `rail3-ro51-…` |
| `rtt`、`xrail-rtt` | T-RO51：GPU 8（同 rail，4.17 µs）+ GPU 9（跨 rail，8.32 µs）→ 0；只作机制分析 | `rtt-ro51-…` |
| `tor-rtt`、`tor-rtt4` | T-ToR：机架内 + 跨机架发送端 → GPU 0（2 条 / 4 条），一个 coflow；RTT 公平的主用例 | `rtt-tor-…`、`rtt4-tor-…` |
| `tor-join4` | T-ToR：GPU 8、16、9、32 → 0 在 0 / 300 / 600 / 900 µs 加入，线速起步 | `join4-tor-…` |
| `rev<k>` | T-RO51：测量流 GPU 8 → 0，另有 k 条长流打进 GPU 8（ACK 回程排队） | `rev<k>-ro51-…` |
| `solo-*` | 空网络上的单条流（测 `pairRtt`） | `solo-<拓扑>-…` |

**CC 与 Pronoia 变体**

| 旧写法 | 含义 | 新写法 |
|---|---|---|
| `pronoia`（T4 之前的批次） | 当时的默认：最初设计的控制律 | 按当时配置写，如 `pronoia_f0_owd0` |
| `law` | 最初设计的控制律 `PRONOIA_FAIR 0`；阶段 3/4 的批次里还带当时的平台状态（`GLOBAL_T` 被强制为 1、`PRONOIA_WIRE 0`），见各 README | `pronoia_f0_owd0` |
| `b`、`c`、`d`… | 阶段 3 候选：`PRONOIA_FAIR 1`（平滑 r、ρ）、`2`（每次更新加 aC）、`3`… | `pronoia_f1`、`pronoia_f2`… |
| `k`、`l` | 阶段 4 候选 `PRONOIA_FAIR 11`、`12` | `pronoia_f11`、`pronoia_f12` |
| `m<N>`（`m22`、`m27`、`m28`、`m29`） | `PRONOIA_FAIR N`；m29 = T4 定型的控制律 | `pronoia_f<N>` |
| `t4` | m29 + `PRONOIA_OWD 1`（T4 起的默认） | `pronoia` |
| `prtt` | 每对主机自己的基础 RTT（当时的键 `PRONOIA_PAIR_RTT 1`，FIX-032 之后即 `GLOBAL_T 0`） | （现为默认） |
| `w`、`pw` | `PRONOIA_WIRE 1`；`pw` = 每对主机 RTT + WIRE 1（阶段 4 修好的两处输入） | （现为默认） |
| `c0`、`c1`、`c2`（T5） | `PRONOIA_COLL_PRIOR 0/1/2` | `pronoia`、`pronoia_cp1`、`pronoia_cp2` |
| `-e05` | 0.5 BDP ECN | 不变 |
| `-maxrtt` | `GLOBAL_T 1` | 不变 |
| `ackprio`、`owd`（`rc1-pronoia-rev` 的后缀） | `ACK_SWITCH_PRIO 1`；`PRONOIA_OWD 1` | `ackprio`；`pronoia_owd1` |

**批次 tag 与运行参数**

| 旧写法 | 含义 |
|---|---|
| `check-<时分秒>` | `deploy/check.sh` 的检查批次 |
| `premig`、`postmig` | 补丁迁到分支之前 / 之后的对照（2026-12-17） |
| `gt0`、`gt1` | `GLOBAL_T 0 / 1`（FIX-032 前后） |
| `screen`、`screen1–3` | 1 SEED 筛选 |
| `trace1–5`、`trace2test`、`tailtrace`、`t4trace` | 带 `PRONOIA_TRACE` 的诊断批次 |
| `v3`–`v8`、`solo` | `rc1-pronoia-diag` 的诊断变体、单流测 RTT |
| `cand1–3`、`m29test`、`ref2628`、`smalln`、`owdcheck` | T3 的候选筛选、参考实现对照、少流数与 OWD 检查 |
| `mb2trace`、`mb2screen`、`mb2cand2`、`mb2rev`、`mb2final`、`mb2m29` | T3 中 mb2-rr 的诊断、筛选、反向时延、终选 |
| `t4proto`、`t4formal`、`t4oldkeys`（`-mb2`、`-s3`） | T4：原型（旁路表）、正式实现、旧键复现 |
| `f4`、`l`、`m1920`、`m21`、`m22` | `rc1-pronoia-conv` 各候选的批次 |
| `verify` | 实现的验证运行（如 T5 的 `coll_prior_check.py`） |
| `--jobs N` | `run.sh` 同时跑 N 个运行（每个上限 6 GB；本机 15 GB，`--jobs 2` 时要关掉 VSCode 等大程序） |
| `--repeats N` | SEED 1…N |
| `--only a,b` | 只跑列出的用例 |
