# rc1-t5-kv

T5 diagnosis of the screening's two open findings (`reports/2026-12-19-t5-prune-plan.md` section 5, K1-K3; report
`reports/2026-12-19-t5-kv.md`): why the window slows mb2rr KV transfers, why win1_f30 does not converge on
`join4-tor`, and two fix candidates (`PRONOIA_WIN 4`, `PRONOIA_FAIR 33`). Scenario-plan 4.4, RC1: mb2rr as
`p0-s5-infer` (T-RO51, IN-128 mb2), `join4-tor` as `rc1-pronoia-fair` (mechanism), TR-M as `p0-s5-train` (T-ToR).
Inputs equal to `rc1-t5-screen`, so the runs pair with its batches.

The keys used here (`PRONOIA_WIN`, `PRONOIA_FAIR`) exist only up to the T5 code convergence: rerun with SimAI-Sender
`f5ffb54` / ns-3 `bb9481f` (K3 itself ran on `8b959cb` / `b645764`).

```bash
python3 simai/experiments/rc1-t5-kv/gen_spec.py --group k1 && deploy/run.sh rc1-t5-kv --jobs 2 --tag k1
python3 simai/experiments/rc1-t5-kv/gen_spec.py --group k2 && deploy/run.sh rc1-t5-kv --jobs 2 --repeats 2-2 --tag k2
python3 simai/experiments/rc1-t5-kv/gen_spec.py --group k3 --variants pronoia_win4_f33,pronoia_win1_f33 && deploy/run.sh rc1-t5-kv --jobs 1 --tag k3
python3 simai/analysis/t5_kv.py --kv runs/202612/1219-rc1-t5-kv-k1/*/s1
```
