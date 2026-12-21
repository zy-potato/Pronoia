#!/usr/bin/env python3
"""Writes spec.yaml of rc1-conv: convergence and stability of every algorithm on the shared-bottleneck microbenchmarks
(user 2026-12-21: extra experiment "收敛与稳定性", one of the six queued). Runs from the review branch build
(pronoia-oscar-swift) because OSCAR and Swift exist only there; DCQCN, HPCC and Pronoia give identical flows on that build
(regression of 2026-12-21, README of oscar-swift-repro). Configs as the E2 batches, not tuned; HPCC-paper ECN only.
Cases (flow files copied from rc1-pronoia-fair, plus tor-burst):
  stagger0   GPU 8, 16 -> 0 on T-RO51 (same rail), 128 MiB each, same start; Pronoia coflow prior C/2
  join       GPU 8 -> 0 at 0, GPU 16 -> 0 joins at 500 us (T-RO51); no prior
  rtt        GPU 8 (same rail, 4 us) + GPU 9 (other rail, 8 us) -> 0 (T-RO51); prior C/2
  tor-rtt4   GPU 8, 9 (same rack) + 16, 32 (other racks) -> 0 on T-ToR; prior C/4
  tor-join4  GPU 8, 16, 9, 32 -> 0 joining at 0 / 300 / 600 / 900 us, leaving as they finish (T-ToR); no prior
  tor-burst  long flow GPU 16 -> 0 (128 MiB) at 0; at 1 ms 16 senders GPU 64..79 send 1 MiB each to 0 (T-ToR)
Variants: dcqcn, hpcc (line-rate start), oscar, swift25, swift6 (SWIFT_BASE_TARGET_NS 6250), pronoia, pronoia_pr0
(PRONOIA_PRIOR 0, closed loop only). 6 x 7 = 42 cases, SEED 1-5 = 210 runs. Metrics: simai/analysis/fairness.py
(ratio, Jain, convergence time, rate CoV, queue mean and sd) and summary.json (peak, PFC).

    python3 simai/experiments/rc1-conv/gen_spec.py [--check]
"""
import argparse, yaml
from pathlib import Path
here = Path(__file__).parent
CASES = {"stagger0": ("T-RO51_128g", "coflow-pair"), "join": ("T-RO51_128g", None), "rtt": ("T-RO51_128g", "coflow-pair"),
         "tor-rtt4": ("T-ToR_128g", "coflow-4"), "tor-join4": ("T-ToR_128g", None), "tor-burst": ("T-ToR_128g", None)}
VARIANTS = {"dcqcn": ("configs/cc/dcqcn.conf", {}), "hpcc": ("configs/cc/hpcc.conf", {}),
            "oscar": ("configs/cc/oscar.conf", {}), "swift25": ("configs/cc/swift.conf", {}),
            "swift6": ("configs/cc/swift.conf", {"SWIFT_BASE_TARGET_NS": 6250}),
            "pronoia": ("configs/cc/pronoia.conf", {}), "pronoia_pr0": ("configs/cc/pronoia.conf", {"PRONOIA_PRIOR": 0})}
MON = {"MON_START": 0, "MON_END": 100000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 10, "QP_MON_INTERVAL": 10}


def cases():
    out = []
    for name, (topo, coflow) in CASES.items():
        for v, (conf, keys) in VARIANTS.items():
            c = {"name": f"{name}-{v}", "conf_files": [conf], "topology": f"topo/s1/{topo}", "flow_file": f"flows/{name}.txt"}
            if coflow and v.startswith("pronoia"):
                c["coflow_file"] = f"flows/{coflow}.txt"
            c["conf"] = {**MON, **keys}
            out.append(c)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    text = yaml.safe_dump({"id": "rc1-conv", "conf_template": "configs/base.conf", "repeats": 5, "env": {"AS_SEND_LAT": 3000},
                           "workload": "workloads/generated/s5/idle_128g/workload.txt", "threads": 2, "timeout_s": 1800,
                           "cases": cases()}, sort_keys=False)
    if a.check:
        same = (here / "spec.yaml").read_text() == text
        print("spec.yaml of rc1-conv is", "up to date" if same else "NOT the output of gen_spec.py")
        raise SystemExit(0 if same else 1)
    (here / "spec.yaml").write_text(text)
    print(len(cases()), "cases")
