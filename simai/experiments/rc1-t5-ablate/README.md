# rc1-t5-ablate

E3′: the prior ablation (fix plan D, `reports/2026-12-18-t5-fix-plan.md` sections 5 and 6, the design of E3; renamed E3′ in
`reports/2026-12-19-t5-prune-plan.md` section 4) on the final control law (SimAI-Sender `8687415`, ns-3 `668fb9a`):
module one switched off, `PRONOIA_PRIOR 0` (R0 = C, no pace cap; `PRONOIA_COLL_PRIOR` then counts as 0, it stays 2 in
run.conf so that `PRONOIA_PRIOR` is the only difference from E2). Run before the KV fix (user 2026-12-20); rerun if the
fix changes the law.

| Cases | Compared with | SEEDs | Runs |
|---|---|---|---|
| `inc<N>x<S>m-<ro51\|tor>-pronoia_pr0[-e05]`, the 12 TR-μ cases of `p0-s5-incast`, both ECN | `rc1-t5-fix` (E2) TR-μ, same SEEDs | 1–5 | 120 |
| `trm-tor-pronoia_cp2_pr0[-e05]`, TR-M × T-ToR as `p0-s5-train`, both ECN | `rc1-t5-fix` `trm-tor-pronoia_cp2[-e05]` | 1–5 | 10 |

130 runs, about 1.2 h at `--jobs 1` (TR-M × T-ToR about 400 s each). The plan asks the ablation to report the receiver
downlink and the switch-to-switch links separately ("why not keep only module two", fix plan section 5).
Started by `simai/experiments/rc1-t5-fix/launch.sh` after E2; alone: `deploy/run.sh rc1-t5-ablate --jobs 1`.
