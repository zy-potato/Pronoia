# rc1-pronoia-incast

RC1 initial validation of Pronoia (CC_MODE 12) on the S5 problem-one incast (same topologies, flow files, monitors and
switch ECN configuration as `p0-s5-incast`).

- Prior: B of each injected flow = bytes of the injected flows to the same receiver with the same start time (frontend);
  the start rate is C S / B, i.e. C / N for these N equal flows.
- Cases: the 12 incast cases with Pronoia; three baseline cases rerun on the same binary to confirm it reproduces the
  `p0-s5-incast` baselines exactly (the Pronoia change must not touch other CC modes). Cases ending in `-e05` use `configs/cc/pronoia-ecn-halfbdp.conf`: the same algorithm with the switch ECN set to K_min = 0.5 BDP (200 KB at 400G), K_max = 4 K_min, the configuration the RC1 note recommends for Pronoia (the plain cases keep the baselines' HPCC-paper ECN maps).
- Metrics: as `p0-s5-incast` (makespan / ideal, peak egress queue, PFC pauses, CNPs).

Run from the Pronoia repository (the spec stays here, outputs go to `runs/`):

```bash
deploy/run.sh rc1-pronoia-incast [--only a,b] [--repeats 5] [--tag name]
```

`configs/cc/pronoia*.conf` refers to `simai/configs/` in this repository (`deploy/run.sh` writes the absolute path);
every other path is relative to SimAI-E2E's `SimAI-exp/`, as in its own specs.

`<case>-maxrtt` (stage 4, 2026-12-17): the same Pronoia case with `GLOBAL_T 1`, i.e. every QP's base RTT = the network's largest, as the platform forced before SimAI FIX-032. Only for the before/after comparison of `reports/2026-12-17-stage4.md`; the Pronoia default is `GLOBAL_T 0` (`pronoia.conf`).
