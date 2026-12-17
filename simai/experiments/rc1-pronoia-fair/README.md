# rc1-pronoia-fair

**Stage 4 rerun (2026-12-17, `reports/2026-12-17-stage4.md`).** Every SimAI number of stage 3 (batch
`runs/202612/1217-rc1-pronoia-fair`) was obtained with the platform forcing `GLOBAL_T 1`: every QP's base RTT was the
network's largest (8.32 µs), not its pair's. After SimAI FIX-032 `pronoia.conf`'s `GLOBAL_T 0` is in effect; the spec is
now written by `gen_spec.py` and reruns law, b, c with two stage-4 variants (`w`: `PRONOIA_WIRE 1`, the whole 56-byte
header in $r$; `l`: `PRONOIA_FAIR 12` + `w`) and adds `rail3` and the T-ToR RTT cases.

Scenario mapping (CLAUDE.md rule 9): SimAI-E2E `scenario-plan.md` 4.4 row RC1 (TR-μ N-to-1; T-RO51, T-ToR; CCT, peak
queue, PFC); inputs as `p0-s5-incast` (`AS_SEND_LAT 3000`, monitors QLEN 1 / BW 10 / QP 10 µs, `MON_END 100000`).
`rtt` (GPU 9 cross rail on T-RO51) only appears with PXN off or DeepEP low-latency mode: mechanism only. The main
RTT-fairness cases are on T-ToR: `tor-rtt` (GPU 8 same rack, 4.17 µs + GPU 16 other rack, 8.32 µs → GPU 0, prior C/2),
`tor-rtt4` (GPU 8, 9 + 16, 32 → 0, prior C/4), `tor-join4` (8, 16, 9, 32 joining at 0 / 300 / 600 / 900 µs, line-rate
start). `rail3`: GPU 8, 16, 24 → 0 on T-RO51 (same rail), prior C/3.

```bash
python3 simai/experiments/rc1-pronoia-fair/gen_spec.py
deploy/run.sh rc1-pronoia-fair --repeats 5 --jobs 4 --tag gt0
python3 simai/analysis/fairness.py runs/<YYYYMM>/<MMDD>-rc1-pronoia-fair-gt0
```

## Stage 3 (original text)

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
