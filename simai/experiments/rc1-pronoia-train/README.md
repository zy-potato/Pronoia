# rc1-pronoia-train

RC1 initial validation of Pronoia on the S5 problem-two training windows (TR-D, TR-M; T-ToR with ECMP, T-RO51), same inputs as `p0-s5-train`. Collective QPs carry no prior (line-rate start, as the baselines), so these cases test the closed loop only. Cases ending in `-e05` use `configs/cc/pronoia-ecn-halfbdp.conf`: the same algorithm with the switch ECN set to K_min = 0.5 BDP (200 KB at 400G), K_max = 4 K_min, the configuration the RC1 note recommends for Pronoia (the plain cases keep the baselines' HPCC-paper ECN maps).

Run from the Pronoia repository (the spec stays here, outputs go to `runs/`):

```bash
deploy/run.sh ~/network-sim rc1-pronoia-train [--only a,b] [--repeats 5] [--tag name]
```

`configs/cc/pronoia*.conf` refers to `simai/configs/` in this repository (`deploy/run.sh` writes the absolute path);
every other path is relative to SimAI-E2E's `SimAI-exp/`, as in its own specs.
