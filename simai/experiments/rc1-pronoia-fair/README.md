# rc1-pronoia-fair

Stage 3 (fair convergence): Pronoia as designed (`law`, `PRONOIA_FAIR 0`) against the two candidates of
`reports/2026-12-17-onsite-review.md` section 9, selected by the config key `PRONOIA_FAIR` (patch, stage 3):

- `b` (`PRONOIA_FAIR 1`): steps that are not increase steps use $r$ and $\rho$ smoothed by an EWMA of gain $g = 1/16$;
- `c` (`PRONOIA_FAIR 2`): every update adds the $aC$ term (OSCAR Alg. 2 line 11), not only increase steps.

Cases (every one with both switch ECN configurations: the baselines' HPCC-paper maps, and `-e05` = K_min 0.5 BDP):

| case | flows | prior |
|---|---|---|
| `stagger0`, `stagger300`, `stagger1234` | GPU 8 and GPU 16 → GPU 0 on T-RO51_128g (same rail, base RTT 4 µs), 128 MiB each; the second starts 0 / 300 / 1234 ns later | one coflow (`flows/coflow-pair.txt`): $B = 2S$, start at $C/2$ each |
| `rtt` | GPU 8 (same rail, 4 µs) and GPU 9 (other rail, through a spine, 8 µs) → GPU 0, both at 0 | one coflow: $C/2$ each |
| `join` | GPU 8 → GPU 0 at 0, GPU 16 → GPU 0 joins at 500 µs | none: each starts at line rate |
| `ro51-n4-4m`, `tor-n16-4m`, `tor-n64-4m` | S5 incast flow files (N = 4 / 16 / 64, 4 MiB each) | $C/N$ (same start time) |

The two-flow design follows SimAI-E2E's S2 test C2 (`SimAI-exp/tests/s2/cc.py`: hosts 8 and 16 into host 0 on
T-RO51_128g, bw.csv at 10 µs); monitors as `rc1-pronoia-incast`. Metrics: `simai/analysis/fairness.py`.

```bash
deploy/run.sh rc1-pronoia-fair --repeats 5 --jobs 4
python3 simai/analysis/fairness.py runs/<YYYYMM>/<MMDD>-rc1-pronoia-fair
```

Flow and coflow files of this experiment are in `flows/` here (`deploy/run.sh` passes them by absolute path); every
other path is relative to SimAI-E2E's `SimAI-exp/`.
