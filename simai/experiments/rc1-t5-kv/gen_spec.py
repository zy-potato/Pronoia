#!/usr/bin/env python3
"""Writes spec.yaml of rc1-t5-kv: diagnosis of the T5 screening's two open findings (reports/2026-12-19-t5-prune-plan.md
section 4, K1-K3; user 2026-12-19: proceed without per-step approval).

  --group k1   mb2rr x T-RO51 x HPCC-paper ECN, SEED 1, PRONOIA_TRACE 2: why the window slows KV transfers
  --group k2   join4-tor x T-ToR x HPCC-paper ECN, PRONOIA_TRACE 2 (run with --repeats 2-2): why win1_f30 does not converge
  --group ref  one join4-tor run of each --variants with PRONOIA_TRACE 2 for simai/tests/ref_vs_trace.py (--repeats 2-2)
  --group k3   fix candidates (--variants) on mb2rr-ro51 and trm-tor (both ECN; --jobs 1); their micro cases (join4-tor
               included) run as rc1-t5-screen's S1 groups

Variants: pronoia[_win<W>][_f<F>] as in rc1-t5-screen. Inputs as rc1-t5-screen (mb2rr as p0-s5-infer, join4-tor as
rc1-pronoia-fair, TR-M as p0-s5-train; scenario-plan 4.4, RC1), so runs pair with its batches.

    python3 simai/experiments/rc1-t5-kv/gen_spec.py --group k1 && deploy/run.sh rc1-t5-kv --jobs 2 --tag k1
    python3 simai/experiments/rc1-t5-kv/gen_spec.py --group k2 && deploy/run.sh rc1-t5-kv --jobs 2 --repeats 2-2 --tag k2
    python3 simai/experiments/rc1-t5-kv/gen_spec.py --group k3 --variants pronoia_win4_f33,pronoia_win1_f33
    deploy/run.sh rc1-t5-kv --jobs 1 --tag k3
    python3 simai/experiments/rc1-t5-screen/gen_spec.py --group s1tor --variants pronoia_win4_f33,pronoia_win1_f33
    deploy/run.sh rc1-t5-screen --jobs 2 --tag k3tor       (likewise s1ro51, --tag k3ro51)
"""
import argparse, yaml
from pathlib import Path
F, S5 = "../rc1-pronoia-fair/flows", "workloads/generated/s5"
PN = {"": "configs/cc/pronoia.conf", "-e05": "configs/cc/pronoia-ecn-halfbdp.conf"}
MON_INCAST = {"MON_START": 0, "MON_END": 100000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 10, "QP_MON_INTERVAL": 10}
MON_INFER = {"MON_START": 0, "MON_END": 1000000, "QLEN_MON_INTERVAL": 10, "BW_MON_INTERVAL": 100, "QP_MON_INTERVAL": 1000}
MON_TRAIN = {"MON_START": 0, "MON_END": 1000000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 100, "QP_MON_INTERVAL": 1000}
IDLE = f"{S5}/idle_128g/workload.txt"


def variant(name):
    keys = {}
    for part in name.split("_")[1:]:
        keys["PRONOIA_WIN" if part.startswith("win") else "PRONOIA_FAIR"] = int(part[3:] if part.startswith("win") else part[1:])
    return keys


def mb2rr(v, ecn, extra):
    return {"name": f"mb2rr-ro51-{v}{ecn}", "conf_files": [PN[ecn]], "topology": "topo/s1/T-RO51_128g", "workload": IDLE,
            "flow_file": f"{S5}/in-mb2/flow.txt", "coflow_file": f"{S5}/in-mb2/coflows.txt", "threads": 2,
            "timeout_s": 7200, "conf": {**MON_INFER, **variant(v), **extra}}


def join4(v, ecn, extra):
    return {"name": f"join4-tor-{v}{ecn}", "conf_files": [PN[ecn]], "topology": "topo/s1/T-ToR_128g", "workload": IDLE,
            "flow_file": f"{F}/tor-join4.txt", "threads": 2, "timeout_s": 1800, "conf": {**MON_INCAST, **variant(v), **extra}}


def trm(v, ecn):
    return {"name": f"trm-tor-{v.replace('pronoia', 'pronoia_cp2', 1)}{ecn}", "conf_files": [PN[ecn]],
            "topology": "topo/s1/T-ToR_128g", "workload": "workloads/generated/s3-train/tr-m_128g/workload.txt",
            "threads": 4, "timeout_s": 14400, "conf": {**MON_TRAIN, "PRONOIA_COLL_PRIOR": 2, **variant(v)}}


ap = argparse.ArgumentParser()
ap.add_argument("--group", required=True, choices=("k1", "k2", "ref", "k3"))
ap.add_argument("--variants", default="pronoia,pronoia_win1_f30")
a = ap.parse_args()
vs, T2 = a.variants.split(","), {"PRONOIA_TRACE": 2}
if a.group == "k1":
    cases = [mb2rr(v, "", T2) for v in vs]
elif a.group in ("k2", "ref"):
    cases = [join4(v, "", T2) for v in vs]
else:
    cases = [mb2rr(v, e, {}) for v in vs for e in ("", "-e05")] + [trm(v, e) for v in vs for e in ("", "-e05")]
d = {"id": "rc1-t5-kv", "conf_template": "configs/base.conf", "repeats": 1, "env": {"AS_SEND_LAT": 3000}, "cases": cases}
(Path(__file__).parent / "spec.yaml").write_text(yaml.safe_dump(d, sort_keys=False))
print(len(cases), "cases")
