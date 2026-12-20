# rc1-t5-static: baseline + static C/N start

**Question (user, 2026-12-20).** An operator knows how many senders hit one receiver. Could they set every sender's
start rate to C/N by hand and get Pronoia's Incast result without the prior's path through the collective library?
The user approved this control ("加，补跑后跑") with this scope: TR-μ only, DCQCN and HPCC, both ECN settings, 5 SEEDs.

**Change.** One default-off key, `INIT_RATE_N` (pronoia branches: SimAI-Sender `common.h`, ns-3 `rdma-hw.cc`
`AddQueuePair`). With `INIT_RATE_N n > 0`, every new QP of CC_MODE 1 (DCQCN) or 3 (HPCC) starts at C/n instead of
line rate (DCQCN: `m_rate`, `mlx.m_targetRate`; HPCC: `m_rate`, `hp.m_curRate`, the per-hop `Rc`). The maximum rate
stays at line rate, and the algorithm raises or lowers the rate from there as before. Any other CC mode with the key
set is refused. With the key at 0 nothing changes: `deploy/check.sh --infer` on the build must show the three
baselines and the Pronoia fingerprints unchanged before the batch runs (`launch.sh` stops otherwise).

**Cases.** `inc<N>x<S>m-<topo>-<cc>_cn[-e05]`: the 12 TR-μ cases of p0-s5-incast / rc1-t5-fix (T-RO51 same rail
N = 4, 8, 15; T-ToR cross rack N = 16, 32, 64; 4 and 16 MiB) × {dcqcn, hpcc} × {HPCC-paper ECN, 0.5 BDP} with
`INIT_RATE_N = N`, SEED 1-5: 48 cases, 240 runs. Inputs and monitors as rc1-t5-fix's TR-μ cases.

**Compared with.** Baselines at line rate: p0-s5-incast (HPCC-paper ECN), rc1-pronoia-base05 (-e05). Pronoia with
the prior: rc1-t5-fix; without it: rc1-t5-ablate.

**Run.** `simai/experiments/rc1-t5-static/launch.sh <second SimAI-E2E checkout>`: waits for `runs/.base.pid`,
builds that checkout (the one the reruns use is not rebuilt), runs `check.sh --infer`, then the batch (`--jobs 2`).
