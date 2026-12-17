#!/usr/bin/env python3
"""Writes spec.yaml of rc1-pronoia-convnw: the not-worse checks of stage 4 (second part) for a fair-convergence
candidate. The Pronoia cases of rc1-pronoia-incast (S5 incast, 24 cases with their -maxrtt GLOBAL_T 1 controls) and
of rc1-pronoia-infer (mb2-rr, with -maxrtt), each with the law (PRONOIA_FAIR 0) and the candidate; inputs and monitors
exactly as those specs (scenario mapping in their README.md: p0-s5-incast, p0-s5-infer). Baselines are not rerun:
they are the main environment's p0-s5 batches.

    python3 simai/experiments/rc1-pronoia-convnw/gen_spec.py incast|infer|train --fair 22 [--repeats 5]

train: the rc1-pronoia-train cases (p0-s5-train inputs; TR-M on T-RO51 is the case FIX-032 changes for the law).
"""
import argparse, copy, yaml
from pathlib import Path
HERE = Path(__file__).parent
ap = argparse.ArgumentParser()
ap.add_argument("kind", choices=["incast", "infer", "train"])
ap.add_argument("--fair", type=int, default=22)
ap.add_argument("--repeats", type=int, default=5)
a = ap.parse_args()
d = yaml.safe_load((HERE.parent / f"rc1-pronoia-{a.kind}" / "spec.yaml").read_text())
cases = []
for c in d["cases"]:
    if "pronoia" not in c["name"]:
        continue
    for v, fair in (("law", 0), (f"m{a.fair}", a.fair)):
        x = copy.deepcopy(c)
        x["name"] = c["name"].replace("pronoia", f"pronoia-{v}")
        x.setdefault("conf", {})["PRONOIA_FAIR"] = fair
        cases.append(x)
d["id"] = "rc1-pronoia-convnw"
d["repeats"] = a.repeats
d["cases"] = cases
(HERE / "spec.yaml").write_text(yaml.safe_dump(d, sort_keys=False))
print(len(cases), "cases")
