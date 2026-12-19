#!/usr/bin/env python3
"""Writes spec.yaml of rc1-t5-prune: P1 of reports/2026-12-19-t5-prune-plan.md (section 5, user 2026-12-19: proceed
without per-step approval): M1 (PRONOIA_FAIR 34) against the pruning base, then one ablation at a time (PRONOIA_ABL
bits, PRONOIA_PRIOR 0), each on the version with the earlier deletions.

  --group s1tor | s1ro51   the micro cases of rc1-t5-screen's S1 (T-ToR 5 SEEDs, T-RO51 1 SEED; same inputs)
  --group s2               trm-tor (both ECN) and mb2rr-ro51 (both ECN), SEED 1, as rc1-t5-screen's S2
  --group trd              trd-tor (HPCC-paper ECN), SEED 1, for the items that pass TR-M
  --group conv             check.sh's three Pronoia cases (tor-n64-4m, ro51-n8-16m-e05, mb2-rr-e05; SEED 1) with the
                           variant's keys: their hashes must equal the defaults after code convergence (pure deletion)

Variants: pronoia[_win<W>][_f<F>][_a<ABL bits>][_noprior] (rc1-t5-screen's naming, plus ABL and PRONOIA_PRIOR 0).

    python3 simai/experiments/rc1-t5-prune/gen_spec.py --group s1tor --variants pronoia_win1_f34 && deploy/run.sh rc1-t5-prune --jobs 2 --tag <item>tor
    python3 simai/experiments/rc1-t5-prune/gen_spec.py --group s2 --variants pronoia_win1_f34 && deploy/run.sh rc1-t5-prune --jobs 1 --tag <item>s2
    P0 check of M1: --group s2 --variants pronoia_win1_f34 --trace, then deploy/run.sh rc1-t5-prune --only trm-tor-pronoia_cp2_win1_f34 --tag ref
"""
import argparse, importlib.util, yaml
from pathlib import Path
here = Path(__file__).parent
spec = importlib.util.spec_from_file_location("screen", here.parent / "rc1-t5-screen" / "gen_spec.py")
sc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sc)
ap = argparse.ArgumentParser()
ap.add_argument("--group", required=True, choices=("s1tor", "s1ro51", "s2", "trd", "conv"))
ap.add_argument("--variants", required=True)
ap.add_argument("--trace", action="store_true", help="PRONOIA_TRACE 2 (for simai/tests/ref_vs_trace.py)")
a = ap.parse_args()
vs = a.variants.split(",")
if a.group == "conv":
    S5, PN = "workloads/generated/s5", sc.PN
    cases, repeats = [], 1
    for v in vs:
        for name, topo, ecn, flow, mon, cof in (
                ("tor-n64-4m", "T-ToR_128g", "", "incast-tor-n64-4m/flow.txt", sc.MON_INCAST, None),
                ("ro51-n8-16m", "T-RO51_128g", "-e05", "incast-ro51-n8-16m/flow.txt", sc.MON_INCAST, None),
                ("mb2-rr", "T-RO51_128g", "-e05", "in-mb2/flow.txt", sc.MON_INFER, "in-mb2/coflows.txt")):
            c = {"name": f"{name}-{v}{ecn}", "conf_files": [PN[ecn]], "topology": f"topo/s1/{topo}", "workload": sc.IDLE,
                 "flow_file": f"{S5}/{flow}", "threads": 2, "timeout_s": 7200, "conf": {**mon, **sc.variant(v)}}
            if cof:
                c["coflow_file"] = f"{S5}/{cof}"
            cases.append(c)
else:
    cases, repeats = sc.cases(a.group if a.group != "trd" else "s2", vs)
    cases = [c for c in cases if c["name"].startswith("trd-") == (a.group == "trd")]
for c in cases if a.trace else ():
    c["conf"]["PRONOIA_TRACE"] = 2
d = {"id": "rc1-t5-prune", "conf_template": "configs/base.conf", "repeats": repeats, "env": {"AS_SEND_LAT": 3000}, "cases": cases}
(here / "spec.yaml").write_text(yaml.safe_dump(d, sort_keys=False))
print(len(cases), "cases,", repeats, "SEED(s) each")
