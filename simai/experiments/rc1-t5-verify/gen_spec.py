#!/usr/bin/env python3
"""Writes spec.yaml of rc1-t5-verify (T5 fix plan A-D, reports/2026-12-18-t5-fix-plan.md section 6: E1a, E1b).
Every case keeps the inputs and monitors of the batch it is compared with (incast cases as rc1-pronoia-incast /
p0-s5-incast, mb2rr as rc1-pronoia-infer / p0-s5-infer, training as rc1-pronoia-t5 / p0-s5-train, rev as
rc1-pronoia-rev), so one spec holds them all with per-case monitor settings.

    python3 simai/experiments/rc1-t5-verify/gen_spec.py
    deploy/run.sh rc1-t5-verify --only <cases> [--repeats n]

E1a (A, PRONOIA_TX_TS): the three cases of deploy/expected.txt with PRONOIA_TX_TS 0 (must give the fingerprints from
before A) and TR-M x T-RO51 with the new default (iteration time predicted = DCQCN's 119.561 ms).
E1b (keys of B, C, D): one PRONOIA_TRACE 2 run for simai/tests/ref_vs_trace.py and the reverse-delay cases with the
window (rev1/2/4 x both ECN, 5 SEEDs).
"""
import yaml
from pathlib import Path
S5 = "workloads/generated/s5"
REV = "../rc1-pronoia-rev/flows"
PN = {"": "configs/cc/pronoia.conf", "-e05": "configs/cc/pronoia-ecn-halfbdp.conf"}
MON_INCAST = {"MON_START": 0, "MON_END": 100000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 10, "QP_MON_INTERVAL": 10}
MON_INFER = {"MON_START": 0, "MON_END": 1000000, "QLEN_MON_INTERVAL": 10, "BW_MON_INTERVAL": 100, "QP_MON_INTERVAL": 1000}
MON_TRAIN = {"MON_START": 0, "MON_END": 1000000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 100, "QP_MON_INTERVAL": 1000}
IDLE = f"{S5}/idle_128g/workload.txt"


def incast(name, topo, flows, ecn, conf):
    return {"name": name, "conf_files": [PN[ecn]], "topology": f"topo/s1/{topo}", "workload": IDLE,
            "flow_file": f"{S5}/{flows}/flow.txt", "threads": 2, "timeout_s": 1800, "conf": {**MON_INCAST, **conf}}


def train(name, topo, wl, ecn, conf):
    return {"name": name, "conf_files": [PN[ecn]], "topology": f"topo/s1/{topo}",
            "workload": f"workloads/generated/s3-train/{wl}/workload.txt", "threads": 4, "timeout_s": 14400,
            "conf": {**MON_TRAIN, **conf}}


cases = [
    # E1a: PRONOIA_TX_TS 0 reproduces deploy/expected.txt from before A (12d4e841e99de52a, e96baf54245c8ef2, 13f61f4dbf5b7f0c)
    incast("inc64x4m-tor-pronoia_tx0", "T-ToR_128g", "incast-tor-n64-4m", "", {"PRONOIA_TX_TS": 0}),
    incast("inc8x16m-ro51-pronoia_tx0-e05", "T-RO51_128g", "incast-ro51-n8-16m", "-e05", {"PRONOIA_TX_TS": 0}),
    {"name": "mb2rr-ro51-pronoia_tx0-e05", "conf_files": [PN["-e05"]], "topology": "topo/s1/T-RO51_128g",
     "workload": IDLE, "flow_file": f"{S5}/in-mb2/flow.txt", "coflow_file": f"{S5}/in-mb2/coflows.txt",
     "threads": 2, "timeout_s": 7200, "conf": {**MON_INFER, "PRONOIA_TX_TS": 0}},
    # E1a: the new default on TR-M x T-RO51 (as rc1-pronoia-t5 trm-ro51-c0)
    train("trm-ro51-pronoia", "T-RO51_128g", "tr-m_128g", "", {}),
    # E1b: ref_vs_trace.py on one run covering B (cp2), C1 (window), C2 + C3-b (PRONOIA_FAIR 31)
    train("trm-tor-pronoia_cp2_f31_win1-trace2", "T-ToR_128g", "tr-m_128g", "",
          {"PRONOIA_COLL_PRIOR": 2, "PRONOIA_FAIR": 31, "PRONOIA_WIN": 1, "PRONOIA_TRACE": 2}),
]
# E1b: reverse-path delay with the window (C1's known risk), as rc1-pronoia-rev-t4formal (rev<k>-t4[-e05])
for ecn in ("", "-e05"):
    for k in ("rev1", "rev2", "rev4"):
        cases.append({"name": f"{k}-ro51-pronoia_win1{ecn}", "conf_files": [PN[ecn]], "topology": "topo/s1/T-RO51_128g",
                      "workload": IDLE, "flow_file": f"{REV}/{k}.txt", "coflow_file": f"{REV}/coflow-{k}.txt",
                      "threads": 2, "timeout_s": 1800,
                      "conf": {**MON_INCAST, "PRONOIA_FAIR": 29, "PRONOIA_TRACE": 2, "PRONOIA_WIN": 1}})
d = {"id": "rc1-t5-verify", "conf_template": "configs/base.conf", "repeats": 1, "env": {"AS_SEND_LAT": 3000},
     "cases": cases}
(Path(__file__).parent / "spec.yaml").write_text(yaml.safe_dump(d, sort_keys=False))
print(len(cases), "cases")
