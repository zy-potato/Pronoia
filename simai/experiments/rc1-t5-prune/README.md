# rc1-t5-prune

T5 pruning (`reports/2026-12-19-t5-prune-plan.md` sections 3 and 5, P0-P1; report `reports/2026-12-19-t5-prune.md`):
M1 (`PRONOIA_FAIR 34`) and one ablation at a time (`PRONOIA_ABL` bits, `PRONOIA_PRIOR 0`) against the pruning base
win1_f30, on the micro cases of `rc1-t5-screen` S1 (T-ToR 5 SEEDs, T-RO51 1 SEED) and its S2 real loads (TR-M × T-ToR
both ECN, mb2rr × T-RO51 both ECN, TR-D for the items that pass TR-M; SEED 1, `PRONOIA_COLL_PRIOR 2` for training),
inputs as `p0-s5-train` / `p0-s5-infer` / `rc1-pronoia-fair` (scenario-plan 4.4, RC1). Verdict:
`simai/analysis/t5_prune.py` (thresholds of `docs/decisions.md` U8, 2026-12-19). Group `conv`: check.sh's three
Pronoia cases with the final keys, the hashes the converged build must reproduce.

The keys `PRONOIA_FAIR`, `PRONOIA_ABL`, `PRONOIA_WIN` exist only up to the code convergence: rerun with SimAI-Sender
`f5ffb54` / ns-3 `bb9481f`.

```bash
python3 simai/experiments/rc1-t5-prune/gen_spec.py --group s1tor --variants pronoia_win1_f34_a768 && deploy/run.sh rc1-t5-prune --jobs 2 --tag <item>tor
python3 simai/experiments/rc1-t5-prune/gen_spec.py --group s2 --variants pronoia_win1_f34_a768 && deploy/run.sh rc1-t5-prune --jobs 1 --tag <item>s2
python3 simai/analysis/t5_prune.py --base pronoia_win1_f30 --item <variant> <base batches> <item batches>
```
