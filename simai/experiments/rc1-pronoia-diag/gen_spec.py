#!/usr/bin/env python3
"""(SimAI FIX-032, 2026-12-17: the former key PRONOIA_PAIR_RTT x is now GLOBAL_T 1 - x; the batches of stage 4
part 1 ran with PRONOIA_PAIR_RTT, whose effect is identical.)
Writes spec.yaml of rc1-pronoia-diag: two-flow cases with PRONOIA_TRACE 1, one SEED, for diagnosis (stage 4).
Variants: <name> = PRONOIA_PAIR_RTT / PRONOIA_WIRE / PRONOIA_FAIR."""
import yaml
from pathlib import Path
VARIANTS = {"law": (0, 0, 0), "prtt": (1, 0, 0), "pw": (1, 1, 0), "pw-b": (1, 1, 1), "pw-c": (1, 1, 2), "pw-d": (1, 1, 3), "pw-e": (1, 1, 4), "pw-ec": (1, 1, 5), "pw-f": (1, 1, 6), "pw-g": (1, 1, 7), "pw-h": (1, 1, 8), "pw-i": (1, 1, 9), "pw-j": (1, 1, 10), "pw-k": (1, 1, 11), "pw-l": (1, 1, 12)}
CASES = {"rtt": "T-RO51_128g", "stagger0": "T-RO51_128g", "tor-rtt": "T-ToR_128g", "join": "T-RO51_128g",
         "tor-rtt4": "T-ToR_128g", "tor-join4": "T-ToR_128g"}
COFLOW = {"rtt": "coflow-pair", "stagger0": "coflow-pair", "tor-rtt": "coflow-pair", "tor-rtt4": "coflow-4"}  # join*: no prior
cases = []
for v, (prtt, wire, fair) in VARIANTS.items():
    for ecn, conf in (("", "configs/cc/pronoia.conf"), ("-e05", "configs/cc/pronoia-ecn-halfbdp.conf")):
        for name, topo in CASES.items():
            cases.append({"name": f"{name}-{v}{ecn}", "conf_files": [conf], "topology": f"topo/s1/{topo}",
                          "flow_file": f"flows/{name}.txt",
                          **({"coflow_file": f"flows/{COFLOW[name]}.txt"} if name in COFLOW else {}),
                          "conf": {"PRONOIA_FAIR": fair, "GLOBAL_T": 1 - prtt, "PRONOIA_WIRE": wire, "PRONOIA_TRACE": 1}})
d = {"id": "rc1-pronoia-diag", "conf_template": "configs/base.conf", "repeats": 1, "env": {"AS_SEND_LAT": 3000},
     "workload": "workloads/generated/s5/idle_128g/workload.txt", "threads": 2, "timeout_s": 1800,
     "conf": {"MON_START": 0, "MON_END": 100000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 10, "QP_MON_INTERVAL": 10},
     "cases": cases}
(Path(__file__).parent / "spec.yaml").write_text(yaml.safe_dump(d, sort_keys=False))
