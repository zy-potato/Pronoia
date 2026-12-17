# rc1-pronoia-fair4

Stage 4 (fair convergence, `reports/2026-12-17-stage4.md`). Three variants, all selected by config keys of the patch
(defaults 0 = Pronoia as first deployed):

| variant | per-pair RTT (ran as `PRONOIA_PAIR_RTT`; now `GLOBAL_T 0`, SimAI FIX-032) | `PRONOIA_WIRE` | `PRONOIA_FAIR` | meaning |
|---|---|---|---|---|
| `law` | 0 | 0 | 0 | as deployed: every QP's base RTT is the network's max (the platform forces `GLOBAL_T 1`), 44-byte header in r |
| `pw` | 1 | 1 | 0 | the two input defects fixed: per-pair base RTT, 56-byte header |
| `k` | 1 | 1 | 11 | `pw` + candidate k: batches of packets sent after the last update; share point $D(1-s)$ of the band is probed to; no $aC$ |
| `l` | 1 | 1 | 12 | `pw` + candidate l: as k, but below $D$ the share point is the target both ways (no hold band) |

## Scenario mapping (Pronoia CLAUDE.md rule 9, `docs/experiments.md`)

SimAI-E2E `docs/scenario-plan.md` 4.4, row **RC1** (TR-μ N-to-1; T-RO51, T-ToR; CCT, peak queue, PFC). Baseline batch
`p0-s5-incast` (`1213-p0-s5-incast`): same inputs — `AS_SEND_LAT 3000`, monitors `QLEN 1`, `BW 10`, `QP 10` µs,
`MON_END 100000`, idle workload `s5/idle_128g`, `configs/base.conf`; the three incast cases use its flow files as they are.

| case | topology | flows (128 MiB each unless noted) | prior | condition |
|---|---|---|---|---|
| `tor-rtt` | T-ToR_128g | GPU 8 (same rack, base RTT 4.17 µs) + GPU 16 (other rack, 8.32 µs) → GPU 0 | one coflow, $C/2$ | **main RTT-fairness case**: in-rack vs cross-rack senders into one receiver (TR-M All-to-All, cross-rack Incast) |
| `tor-rtt4` | T-ToR_128g | GPU 8, 9 (same rack) + 16, 32 (two other racks) → GPU 0 | one coflow, $C/4$ | as above, 4 flows; cross-rack flows take ECMP paths (SEED-dependent) |
| `tor-join4` | T-ToR_128g | GPU 8 at 0, 16 at 300 µs, 9 at 600 µs, 32 at 900 µs → GPU 0 | none (line-rate start) | late joiners, mixed RTT |
| `stagger0`, `stagger1234` | T-RO51_128g | GPU 8 and 16 → GPU 0 (same rail), second 0 / 1234 ns later | one coflow, $C/2$ | same RTT (stage-3 cases) |
| `rail3` | T-RO51_128g | GPU 8, 16, 24 → GPU 0 (same rail) | one coflow, $C/3$ | 3 flows, same RTT |
| `join` | T-RO51_128g | GPU 8 at 0, GPU 16 at 500 µs → GPU 0 | none | stage-3 case |
| `xrail-rtt` | T-RO51_128g | GPU 8 (same rail) + GPU 9 (cross rail) → GPU 0 | one coflow | **mechanism only**: cross-rail traffic appears only with PXN off or DeepEP low-latency mode (scenario-plan 2); the stage-3 `rtt` case |
| `ro51-n4-4m`, `tor-n16-4m`, `tor-n64-4m` | as named | S5 incast flow files (N = 4 / 16 / 64, 4 MiB) | $C/N$ | not-worse checks: CCT, peak queue, PFC |

Every case with both switch ECN configurations (HPCC-paper maps; `-e05` = $K_{min}$ 0.5 BDP), 5 SEEDs. Under the HPCC
maps a two-flow case on one path with no ECN mark and no ECMP choice is one deterministic trajectory for every SEED;
`fairness.py` reports SEED results as they are, the report says where they coincide.

```bash
python3 simai/experiments/rc1-pronoia-fair4/gen_spec.py
deploy/run.sh rc1-pronoia-fair4 --repeats 5 --jobs 4
python3 simai/analysis/fairness.py runs/<YYYYMM>/<MMDD>-rc1-pronoia-fair4
```
