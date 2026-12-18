#!/usr/bin/env python3
"""Writes spec.yaml of rc1-pronoia-rev (step 3, item 4: reverse-path delay, mechanism). One measured long flow
GPU 8 -> 0 (128 MiB, T-RO51_128g, same rail: GPU 8 -> ASW -> GPU 0) while k = 0, 1, 2, 4 other long flows send into
GPU 8 (rev1: GPU 0 -> 8, bidirectional pair; rev2 / rev4: GPU 16, 24 (, 32, 40) -> 8). The measured flow's ACKs leave
GPU 0 and wait at the ASW port towards GPU 8 behind those flows' data: SimAI, like the HPCC simulator (third.cc never
sets SwitchNode::AckHighPrio), gives ACKs priority only in the NIC, so in switches they share the data queue. No
platform change: the reverse delay is the reverse flows' own queue, as in bidirectional collectives (ring AllReduce,
All-to-All). Monitors and inputs as p0-s5-incast (scenario-plan 4.4 RC1, TR-mu; mechanism only).

    python3 simai/experiments/rc1-pronoia-rev/gen_spec.py law:0 m22:22 m27:27 m28:28 [--repeats 5]
    python3 simai/experiments/rc1-pronoia-rev/gen_spec.py m27:27 --set PRONOIA_OWD=1 --pronoia-only --suffix owd
    python3 simai/experiments/rc1-pronoia-rev/gen_spec.py law:0 m27:27 --set ACK_SWITCH_PRIO=1 --suffix ackprio
--set adds conf keys to the cases (PRONOIA_* only to Pronoia cases); --suffix is appended to the variant names.
"""
import argparse, yaml
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument("variants", nargs="+")
ap.add_argument("--repeats", type=int, default=5)
ap.add_argument("--pronoia-only", action="store_true")
ap.add_argument("--set", default="")
ap.add_argument("--suffix", default="")
a = ap.parse_args()
extra = dict(kv.split("=") for kv in a.set.split(",") if kv)
extra = {k: int(v) for k, v in extra.items()}
base_extra = {k: v for k, v in extra.items() if not k.startswith("PRONOIA_")}
sx = f"-{a.suffix}" if a.suffix else ""
cases = []
for e05 in (False, True):
    sfx = "-e05" if e05 else ""
    for k in ("rev0", "rev1", "rev2", "rev4"):
        common = {"topology": "topo/s1/T-RO51_128g", "flow_file": f"flows/{k}.txt"}
        for v in a.variants:
            name, _, fair = v.partition(":")
            cases.append({"name": f"{k}-{name}{sx}{sfx}", **common, "coflow_file": f"flows/coflow-{k}.txt",
                          "conf_files": ["configs/cc/pronoia-ecn-halfbdp.conf" if e05 else "configs/cc/pronoia.conf"],
                          "conf": {"PRONOIA_FAIR": int(fair), "PRONOIA_TRACE": 2, **extra}})
        for cc in () if a.pronoia_only else ("dcqcn", "timely", "hpcc"):
            cases.append({"name": f"{k}-{cc}{sx}{sfx}", **common,
                          "conf_files": [f"configs/cc/{cc}.conf"] + (["configs/cc/ecn-halfbdp.conf"] if e05 else []),
                          **({"conf": dict(base_extra)} if base_extra else {})})
d = {"id": "rc1-pronoia-rev", "conf_template": "configs/base.conf", "repeats": a.repeats, "env": {"AS_SEND_LAT": 3000},
     "workload": "workloads/generated/s5/idle_128g/workload.txt", "threads": 2, "timeout_s": 1800,
     "conf": {"MON_START": 0, "MON_END": 100000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 10, "QP_MON_INTERVAL": 10},
     "cases": cases}
(Path(__file__).parent / "spec.yaml").write_text(yaml.safe_dump(d, sort_keys=False))
print(len(cases), "cases")
