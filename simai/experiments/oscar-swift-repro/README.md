# oscar-swift-repro：OSCAR 与 Swift 新基线的移植与逐点对照

**用途。** 用户 2026-12-20 要求把 OSCAR（NSDI'26）和 Swift（SIGCOMM'20）加成新基线，在云端复现、推到新分支待审（不开 PR、不合并）。用户同意安装 Boost，用作者原版仿真器跑官方配置，与移植版逐点对照。

## 代码在哪

| 仓库 | 分支 | 提交 | 内容 |
| --- | --- | --- | --- |
| ns-3-alibabacloud-e2e | `pronoia-oscar-swift`（从 pronoia `668fb9a` 分出） | `de8d165`、`26e6cbe` | `rdma-hw.cc/.h`、`rdma-queue-pair.h`：CC_MODE 13 OSCAR、14 Swift；Swift 目标时延可配置 |
| SimAI-Sender | `pronoia-oscar-swift`（从 pronoia `8687415` 分出） | `5686147`、`77115e9` | `common.h`：`OSCAR_AI`、`OSCAR_TAU_NS`（默认 = 论文 Table 4）和 `SWIFT_BASE_TARGET_NS`（默认 25000）三个键；ns-3 子模块指针 |
| Pronoia | `pronoia-oscar-swift` | 本目录 | `simai/configs/oscar.conf`、`swift.conf`；复现脚本与结果 |

**来源。** OSCAR 逐行移植自作者代码 github.com/NASA-NJU/OSCAR `b26a1b7`（GPL-2.0，`src/dcb/model/rocev2-oscar.cc/.h`，论文参考文献 [90]）。Swift 没有 Google 官方代码；移植自同一仓库中 OSCAR 作者评测所用的 `rocev2-swift.cc/.h`（OSCAR 论文图 10 的 Swift 即它）。两者与 SimAI 的 ns-3 都是 GPL-2.0。

**参数（不为 Pronoia 调）。**

- OSCAR：RTT 信号（作者所有仿真配置都是 `SignalType RTT`）；D_target = 1.5 RTT_base，即目标队列 0.5 倍基础 BDP；τ = 0.5 RTT_base；U_AI 0.001；U_HAI 0.01；线速起步；每窗至少 3 个 ACK。以上来自论文 Table 4 和作者配置。1 µs、0.5 µs 余量和 −0.9 下限照抄作者代码。
- Swift：用 OSCAR 作者的 Swift 配置（`fig10*/swift-25.json`）：ai 0.001 倍基础 BDP、β 0.8、max_mdf 0.5、base target 25 µs（可用 `SWIFT_BASE_TARGET_NS` 改，见下）。其余取代码默认：fs_range 4、fs_min 0.1、MinRateRatio 0.001。

**参数口径（400G 正式实验 vs 图 9b 复现）。** OSCAR 的目标队列照作者代码对所有流共用一个字节值（`TargetQueueLength`：目标时延 = 各流基础 RTT + 字节 × 8 / 线速，窗口 = 各流基础 BDP + 字节）。默认取 Table 4 的规则（0.5 倍基础 BDP）对整个网络算一次：0.5 × 线速 × 网络最大基础 RTT（SimAI 的 maxRtt），400G、T-ToR 下约 208 KB；`OSCAR_TARGET_Q_BYTES` 可设其他值。估计周期 τ 也照作者代码对所有流共用一个值（BlsDuration），默认 0.5 × 网络最大基础 RTT（Table 4 规则对整个网络取一次），`OSCAR_TAU_NS` 可设固定值（用户 2026-12-21 同意；ns-3 f676375、SimAI-Sender 13ec422）。图 9b 复现是 100G 场景，按该配置的固定值跑（`OSCAR_TAU_NS 5000`、`OSCAR_AI 0.0012`；目标队列按规则为 76 KB，配置为 75KB）。Swift 的 base target 在作者配置里是 25 µs（100G）；400G 下同样字节的排队对应 6.25 µs。独立审核建议、用户 2026-12-21 同意两档都跑，用 `SWIFT_BASE_TARGET_NS` 设置，默认 25000。

**更正（2026-12-21，ns-3 6d53d76、SimAI-Sender b15112a）。** 之前的移植让每条流的目标队列取它自己基础 BDP 的一半（目标时延 1.5 倍自身 RTT_base），这与作者代码不同：作者对所有流用同一个字节值。各流 RTT 相同时两者一样（图 9b 因此没有暴露），RTT 不同时长 RTT 的流目标更高、占走带宽。收敛批 rc1-conv 的 tor-rtt4 场景里 OSCAR 最大/最小吞吐比因此是 11.7。用户 2026-12-21 同意改为共用一个值。目标时延、窗口和发送时的窗口比三处都已改。对照（`authors-configs/rttfair/`，结果 `results/simai/2026-12-21-oscar-swift-repro/rttfair_authors.txt`）：星型 100G，两条流 RTT 12 µs、两条 24 µs，目标队列 75KB，τ 5 µs，U_AI 0.0012。作者仿真器：固定目标比值 2.37（短 RTT 流多），按流目标 32.9（长 RTT 流多）。改后的移植版：3.6，方向与作者一致。用作者输出的逐包样本重放，作者 4 条流的速率决定都能重现（各约 510–535 次中 507–527 次逐值相同）。改后 6 个核对用例和图 9b 复现（OSCAR、Swift）逐流、逐点不变。`runs/202612/1221-rc1-conv-oscar-tq` 只改了两处，作废；`1221-rc1-conv-oscar-tq2` 是目标队列共用、τ 仍按流取的结果；τ 也改为共用后重跑为 `1221-rc1-conv-oscar-tq3`，以它为准（该批二进制的启动日志里 τ 的说明文字还是旧的“0.5 x base RTT”，行为是新的；之后重编，只改了这行文字）。

