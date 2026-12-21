#!/usr/bin/env python3
"""Writes spec.yaml of rc1-mjob: two jobs sharing one bottleneck (user 2026-12-21: extra experiment 5, "多作业共享与公平性";
the user asked not to be woken, the design is the thread's choice, README.md). SimAI runs one workload, so the jobs are
flow sets into the same receiver (GPU 0 on T-ToR_128g, its 400 Gb/s downlink is the bottleneck), from the review branch
build (OSCAR and Swift exist only there; DCQCN, HPCC, Pronoia flows identical to the pronoia branch). Configs as E2, not
tuned; HPCC-paper ECN only. No coflow file: Pronoia's prior groups flows by receiver and start time, as deployed.
  mj-share  job A: GPU 16, 32 (other racks) at 0; job B: GPU 8-15 (same rack) at 300 us; 64 MiB each
  mj-burst  job A: GPU 16, 32, 48, 64 (other racks), 64 MiB at 0; job B: 3 incast waves of 16 x 1 MiB from GPU 96-111
            at 1, 2, 3 ms
Variants: dcqcn, hpcc, oscar, swift25, swift6, pronoia, pronoia_pr0 (PRONOIA_PRIOR 0). 2 x 7 cases, SEED 1-5 = 70 runs.
Metrics: simai/analysis/mjob.py.

    python3 simai/experiments/rc1-mjob/gen_spec.py [--check]
"""
import argparse, yaml
from pathlib import Path
here = Path(__file__).parent
CASES = {"mj-share": ("T-ToR_128g", None), "mj-burst": ("T-ToR_128g", None)}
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
    text = yaml.safe_dump({"id": "rc1-mjob", "conf_template": "configs/base.conf", "repeats": 5, "env": {"AS_SEND_LAT": 3000},
                           "workload": "workloads/generated/s5/idle_128g/workload.txt", "threads": 2, "timeout_s": 1800,
                           "cases": cases()}, sort_keys=False)
    if a.check:
        same = (here / "spec.yaml").read_text() == text
        print("spec.yaml of rc1-mjob is", "up to date" if same else "NOT the output of gen_spec.py")
        raise SystemExit(0 if same else 1)
    (here / "spec.yaml").write_text(text)
    print(len(cases()), "cases")
