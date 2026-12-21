# rc1-oscar-swift：OSCAR 与 Swift 新基线的正式对比

用户 2026-12-21 决定：从审核分支 `pronoia-oscar-swift` 的构建先跑（不合并），Swift 目标时延 25 µs 和 6.25 µs 两档都跑（`swift25`、`swift6`）。代码、来源与验证见 `../oscar-swift-repro/README.md`。配置为 `simai/configs/oscar.conf`、`swift.conf`，不调参；`-e05` 在其后加 `configs/cc/ecn-halfbdp.conf`，与 rc1-t5-base 相同。输入和监视器与同场景的 rc1-t5-fix（Pronoia）、rc1-t5-base（基线）一致。

| 组 | 场景 | 次数 | 状态 |
| --- | --- | --- | --- |
| incast | TR-μ 12 例 × 3 变体 × 2 ECN × SEED 1–5 | 360 | 已批准，排在静态 C/N 对照之后 |
| trm-tor | TR-M × T-ToR × 3 × 2 × SEED 1–5 | 30 | 已批准 |
| trd-tor | TR-D × T-ToR × 3 × 2 × SEED 1–5 | 30 | 已批准（2026-12-21，两套图补齐场景） |
| trm-ro51 | TR-M × T-RO51 × 3 × 2 × SEED 1 | 6 | 已批准 |
| infer | IN-128 mb2-rr × 3 × 2 × SEED 1–5 | 30 | 已批准 |

`deploy/lib.sh` 的 `BRANCH` 可由 `PRONOIA_BRANCH` 覆盖（默认仍为 `pronoia`）；`launch.sh` 设为 `pronoia-oscar-swift`，等前一条链的 pid 文件消失后开跑。`1221-rc1-oscar-swift-smoke` 是开跑前的 4 次冒烟测试，不进结果。
