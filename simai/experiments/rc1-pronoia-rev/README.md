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

Addendum (2026-12-18, user questions on step 3): the same cases with the two remedies, both diagnostic keys of the
`pronoia` branch (default 0, baselines unchanged):

- `--set ACK_SWITCH_PRIO=1 --suffix ackprio` (batch `1218-rc1-pronoia-rev-ackprio`): switches also put ACK/NACK into
  queue 0 (`SwitchNode`/`NVSwitchNode` `AckHighPrio`), the deployment TIMELY (SIGCOMM'15 §3, Fig. 4–5), Swift
  (SIGCOMM'20 §3.1), DCQCN (CNPs) and OSCAR (NSDI'26 A.2) assume; applied to all CCs in the batch.
- `--set PRONOIA_OWD=1 --pronoia-only --suffix owd` (batch `1218-rc1-pronoia-rev-owd`): Pronoia measures forward one-way
  queueing delay (receiver time − send time − the pair's forward base delay from the topology).

T4 (2026-12-18): batches `1218-rc1-pronoia-rev-t4proto` (m29 + PRONOIA_OWD prototype, side table) and `-t4formal` (the default, receiver time in the ACK; `gen_spec.py t4:29 --pronoia-only`, PRONOIA_OWD from the default). `results/simai/2026-12-18-t4-rev.txt`.
