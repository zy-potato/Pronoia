#!/usr/bin/env python3
"""Writes spec.yaml of rc1-pronoia-base05: the three baselines (DCQCN, TIMELY, HPCC; SimAI-E2E configs/cc/<cc>.conf,
not modified, not tuned) in the switch environment K_min = 0.5 BDP (configs/cc/ecn-halfbdp.conf listed after the
baseline's file replaces only the ECN maps), as the 0.5 BDP control the main environment does not have (user decision
Q1 = B). Inputs exactly as the Pronoia batches they are compared with (scenario mapping in README.md):

  incast  the 12 S5 incast cases of rc1-pronoia-incast / p0-s5-incast, 0.5 BDP only (HPCC-paper ECN: 1213-p0-s5-incast)
  fair    the 8 cases of rc1-pronoia-conv (except the cross-rail mechanism case rtt), both ECN configurations
          (no baseline batch has them)
  infer   mb2-rr of rc1-pronoia-infer / p0-s5-infer, 0.5 BDP only (HPCC-paper ECN: 1213-p0-s5-infer), monitors as there

    python3 simai/experiments/rc1-pronoia-base05/gen_spec.py [--parts incast,fair,infer] [--repeats 5]
"""
import argparse, yaml
from pathlib import Path
CCS = ("dcqcn", "timely", "hpcc")
S5 = "workloads/generated/s5"
F = "../rc1-pronoia-fair/flows"
INCAST = [f"{t}-n{n}-{s}" for t, ns in (("ro51", (4, 8, 15)), ("tor", (16, 32, 64))) for n in ns for s in ("4m", "16m")]
FAIR = {  # as rc1-pronoia-conv
    "stagger0": ("T-RO51_128g", f"{F}/stagger0.txt"), "stagger300": ("T-RO51_128g", f"{F}/stagger300.txt"),
    "stagger1234": ("T-RO51_128g", f"{F}/stagger1234.txt"), "join": ("T-RO51_128g", f"{F}/join.txt"),
    "rail3": ("T-RO51_128g", f"{F}/rail3.txt"), "tor-rtt": ("T-ToR_128g", f"{F}/tor-rtt.txt"),
    "tor-rtt4": ("T-ToR_128g", f"{F}/tor-rtt4.txt"), "tor-join4": ("T-ToR_128g", f"{F}/tor-join4.txt")}
INFER_MON = {"MON_START": 0, "MON_END": 1000000, "QLEN_MON_INTERVAL": 10, "BW_MON_INTERVAL": 100, "QP_MON_INTERVAL": 1000}
ap = argparse.ArgumentParser()
ap.add_argument("--parts", default="incast,fair,infer")
ap.add_argument("--repeats", type=int, default=5)
a = ap.parse_args()
parts = a.parts.split(",")


def files(cc, e05):
    return [f"configs/cc/{cc}.conf"] + (["configs/cc/ecn-halfbdp.conf"] if e05 else [])


cases = []
if "incast" in parts:
    for name in INCAST:
        topo = "T-RO51_128g" if name.startswith("ro51") else "T-ToR_128g"
        for cc in CCS:
            cases.append({"name": f"{name}-{cc}-e05", "conf_files": files(cc, True), "topology": f"topo/s1/{topo}",
                          "flow_file": f"{S5}/incast-{name}/flow.txt"})
if "fair" in parts:
    for e05 in (False, True):
        for name, (topo, flow) in FAIR.items():
            for cc in CCS:
                cases.append({"name": f"{name}-{cc}{'-e05' if e05 else ''}", "conf_files": files(cc, e05),
                              "topology": f"topo/s1/{topo}", "flow_file": flow})
if "infer" in parts:
    for cc in CCS:
        cases.append({"name": f"mb2-rr-{cc}-e05", "conf_files": files(cc, True), "topology": "topo/s1/T-RO51_128g",
                      "flow_file": f"{S5}/in-mb2/flow.txt", "timeout_s": 7200, "conf": dict(INFER_MON)})
d = {"id": "rc1-pronoia-base05", "conf_template": "configs/base.conf", "repeats": a.repeats, "env": {"AS_SEND_LAT": 3000},
     "workload": "workloads/generated/s5/idle_128g/workload.txt", "threads": 2, "timeout_s": 1800,
     "conf": {"MON_START": 0, "MON_END": 100000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 10, "QP_MON_INTERVAL": 10},
     "cases": cases}
(Path(__file__).parent / "spec.yaml").write_text(yaml.safe_dump(d, sort_keys=False))
print(len(cases), "cases")
