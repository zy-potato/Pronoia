#!/usr/bin/env python3
"""Writes spec.yaml of rc1-pronoia-t5 (T5: the prior of collective messages). Inputs exactly as SimAI-E2E's p0-s5-train
(docs/s5-matrix.md 4.1, 4.2; scenario-plan.md 4.4, RC1 main scenario TR-M): TR-M (DeepSeek-V3 MoE layers, DeepEP-style
EP All-to-All) and TR-D (Llama 3 70B, DP ReduceScatter/AllGather rings) on T-ToR_128g (ECMP) and T-RO51_128g,
AS_SEND_LAT 3000, monitors QLEN 1 / BW 100 / QP 1000 us up to 1 s.

    python3 simai/experiments/rc1-pronoia-t5/gen_spec.py [--cases trm-tor,trd-tor,trm-ro51[:1+2]] [--ecn paper,e05]
        [--coll 0,1,2] [--trace 2] [--baseline trm-ro51-dcqcn,...] [--repeats 1]

Case names: <case>-c<PRONOIA_COLL_PRIOR>[-e05] for Pronoia (defaults PRONOIA_FAIR 29, PRONOIA_OWD 1), and
<case>-<cc> for a baseline rerun (configs/cc/<cc>.conf of SimAI-E2E, compared with p0-s5-train byte by byte).
"""
import argparse, yaml
from pathlib import Path
CASES = {"trm-tor": ("T-ToR_128g", "tr-m_128g"), "trd-tor": ("T-ToR_128g", "tr-d_128g"),
         "trm-ro51": ("T-RO51_128g", "tr-m_128g"), "trd-ro51": ("T-RO51_128g", "tr-d_128g")}
ap = argparse.ArgumentParser()
ap.add_argument("--cases", default="trm-tor,trd-tor,trm-ro51")
ap.add_argument("--ecn", default="paper,e05", help="paper (HPCC-paper maps), e05 (K_min 0.5 BDP), or both")
ap.add_argument("--coll", default="0,1,2", help="PRONOIA_COLL_PRIOR values")
ap.add_argument("--trace", type=int, default=0)
ap.add_argument("--baseline", default="", help="baseline cases to rerun, <case>-<dcqcn|timely|hpcc>")
ap.add_argument("--repeats", type=int, default=1)
a = ap.parse_args()
cases = []
for item in filter(None, a.cases.split(",")):
    name, _, colls = item.partition(":")    # <case>[:<coll>+<coll>...]: PRONOIA_COLL_PRIOR values for this case only
    topo, wl = CASES[name]
    for ecn in a.ecn.split(","):
        conf_file = "configs/cc/pronoia.conf" if ecn == "paper" else "configs/cc/pronoia-ecn-halfbdp.conf"
        for coll in map(int, (colls.replace("+", ",") or a.coll).split(",")):
            conf = {"PRONOIA_COLL_PRIOR": coll, **({"PRONOIA_TRACE": a.trace} if a.trace else {})}
            cases.append({"name": f"{name}-c{coll}{'' if ecn == 'paper' else '-e05'}", "conf_files": [conf_file],
                          "topology": f"topo/s1/{topo}", "workload": f"workloads/generated/s3-train/{wl}/workload.txt",
                          "conf": conf})
for b in filter(None, a.baseline.split(",")):
    name, cc = b.rsplit("-", 1)
    topo, wl = CASES[name]
    cases.append({"name": b, "conf_files": [f"configs/cc/{cc}.conf"], "topology": f"topo/s1/{topo}",
                  "workload": f"workloads/generated/s3-train/{wl}/workload.txt"})
d = {"id": "rc1-pronoia-t5", "conf_template": "configs/base.conf", "repeats": a.repeats, "env": {"AS_SEND_LAT": 3000},
     "threads": 4, "timeout_s": 14400,
     "conf": {"MON_START": 0, "MON_END": 1000000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 100, "QP_MON_INTERVAL": 1000},
     "cases": cases}
(Path(__file__).parent / "spec.yaml").write_text(yaml.safe_dump(d, sort_keys=False))
print(len(cases), "cases")
