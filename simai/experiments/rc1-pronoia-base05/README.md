# rc1-pronoia-base05

The three baselines (DCQCN, TIMELY, HPCC: SimAI-E2E `configs/cc/<cc>.conf`, not modified, not tuned) in the switch
environment K_min = 0.5 BDP: `configs/cc/ecn-halfbdp.conf` (this repository's `simai/configs/`) is listed after the
baseline's file and replaces only the three ECN maps (the runner: later conf files win). User decision Q1 = B
(2026-12-17): all four CCs under both ECN configurations; the main environment has the baselines only under the
HPCC-paper maps.

Scenario mapping (Pronoia CLAUDE.md rule 9): SimAI-E2E `scenario-plan.md` 4.4 row RC1. Inputs exactly as the batches
compared with: the 12 incast cases as `p0-s5-incast` (TR-μ N to 1, T-RO51/T-ToR, monitors QLEN 1 / BW 10 / QP 10 µs);
the 8 long-flow cases of `rc1-pronoia-conv` (both ECN configurations, no baseline batch had them; the cross-rail
`rtt` case is left out); `mb2-rr` as `p0-s5-infer` (IN-128, monitors QLEN 10 / BW 100 / QP 1000 µs).
5 SEEDs. Batch `runs/202612/1218-rc1-pronoia-base05` (435 runs), table `results/simai/2026-12-18-base05.txt`.

```bash
python3 simai/experiments/rc1-pronoia-base05/gen_spec.py
deploy/run.sh rc1-pronoia-base05 --repeats 5 --jobs 3
```

Observed: HPCC under 0.5 BDP is identical to the HPCC-paper runs except the CNP count (HPCC ignores ECN); TIMELY has
identical fct.txt and queue traces (its `end_ns` in summary.json differs only because more CNP records are written);
DCQCN changes (KV transfer in mb2-rr: 2.68 → 8.04 ms mean).
