# rc1-t5-screen

T5 fix plan C (ECMP collisions), small screening before the full E2 (user 2026-12-18: evaluate the candidates broadly
in small runs, then run the 9.4 h E2 only for the best; list approved the same day: S1 + S2, training runs with
`--jobs 1`). All variants include A and B (the build's defaults).

Candidates, full factorial: `PRONOIA_WIN` 0 / 1 (C1: OSCAR window + reverse correction) / 2 (C1-c: no BDP floor) /
3 (C1-b: HPCC-like R T0) × `PRONOIA_FAIR` 29 (m29) / 30 (C3-b) / 31 (C3-b + C2) / 32 (C3-a). Variant names
`pronoia[_win<W>][_f<F>]`.

- **S1** (micro, mechanism and "not worse"): the cases of `rc1-pronoia-conv` (`rc1-pronoia-fair` flows, S5 incast
  flows) and `rc1-pronoia-rev` rev1/2/4, both ECN configurations. T-ToR cases (ECMP) 5 SEEDs; T-RO51 same-rail cases
  1 SEED (no ECMP: `1217-rc1-pronoia-conv-m22` and `1218-rc1-pronoia-rev-t4formal` give one result for all 5 SEEDs).
  `rtt-ro51` crosses rails (mechanism only). Monitors as `p0-s5-incast`.
- **S2** (real loads, SEED 1, paired: the same ECMP hashing for every variant): TR-M × T-ToR both ECN (v0 + at most
  5 candidates), TR-D × T-ToR HPCC-paper ECN (v0 + 2), mb2rr × T-RO51 both ECN (3), inputs as `p0-s5-train` /
  `p0-s5-infer`; `PRONOIA_COLL_PRIOR 2` for the training loads. For ranking only: conclusions need 5 SEEDs (E2).

```bash
python3 simai/experiments/rc1-t5-screen/gen_spec.py --group s1tor  && deploy/run.sh rc1-t5-screen --jobs 2 --tag s1tor
python3 simai/experiments/rc1-t5-screen/gen_spec.py --group s1ro51 && deploy/run.sh rc1-t5-screen --jobs 2 --tag s1ro51
python3 simai/analysis/t5_screen.py runs/202612/<s1tor batch> runs/202612/<s1ro51 batch>
python3 simai/experiments/rc1-t5-screen/gen_spec.py --group s2 --variants pronoia,<chosen>
deploy/run.sh rc1-t5-screen --only <cases> --jobs 1 --tag s2
python3 simai/analysis/t5_train.py runs/202612/<s2 batch>
```

The S1 batches keep `summary.json`, `run.conf` and `pronoia-deploy.json` in git, not `manifest.json` (each holds the
whole 160/320-case spec, about 270 KB; regenerate with the commands above). Results: `results/simai/2026-12-19-t5-screen-s1.txt`
(and `.csv`); the S2 batch `1218-rc1-t5-screen-s2trm` and `results/simai/2026-12-19-t5-screen-s2.txt`.
