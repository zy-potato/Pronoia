#!/usr/bin/env python3
"""Writes spec.yaml of rc1-pronoia-conv (stage 4, second part: candidate l's open issues). The cases are those of
rc1-pronoia-fair (its gen_spec.py and flows/, scenario mapping in its README.md and in README.md here); the variants
are chosen on the command line:

    python3 simai/experiments/rc1-pronoia-conv/gen_spec.py l m13 m14 [--cases a,b] [--repeats 5]
"""
import argparse, yaml
from pathlib import Path
VARIANTS = {  # name: (PRONOIA_FAIR, PRONOIA_WIRE)
    "law": (0, 0),   # the law as first deployed (44-byte header)
    "w": (0, 1),     # the law, 56-byte header (PRONOIA_WIRE 1)
    "l": (12, 1),    # candidate l: fresh batches, share point D (1 - s) below D both ways, no a C
    "m13": (13, 1),  # l + gain over the loop at the target queue, T + (Di - d), below D
    "m14": (14, 1),  # l + gain over the loop at the target queue both ways
    "m15": (15, 1),  # m13 + the queue the new rate meets, d + (rho - 1)(now - x2), in both branches
    "m16": (16, 1),  # l + the queue the new rate meets
    "m17": (17, 1),  # m16 + gain over the loop at max(target, queue met): u = 1 + (Dt - dq) / (T - d + max(Dt, dq))
    "m18": (18, 1),  # m17 with the share point D (1 - s) as the target everywhere (no branch at D)
    "m19": (19, 1),  # m17, the queue the new rate meets from the slope beyond one packet (measurement resolution)
    "m20": (20, 1),  # m19, rho also from the slope beyond one packet
    "m21": (21, 1),  # m19 with the share point on the band (one packet, D]: pkt + (D - pkt)(1 - s)
    "m22": (22, 1),  # m21 with the gain also over the lag now - x2 (other flows updates not seen yet)
}
F = "../rc1-pronoia-fair/flows"
S5 = "workloads/generated/s5"
CASES = {  # name: (topology, flow file, coflow file or None); as rc1-pronoia-fair
    "stagger0": ("T-RO51_128g", f"{F}/stagger0.txt", f"{F}/coflow-pair.txt"),
    "stagger300": ("T-RO51_128g", f"{F}/stagger300.txt", f"{F}/coflow-pair.txt"),
    "stagger1234": ("T-RO51_128g", f"{F}/stagger1234.txt", f"{F}/coflow-pair.txt"),
    "rtt": ("T-RO51_128g", f"{F}/rtt.txt", f"{F}/coflow-pair.txt"),
    "join": ("T-RO51_128g", f"{F}/join.txt", None),
    "rail3": ("T-RO51_128g", f"{F}/rail3.txt", f"{F}/coflow-3.txt"),
    "tor-rtt": ("T-ToR_128g", f"{F}/tor-rtt.txt", f"{F}/coflow-pair.txt"),
    "tor-rtt4": ("T-ToR_128g", f"{F}/tor-rtt4.txt", f"{F}/coflow-4.txt"),
    "tor-join4": ("T-ToR_128g", f"{F}/tor-join4.txt", None),
    "ro51-n4-4m": ("T-RO51_128g", f"{S5}/incast-ro51-n4-4m/flow.txt", None),
    "tor-n16-4m": ("T-ToR_128g", f"{S5}/incast-tor-n16-4m/flow.txt", None),
    "tor-n64-4m": ("T-ToR_128g", f"{S5}/incast-tor-n64-4m/flow.txt", None),
}
ap = argparse.ArgumentParser()
ap.add_argument("variants", nargs="+", choices=VARIANTS)
ap.add_argument("--cases", default=",".join(CASES))
ap.add_argument("--repeats", type=int, default=5)
ap.add_argument("--trace", action="store_true", help="PRONOIA_TRACE 1 (diagnosis)")
a = ap.parse_args()
cases = []
for v in a.variants:
    fair, wire = VARIANTS[v]
    for ecn, conf in (("", "configs/cc/pronoia.conf"), ("-e05", "configs/cc/pronoia-ecn-halfbdp.conf")):
        for name in a.cases.split(","):
            topo, flow, coflow = CASES[name]
            c = {"name": f"{name}-{v}{ecn}", "conf_files": [conf], "topology": f"topo/s1/{topo}", "flow_file": flow}
            if coflow:
                c["coflow_file"] = coflow
            c["conf"] = {"PRONOIA_FAIR": fair, "PRONOIA_WIRE": wire}
            if a.trace:
                c["conf"]["PRONOIA_TRACE"] = 1
            cases.append(c)
d = {"id": "rc1-pronoia-conv", "conf_template": "configs/base.conf", "repeats": a.repeats, "env": {"AS_SEND_LAT": 3000},
     "workload": "workloads/generated/s5/idle_128g/workload.txt", "threads": 2, "timeout_s": 1800,
     "conf": {"MON_START": 0, "MON_END": 100000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 10, "QP_MON_INTERVAL": 10},
     "cases": cases}
(Path(__file__).parent / "spec.yaml").write_text(yaml.safe_dump(d, sort_keys=False))
print(len(cases), "cases")
