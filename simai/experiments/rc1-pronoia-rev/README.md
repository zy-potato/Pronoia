# rc1-pronoia-rev

Step 3, item 4 (reverse-path delay, **mechanism only**). One measured long flow GPU 8 → 0 (128 MiB, T-RO51_128g, same
rail: GPU 8 → ASW → GPU 0, forward path otherwise idle) while k = 0, 1, 2, 4 other long flows send into GPU 8
(`rev1`: 0 → 8; `rev2`: 16, 24 → 8; `rev4`: 16, 24, 32, 40 → 8). The measured flow's ACKs wait at the ASW port towards
GPU 8 behind those flows' data: SimAI, like the HPCC simulator (`third.cc` never sets `SwitchNode::AckHighPrio`, default
0), gives ACKs priority only in the NIC (`ACK_HIGH_PRIO` sets `RdmaEgressQueue::ack_q_idx`), so in switches ACKs share
the data queue. No platform change. Real counterpart: bidirectional collectives (ring AllReduce sends and receives on
every NIC; All-to-All). Pronoia cases run with PRONOIA_TRACE 2 (read only) to measure the ACKs' reverse queueing.
Inputs and monitors as `p0-s5-incast` (scenario-plan 4.4 RC1, TR-μ). 4 cases × (law, m22, m27, m28, DCQCN, TIMELY,
HPCC) × both ECN × 5 SEEDs; batch `runs/202612/1218-rc1-pronoia-rev`, `results/simai/2026-12-18-step3-rev.txt`.

```bash
python3 simai/experiments/rc1-pronoia-rev/gen_spec.py law:0 m22:22 m27:27 m28:28
deploy/run.sh rc1-pronoia-rev --jobs 2
python3 simai/analysis/rev_summary.py runs/202612/1218-rc1-pronoia-rev
```