**与作者代码的差别（控制律没有差别）。**

1. 发送时刻留在发送端（同 Swift §3.2 和 Pronoia），不在线上加 2 B 数据头；包头仍是 52 B，与 DCQCN 相同。
2. OSCAR 估计器里作者写死了 `m_lineRate = 100e9`，这里用网卡实际线速。在 100G 下两者相同。
3. 默认关闭的实验性三点 BLS（`ThreePointBls`）没有移植。

## 逐点对照：OSCAR 论文图 9b 微突发

场景照 `fig9b.json`：星型拓扑，100 Gb/s 链路、单段 3 µs，载荷 1000 B。host 0 → 15 一条长流，100 µs 后 host 1、2 → 15 各来 600 KB（4 倍基础 BDP）。OSCAR 用该配置自己的 RateAIRatio 0.0012 和 BlsDuration 5 µs（经 `OSCAR_AI`、`OSCAR_TAU_NS` 设置）；Swift 换成作者的 Swift 配置。作者原版仿真器用的配置在 `authors-configs/`，输出 JSON 的 sha256 在结果目录里。

```bash
# 作者仿真器（另开目录，ns-3.40 + Boost 1.83）：./ns3 configure -d release --enable-mtp ...; ./build/scratch/ns3.40-rdma-simulator <cfg>.json
simai/experiments/oscar-swift-repro/run.sh <按 pronoia-oscar-swift 编译的 SimAI-E2E> <输出目录>
python3 simai/experiments/oscar-swift-repro/compare.py --ref <作者输出目录> --port <输出目录> --out <结果目录>
python3 simai/experiments/oscar-swift-repro/replay_oscar.py <作者输出的 oscar.json>
```

**结论：移植的控制律与作者代码一致。Swift 的轨迹逐点吻合；OSCAR 在突发期吻合，约 200 µs 以后因两个仿真器的包级时序不同而分叉。**

1. **控制律一致。** `replay_oscar.py` 按读到的 OSCAR 控制律，独立重放作者仿真器记录的长流逐包样本，输出的 25 次速率变化与作者仿真器自己记录的逐个相同（`replay_oscar_authors.txt` = `authors_rate_trace.txt`；作者的速率记录共 26 条，第 1 条是 0 时刻的起始速率，不是变化）。同一重放用在移植版的逐包样本上（用一份不提交的临时逐 ACK 打点取得），199 次更新与移植版的决定差别不超过 5×10⁻⁵，即打点保留 4 位小数造成的舍入。所以移植版对同样的样本做出同样的决定。
2. **Swift（`repro_swift.png`）：** 100–300 µs 队列逐点平均差 1.41 KB。突发期队列均值 274.8 KB，作者为 275.2 KB；短流 FCT 163.9 µs，作者为 164.1 µs。
3. **OSCAR（`repro_oscar.png`）：** 突发头 50 µs 的队列峰值 306.1 KB，作者为 306.3 KB；均值 210.8 KB，作者为 207.9 KB。约 150 µs 后降到约 50 KB 的平台，两边相同。之后有分叉：50–160 µs 的队列均值 59.4 KB，作者为 66.5 KB；短流 FCT 159.1 µs，作者为 166.8 µs；突发结束后长流回到线速较慢。原因是在 SimAI 里两条短流先后结束（作者仿真器里同时结束），排空较缓，估计器测到的时延斜率不够陡，没有走梯度快速恢复，只按 U_HAI 0.01 每 5 µs 爬升。这是两个仿真器包级时序的差别，第 1 点已排除控制律差别。估计窗口的相位会改变分支：OSCAR 对它很敏感，作者仿真器里也是如此。

**不改原有算法。** 用新分支编译的二进制重跑 12-20 的 6 个核对用例（`tor-n16-4m-dcqcn`、`ro51-n8-4m-hpcc`、`tor-n32-4m-timely`、`tor-n64-4m-pronoia`、`ro51-n8-16m-pronoia-e05`、`mb2-rr-pronoia-e05`），fct.txt 排序后与 `runs/202612/1220-rc1-pronoia-*-check-062901` 逐流相同。没有跑 determinism.py。

**独立审核（2026-12-21，另一个只读会话）：** 分支可用，控制律与官方代码一致；它照官方代码另写重放脚本，61,228 个 ACK 的决定全部相同。图 9b 里 Swift 没有减窗，减窗由审核会话用 incast 补测。

**正式对比：** 用户 2026-12-21 定为从审核分支的构建先跑（不合并），排在基线补跑和静态 C/N 对照之后；每次运行的 manifest 记录分支与提交。改动 `SWIFT_BASE_TARGET_NS` 后，6 个核对用例和图 9b 复现（默认 25 µs）逐流不变。
