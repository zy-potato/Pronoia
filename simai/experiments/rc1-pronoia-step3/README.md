# rc1-pronoia-step3

Step 3 (m22's open issues, `reports/2026-12-18-step3.md`). `gen_spec.py` writes `spec.yaml` for chosen variants
(`law`, `m22`, or `<name>:<PRONOIA_FAIR>`), cases and ECN settings; each batch's manifests keep the spec it ran
(`spec.yaml` here is whatever was generated last). Batches are told apart by `--tag`:

| tag | content |
|---|---|
| `mb2trace`, `mb2screen`, `mb2cand2` | mb2-rr, 1 SEED, PRONOIA_TRACE 1 (diagnosis, screening) |
| `mb2rev` | mb2-rr law / m24 at 0.5 BDP with PRONOIA_TRACE 2 (reverse delay; reference test on 13 M ACKs) |
| `trace2test`, `ref2628` | small cases with PRONOIA_TRACE 2 for `simai/tests/ref_vs_trace.py` |
| `tailtrace` | tor-n64-4m 0.5 BDP, trace 1 (tail diagnosis) |
| `cand1`, `cand2` | 12 incast + 8 long-flow cases × both ECN × 5 SEEDs: law, m22–m25 / m26–m28 |
| `mb2final` | mb2-rr m27, m28 × both ECN × 5 SEEDs |
| `t4proto`, `t4proto-s3`, `t4proto-mb2` | T4 reference: m29 + PRONOIA_OWD 1 with the receiver time from the side table (build of `pronoia` db50bcd/d54ffa1), 20 cases × both ECN and mb2-rr, 5 SEEDs (`-s3` reruns ro51-n15-16m after a run crashed in the MTP race, FIX-033) |
| `t4formal`, `t4formal-mb2`, `t4trace` | T4 default (PRONOIA_FAIR 29, PRONOIA_OWD 1 by default; receiver time carried by the ACK): the same cases; `t4trace` 5 cases with PRONOIA_TRACE 2 for `ref_vs_trace.py` |
| `t4oldkeys` | the T4 build with PRONOIA_FAIR 0 and PRONOIA_OWD 0: reproduces the previous `expected.txt` fingerprints |

Scenario mapping: SimAI-E2E `scenario-plan.md` 4.4 row RC1 (TR-μ N to 1 and long-flow microbenchmarks on T-RO51 /
T-ToR; IN-128 mb2-rr), inputs and monitors as `p0-s5-incast`, `rc1-pronoia-conv` and `p0-s5-infer`. Baselines:
`rc1-pronoia-base05` and the main environment's `1213-p0-s5-incast`, `1213-p0-s5-infer`.

```bash
python3 simai/experiments/rc1-pronoia-step3/gen_spec.py law m22 m27:27 --cases tor-n64-4m,mb2-rr --ecn paper,e05 --repeats 5
deploy/run.sh rc1-pronoia-step3 --jobs 3 --tag <name>
python3 simai/analysis/step3.py --e2e ../network-sim <batches...> --csv t.csv && python3 simai/analysis/verdict.py t.csv --variants law,m27
```
