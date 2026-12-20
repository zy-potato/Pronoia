# rc1-t5-base

The three baselines (DCQCN, TIMELY, HPCC; SimAI-E2E `configs/cc/<cc>.conf`, not modified, not tuned) rerun for E2,
approved by the user on 2026-12-20 (items 1–3): SimAI-E2E's 5-SEED baseline batches keep only `summary.json`, so the
comparisons that need raw outputs (CCT per collective type, FCT slowdown by flow size, TTFT/TPOT CDFs) need reruns, and
the training loads have no 0.5 BDP baselines yet (fix plan E4).

| Batch tag | Cases | Reproduces | SEEDs | Runs |
|---|---|---|---|---|
| `paper` | `trm-tor-<cc>`, `trd-tor-<cc>` | `1212-p0-s5-train` `trm/trd-tor-ecmp-<cc>` (must be identical) | 1–5 | 30 |
| `ro51-s1` | `trm-ro51-<cc>[-e05]` | `1212-p0-s5-train` `trm-ro51-<cc>` | 1 | 6 |
| `infer` | `mb2rr-ro51-<cc>[-e05]` | `1213-p0-s5-infer` `mb2-rr-<cc>`, `1218-rc1-pronoia-base05` `mb2-rr-<cc>-e05` | 1–5 | 30 |
| `e05` | `trm-tor-<cc>-e05`, `trd-tor-<cc>-e05` | new (E4) | 1–5 | 30 |

`-e05` adds `configs/cc/ecn-halfbdp.conf` after the baseline's file, as `rc1-pronoia-base05`. 96 runs; on the 4-core
cloud machine about 17 h at `--jobs 1`. Started by `simai/experiments/rc1-t5-base/launch.sh`, which waits for the E2/E3′
chain of `rc1-t5-fix/launch.sh` (`--status`, `--stop` as there).
