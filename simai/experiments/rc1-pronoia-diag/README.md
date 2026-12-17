# rc1-pronoia-diag

Stage 4 diagnosis (`reports/2026-12-17-stage4.md`): two- and four-flow cases with `PRONOIA_TRACE 1` (one line per
control batch in `raw/pronoia_trace.txt`, `simai/analysis/trace.py`), **one SEED, mechanism only — no conclusions from
these batches**. Inputs as `p0-s5-incast` (scenario-plan 4.4 row RC1, TR-μ; `AS_SEND_LAT 3000`, monitors QLEN 1 / BW 10 /
QP 10 µs). `rtt` is cross-rail on T-RO51 (only with PXN off or DeepEP low-latency mode); the T-ToR cases (`tor-*`,
in-rack vs cross-rack) are the realistic RTT cases. `gen_spec.py` writes `spec.yaml` (variants: see the script).

`flows/solo-*.txt`: one flow at line rate on an empty network (GPU 8 / 9 → 0 on T-RO51, GPU 8 / 16 → 0 on T-ToR) to
measure `pairRtt` against the real empty-queue RTT; run once from a temporary spec (batch
`runs/202612/1217-rc1-pronoia-diag-solo`, the spec is in its manifests).
