#!/usr/bin/env python3
"""Writes spec.yaml of rc1-pronoia-fair. Stage 3 ran law / b / c on the T-RO51 cases with the platform forcing GLOBAL_T 1
(batch runs/202612/1217-rc1-pronoia-fair, its spec is in every manifest.json). Stage 4 (after SimAI FIX-032, Pronoia's
GLOBAL_T 0 in effect) reruns them with the T-ToR RTT cases and two stage-4 variants. See README.md (rule 9 mapping)."""
import yaml
from pathlib import Path
VARIANTS = {  # name: (PRONOIA_FAIR, PRONOIA_WIRE)
    "law": (0, 0),   # the law as designed
    "b": (1, 0),     # stage 3 (b): r, rho smoothed by an EWMA (g = 1/16) outside increase steps
    "c": (2, 0),     # stage 3 (c): a C on every update
    "w": (0, 1),     # stage 4: the law with the whole 56-byte header in r
    "l": (12, 1),    # stage 4 candidate l: fresh batches, share point D (1 - s) below D both ways, no a C (+ w)
}
S5 = "workloads/generated/s5"
CASES = {  # name: (topology, flow file, coflow file or None)
    "stagger0": ("T-RO51_128g", "flows/stagger0.txt", "flows/coflow-pair.txt"),
    "stagger300": ("T-RO51_128g", "flows/stagger300.txt", "flows/coflow-pair.txt"),
    "stagger1234": ("T-RO51_128g", "flows/stagger1234.txt", "flows/coflow-pair.txt"),
    "rtt": ("T-RO51_128g", "flows/rtt.txt", "flows/coflow-pair.txt"),
    "join": ("T-RO51_128g", "flows/join.txt", None),
    "rail3": ("T-RO51_128g", "flows/rail3.txt", "flows/coflow-3.txt"),
    "tor-rtt": ("T-ToR_128g", "flows/tor-rtt.txt", "flows/coflow-pair.txt"),
    "tor-rtt4": ("T-ToR_128g", "flows/tor-rtt4.txt", "flows/coflow-4.txt"),
    "tor-join4": ("T-ToR_128g", "flows/tor-join4.txt", None),
    "ro51-n4-4m": ("T-RO51_128g", f"{S5}/incast-ro51-n4-4m/flow.txt", None),
    "tor-n16-4m": ("T-ToR_128g", f"{S5}/incast-tor-n16-4m/flow.txt", None),
    "tor-n64-4m": ("T-ToR_128g", f"{S5}/incast-tor-n64-4m/flow.txt", None),
}
cases = []
for v, (fair, wire) in VARIANTS.items():
    for ecn, conf in (("", "configs/cc/pronoia.conf"), ("-e05", "configs/cc/pronoia-ecn-halfbdp.conf")):
        for name, (topo, flow, coflow) in CASES.items():
            c = {"name": f"{name}-{v}{ecn}", "conf_files": [conf], "topology": f"topo/s1/{topo}", "flow_file": flow}
            if coflow:
                c["coflow_file"] = coflow
            c["conf"] = {"PRONOIA_FAIR": fair, "PRONOIA_WIRE": wire}
            cases.append(c)
d = {"id": "rc1-pronoia-fair", "conf_template": "configs/base.conf", "repeats": 5, "env": {"AS_SEND_LAT": 3000},
     "workload": "workloads/generated/s5/idle_128g/workload.txt", "threads": 2, "timeout_s": 1800,
     "conf": {"MON_START": 0, "MON_END": 100000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 10, "QP_MON_INTERVAL": 10},
     "cases": cases}
(Path(__file__).parent / "spec.yaml").write_text(yaml.safe_dump(d, sort_keys=False))
