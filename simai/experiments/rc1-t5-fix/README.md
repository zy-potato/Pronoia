# rc1-t5-fix

E2 of the T5 fix plan (`reports/2026-12-18-t5-fix-plan.md` section 6; `reports/2026-12-19-t5-prune-plan.md` section 4):
the formal 5-SEED runs of the **final control law** win1_f30, the build's default after the T5 code convergence
(SimAI-Sender `8687415`, ns-3 `668fb9a`, HANDOFF 2026-12-19). The user decided on 2026-12-20 to run E2 and E3′ now,
**before the KV fix** and without other changes (Claude Code's weekly limit was used up; the machine would sit idle). If
the KV fix (KV-1 / KV-2, `reports/2026-12-19-t5-prune.md` section 4) changes the control law, E2 and E3′ must be rerun.

The plan's E2 screened four variants v0–v3; after pruning and convergence there is one variant, so each row of the
plan's E2 list runs once, with the converged keys only (`PRONOIA_COLL_PRIOR 2` for the training loads; no
`PRONOIA_FAIR` / `WIN` / `ABL`). Scenario-plan 4.4, RC1; inputs, monitors and ECN configurations as the batches compared:

| Plan row | Cases | Compared with | SEEDs | Runs |
|---|---|---|---|---|
| TR-μ (not worse; also E3′'s "with prior" group) | `inc<N>x<S>m-ro51-pronoia[-e05]` N = 4, 8, 15; `inc<N>x<S>m-tor-pronoia[-e05]` N = 16, 32, 64; S = 4, 16 MiB | `1213-p0-s5-incast` | 1–5 | 120 |
| mb2-rr (KV / combine not worse, U4) | `mb2rr-ro51-pronoia[-e05]` | `1213-p0-s5-infer` | 1–5 | 10 |
| TR-M × T-ToR | `trm-tor-pronoia_cp2[-e05]` | `1212-p0-s5-train` | 1–5 | 10 |
| TR-D × T-ToR (also: TR-D peak vs HPCC) | `trd-tor-pronoia_cp2[-e05]` | `1212-p0-s5-train` | 1–5 | 10 |
| TR-M × T-RO51 (no ECMP, SEED-independent) | `trm-ro51-pronoia_cp2[-e05]` | `1212-p0-s5-train` | 1 | 2 |

152 runs. Time at `--jobs 1`, from the latest runs of the same law (SEED 1; `runs/202612/1218-rc1-t5-screen-s2trm`,
`1219-rc1-t5-screen-s2trd`, `1219-rc1-t5-prune-*s2`, `1219-rc1-t5-prune-conv`, `1218-rc1-t5-verify-e1a-ro51`): TR-M × T-ToR
about 400 s, TR-D about 520 s, TR-M × T-RO51 about 350 s, mb2rr 120–140 s, TR-μ about 1 s, so about **3.2 h** (the plan's
9.4 h was for four variants at its older per-run times). There are no 0.5 BDP baselines for the training loads yet
(E4, `rc1-t5-base05`, not part of this run).

```bash
python3 simai/experiments/rc1-t5-fix/gen_spec.py        # writes spec.yaml (committed; --check compares)
python3 simai/experiments/rc1-t5-ablate/gen_spec.py
simai/experiments/rc1-t5-fix/launch.sh                  # checks + dry runs, then E2 and E3′ detached (setsid nohup)
simai/experiments/rc1-t5-fix/launch.sh --status         # progress; --stop ends the chain and the running batch
```

`launch.sh` refuses to start unless SimAI and ns-3 are on branch `pronoia` at exactly `8687415` / `668fb9a`, the Pronoia
sources are clean, the simulator is newer than them, no other experiment runs and 20 GB are free; it then dry-runs the
three batches (every input file must exist) and starts `1. rc1-t5-fix --tag s1-5`, `2. rc1-t5-fix --tag ro51-s1`,
`3. rc1-t5-ablate`, one after the other, `--jobs 1`. A batch with a run that did not finish stops the chain (CLAUDE.md
rule 4). The log is `runs/e2e3-<MMDD-HHMMSS>.log` (`runs/e2e3-latest.log` points at the last one). This is the
"only run experiments" case of the minimal verification set: check that each batch's `pronoia-deploy.json` names
`8687415` / `668fb9a` with `pronoia_sources_dirty` false.
