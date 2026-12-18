# rc1-t5-verify

T5 fix plan A–D (`reports/2026-12-18-t5-fix-plan.md`, approved by the user 2026-12-18), verification runs E1a and E1b
(section 6). Every case keeps the inputs and monitors of the batch it is compared with (scenario-plan 4.4, RC1):
incast cases as `p0-s5-incast` / `rc1-pronoia-incast`, `mb2rr` as `p0-s5-infer` / `rc1-pronoia-infer`, TR-M as
`p0-s5-train` / `rc1-pronoia-t5`, `rev*` as `rc1-pronoia-rev` (mechanism only: same-rail long flows with reverse load).

- **E1a** (A, `PRONOIA_TX_TS`): `inc64x4m-tor-pronoia_tx0`, `inc8x16m-ro51-pronoia_tx0-e05`, `mb2rr-ro51-pronoia_tx0-e05`
  must give the `deploy/expected.txt` hashes from before A; `trm-ro51-pronoia` (new default) against DCQCN's 119.561 ms.
- **E1b** (keys of B, C, D, defaults unchanged): `trm-tor-pronoia_cp2_f31_win1-trace2` for `simai/tests/ref_vs_trace.py`
  (B, C1, C2, C3-b in one run); `rev{1,2,4}-ro51-pronoia_win1[-e05]` × 5 SEEDs (does the window bring back the
  reverse-delay problem? compare with `rc1-pronoia-rev-t4formal`).

```bash
python3 simai/experiments/rc1-t5-verify/gen_spec.py
deploy/run.sh rc1-t5-verify --only inc64x4m-tor-pronoia_tx0,inc8x16m-ro51-pronoia_tx0-e05,mb2rr-ro51-pronoia_tx0-e05 --jobs 2 --tag e1a-tx0
deploy/run.sh rc1-t5-verify --only trm-ro51-pronoia --tag e1a-ro51
deploy/run.sh rc1-t5-verify --only trm-tor-pronoia_cp2_f31_win1-trace2 --tag e1b-trace
deploy/run.sh rc1-t5-verify --only rev1-ro51-pronoia_win1,...,rev4-ro51-pronoia_win1-e05 --repeats 5 --jobs 2 --tag e1b-rev
python3 simai/tests/ref_vs_trace.py runs/202612/<e1b-trace batch>/trm-tor-pronoia_cp2_f31_win1-trace2/s1 --parts 4
python3 simai/analysis/rev_summary.py runs/202612/<e1b-rev batch>
```
