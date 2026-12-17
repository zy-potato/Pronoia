# rc1-pronoia-infer

RC1 initial validation of Pronoia on the S5 problem-three inference (IN-128, dual micro-batch, round robin), same inputs as `p0-s5-infer` case `mb2-rr`. The coflow file gives the prior: B = bytes into the same receiver in the same coflow (one All-to-All step, or one KV transfer); the start rate is C S / B, so the flows of a coflow into one receiver end together. FW_SCHED stays 0, so the coflow file is used only for the prior. The three baseline cases are `p0-s5-infer` SEED 1 rerun only to keep raw `fct.txt` for per-coflow completion times (`rc1_pronoia.py --coflows`); they reproduce the `p0-s5-infer` summaries exactly. Cases ending in `-e05` use `configs/cc/pronoia-ecn-halfbdp.conf`: the same algorithm with the switch ECN set to K_min = 0.5 BDP (200 KB at 400G), K_max = 4 K_min, the configuration the RC1 note recommends for Pronoia (the plain cases keep the baselines' HPCC-paper ECN maps).

Run from the Pronoia repository (the spec stays here, outputs go to `runs/`):

```bash
deploy/run.sh rc1-pronoia-infer [--only a,b] [--repeats 5] [--tag name]
```

`configs/cc/pronoia*.conf` refers to `simai/configs/` in this repository (`deploy/run.sh` writes the absolute path);
every other path is relative to SimAI-E2E's `SimAI-exp/`, as in its own specs.

`<case>-maxrtt` (stage 4, 2026-12-17): the same Pronoia case with `GLOBAL_T 1`, i.e. every QP's base RTT = the network's largest, as the platform forced before SimAI FIX-032. Only for the before/after comparison of `reports/2026-12-17-stage4.md`; the Pronoia default is `GLOBAL_T 0` (`pronoia.conf`).
