# rc1-pronoia-t5

T5 (user decision U3, plan `reports/2026-12-18-t5-plan.md`): collective messages carry their prior B, the bytes of
their collective's step that enter the same receiver NIC from other servers. `PRONOIA_COLL_PRIOR` 0 = no prior (as
before T5), 1 = a message posted to an idle QP restarts it at C S / B, 2 = also the pace cap M per message.

Scenario (`docs/experiments.md`, SimAI-E2E `scenario-plan.md` 4.4, RC1 main scenario: training TR-M; TR-D as the
ring-collective counterpart): the inputs of SimAI-E2E's `p0-s5-train` (`s5-matrix.md` 4.1, 4.2): TR-M (DeepSeek-V3
MoE layers, DeepEP-style EP All-to-All, 2 layers) and TR-D (Llama 3 70B, DP ReduceScatter/AllGather rings, 4 layers),
T-ToR_128g (cross-rack ECMP) and T-RO51_128g, `AS_SEND_LAT 3000`, monitors QLEN 1 / BW 100 / QP 1000 us up to 1 s,
SEED = repeat. Baselines for comparison: `1212-p0-s5-train` (HPCC-paper ECN); a baseline case rerun here
(`--baseline trm-ro51-dcqcn`) must be byte-identical to it.

```bash
python3 simai/experiments/rc1-pronoia-t5/gen_spec.py --cases trm-tor,trd-tor,trm-ro51 --ecn paper,e05 --coll 0,1,2
deploy/run.sh rc1-pronoia-t5 --jobs 2 --tag screen
python3 simai/analysis/t5_train.py runs/<month>/<batch>
```

`pronoia.conf` / `pronoia-ecn-halfbdp.conf` are this repository's `simai/configs/`; every other path is relative to
SimAI-E2E's `SimAI-exp/`.
