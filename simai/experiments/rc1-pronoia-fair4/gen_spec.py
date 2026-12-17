#!/usr/bin/env python3
"""(SimAI FIX-032, 2026-12-17: the former key PRONOIA_PAIR_RTT x is now GLOBAL_T 1 - x; the batches of stage 4
part 1 ran with PRONOIA_PAIR_RTT, whose effect is identical.)
Writes spec.yaml of rc1-pronoia-fair4 (stage 4, fair convergence). See README.md for the scenario mapping (rule 9)."""
import yaml
from pathlib import Path
# variant: (per-pair base RTT, i.e. GLOBAL_T 0 (formerly PRONOIA_PAIR_RTT 1), PRONOIA_WIRE, PRONOIA_FAIR)
VARIANTS = {"law": (0, 0, 0), "pw": (1, 1, 0), "k": (1, 1, 11), "l": (1, 1, 12)}
S5 = "workloads/generated/s5"
CASES = {  # name: (topology, flow file, coflow file or None)
    "tor-rtt": ("T-ToR_128g", "flows/tor-rtt.txt", "flows/coflow-pair.txt"),
    "tor-rtt4": ("T-ToR_128g", "flows/tor-rtt4.txt", "flows/coflow-4.txt"),
    "tor-join4": ("T-ToR_128g", "flows/tor-join4.txt", None),
    "stagger0": ("T-RO51_128g", "flows/stagger0.txt", "flows/coflow-pair.txt"),
    "stagger1234": ("T-RO51_128g", "flows/stagger1234.txt", "flows/coflow-pair.txt"),
    "rail3": ("T-RO51_128g", "flows/rail3.txt", "flows/coflow-3.txt"),
    "join": ("T-RO51_128g", "flows/join.txt", None),
    "xrail-rtt": ("T-RO51_128g", "flows/rtt.txt", "flows/coflow-pair.txt"),
    "ro51-n4-4m": ("T-RO51_128g", f"{S5}/incast-ro51-n4-4m/flow.txt", None),
    "tor-n16-4m": ("T-ToR_128g", f"{S5}/incast-tor-n16-4m/flow.txt", None),
    "tor-n64-4m": ("T-ToR_128g", f"{S5}/incast-tor-n64-4m/flow.txt", None),
}
cases = []
for v, (prtt, wire, fair) in VARIANTS.items():
    for ecn, conf in (("", "configs/cc/pronoia.conf"), ("-e05", "configs/cc/pronoia-ecn-halfbdp.conf")):
        for name, (topo, flow, coflow) in CASES.items():
            c = {"name": f"{name}-{v}{ecn}", "conf_files": [conf], "topology": f"topo/s1/{topo}", "flow_file": flow}
            if coflow:
                c["coflow_file"] = coflow
            c["conf"] = {"PRONOIA_FAIR": fair, "GLOBAL_T": 1 - prtt, "PRONOIA_WIRE": wire}
            cases.append(c)
d = {"id": "rc1-pronoia-fair4", "conf_template": "configs/base.conf", "repeats": 5, "env": {"AS_SEND_LAT": 3000},
     "workload": "workloads/generated/s5/idle_128g/workload.txt", "threads": 2, "timeout_s": 1800,
     "conf": {"MON_START": 0, "MON_END": 100000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 10, "QP_MON_INTERVAL": 10},
     "cases": cases}
(Path(__file__).parent / "spec.yaml").write_text(yaml.safe_dump(d, sort_keys=False))
