#!/usr/bin/env python3
"""Writes spec.yaml of rc1-sens: sensitivity of the closed loop to its four constants (user 2026-12-21, extra experiment
4; the user asked not to be woken, choices made by the thread and listed in README.md). One at a time, around the law's
values (docs: W = RTT0 / 2, 3 ACKs per batch, a = 0.001, D <= RTT_max / 2), keys PRONOIA_W, PRONOIA_N_MIN, PRONOIA_A,
PRONOIA_D_FRAC (default-off, SimAI-Sender / ns-3 pronoia branch; check.sh identical with the defaults):
  def       the law                     w25 / w100   W = 0.25 / 1.0 RTT0
  n2 / n5   2 / 5 ACKs per batch        a05 / a20    a = 0.0005 / 0.002
  d25 / d75 D <= 0.25 / 0.75 RTT_max
Closed loop only (PRONOIA_PRIOR 0): the loop is the paper's main contribution and the prior would set the incast rates
itself. HPCC-paper ECN maps (pronoia.conf). Scenarios:
  incast  tor-n16-4m, tor-n64-4m, ro51-n8-4m (S5 flow files, as rc1-t5-fix)          SEED 1-5
  conv    tor-rtt4, tor-join4, tor-burst (flow files of rc1-conv)                     SEED 1-5
  train   TR-M x T-ToR (PRONOIA_COLL_PRIOR 2 is moot with the prior off)            SEED 1
9 variants: 9 x 6 x 5 = 270 small runs + 9 training runs.

    python3 simai/experiments/rc1-sens/gen_spec.py [--names small|train] [--check]
"""
import argparse, importlib.util, yaml
from pathlib import Path
here = Path(__file__).parent
_s = importlib.util.spec_from_file_location("screen", here.parent / "rc1-t5-screen" / "gen_spec.py")
sc = importlib.util.module_from_spec(_s)
_s.loader.exec_module(sc)
VARIANTS = {"def": {}, "w25": {"PRONOIA_W": 0.25}, "w100": {"PRONOIA_W": 1.0}, "n2": {"PRONOIA_N_MIN": 2},
            "n5": {"PRONOIA_N_MIN": 5}, "a05": {"PRONOIA_A": 0.0005}, "a20": {"PRONOIA_A": 0.002},
            "d25": {"PRONOIA_D_FRAC": 0.25}, "d75": {"PRONOIA_D_FRAC": 0.75}}
INCAST = (("tor-n16-4m", "T-ToR_128g"), ("tor-n64-4m", "T-ToR_128g"), ("ro51-n8-4m", "T-RO51_128g"))
CONV = (("tor-rtt4", "T-ToR_128g"), ("tor-join4", "T-ToR_128g"), ("tor-burst", "T-ToR_128g"))


def cases():
    out = []
    for v, keys in VARIANTS.items():
        conf = {"PRONOIA_PRIOR": 0, **keys}
        for name, topo in INCAST:
            out.append({"name": f"{name}-{v}", "conf_files": [sc.PN[""]], "topology": f"topo/s1/{topo}", "workload": sc.IDLE,
                        "flow_file": f"{sc.S5}/incast-{name}/flow.txt", "threads": 2, "timeout_s": 1800,
                        "conf": {**sc.MON_INCAST, **conf}})
        for name, topo in CONV:
            out.append({"name": f"{name}-{v}", "conf_files": [sc.PN[""]], "topology": f"topo/s1/{topo}", "workload": sc.IDLE,
                        "flow_file": f"flows/{name}.txt", "threads": 2, "timeout_s": 1800,
                        "conf": {**sc.MON_INCAST, **conf}})
        out.append({"name": f"trm-tor-{v}", "conf_files": [sc.PN[""]], "topology": "topo/s1/T-ToR_128g",
                    "workload": "workloads/generated/s3-train/tr-m_128g/workload.txt", "threads": 4, "timeout_s": 14400,
                    "conf": {**sc.MON_TRAIN, "PRONOIA_COLL_PRIOR": 2, **conf}})
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--names", choices=("small", "train"))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    cs = cases()
    if a.names:
        print(",".join(c["name"] for c in cs if c["name"].startswith("trm-") == (a.names == "train")))
        raise SystemExit(0)
    text = yaml.safe_dump({"id": "rc1-sens", "conf_template": "configs/base.conf", "repeats": 5, "env": {"AS_SEND_LAT": 3000},
                           "cases": cs}, sort_keys=False)
    if a.check:
        same = (here / "spec.yaml").read_text() == text
        print("spec.yaml of rc1-sens is", "up to date" if same else "NOT the output of gen_spec.py")
        raise SystemExit(0 if same else 1)
    (here / "spec.yaml").write_text(text)
    print(len(cs), "cases")
