#!/usr/bin/env python3
"""Writes spec.yaml of rc1-t5-screen: the small screening of the T5 fix plan C candidates (user 2026-12-18: screen the
candidates broadly in small runs, then run the full E2 only for the best). All variants include A (PRONOIA_TX_TS 1) and
B (B = S keeps the loop state), the build's defaults.

Candidates, full factorial (16): window PRONOIA_WIN 0 / 1 (C1, OSCAR window + reverse correction) / 2 (C1-c, no BDP
floor) / 3 (C1-b, HPCC-like R T0) x law PRONOIA_FAIR 29 (m29) / 30 (C3-b) / 31 (C3-b + C2) / 32 (C3-a).
Variant names: pronoia[_win<W>][_f<F>] (pronoia = WIN 0, FAIR 29, the build's default).

  --group s1tor   micro, T-ToR (ECMP: 5 SEEDs): rtt-tor, rtt4-tor, join4-tor, inc16x4m-tor, inc64x4m-tor
  --group s1ro51  micro, T-RO51 same rail (no ECMP: results do not depend on the SEED, 1 SEED): stagger0/300/1234,
                  rtt (cross-rail, mechanism only), join, rail3, inc4x4m, rev1/2/4
  --group s2      real loads, SEED 1 (paired comparison): trm-tor (both ECN), trd-tor (HPCC-paper ECN), mb2rr-ro51
                  (both ECN) for the variants given with --variants (PRONOIA_COLL_PRIOR 2 for the training loads)

Inputs as the batches they are compared with: the micro cases as rc1-pronoia-conv / rc1-pronoia-fair (flows in
../rc1-pronoia-fair/flows, S5 incast flows) and rc1-pronoia-rev (../rc1-pronoia-rev/flows), monitors as p0-s5-incast;
training as p0-s5-train / rc1-pronoia-t5; mb2rr as p0-s5-infer / rc1-pronoia-infer (scenario-plan 4.4, RC1).

    python3 simai/experiments/rc1-t5-screen/gen_spec.py --group s1tor  && deploy/run.sh rc1-t5-screen --jobs 2 --tag s1tor
    python3 simai/experiments/rc1-t5-screen/gen_spec.py --group s1ro51 && deploy/run.sh rc1-t5-screen --jobs 2 --tag s1ro51
    python3 simai/experiments/rc1-t5-screen/gen_spec.py --group s2 --variants pronoia,pronoia_win1_f30,...
    deploy/run.sh rc1-t5-screen --jobs 1 --tag s2
    python3 simai/analysis/t5_screen.py <batch> ...
"""
import argparse, itertools, yaml
from pathlib import Path
F, R, S5 = "../rc1-pronoia-fair/flows", "../rc1-pronoia-rev/flows", "workloads/generated/s5"
PN = {"": "configs/cc/pronoia.conf", "-e05": "configs/cc/pronoia-ecn-halfbdp.conf"}
MON_INCAST = {"MON_START": 0, "MON_END": 100000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 10, "QP_MON_INTERVAL": 10}
MON_INFER = {"MON_START": 0, "MON_END": 1000000, "QLEN_MON_INTERVAL": 10, "BW_MON_INTERVAL": 100, "QP_MON_INTERVAL": 1000}
MON_TRAIN = {"MON_START": 0, "MON_END": 1000000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 100, "QP_MON_INTERVAL": 1000}
IDLE = f"{S5}/idle_128g/workload.txt"
MICRO = {  # name: (topology, flow file, coflow file or None); old names in rc1-pronoia-conv: see docs/naming.md
    "rtt-tor": ("T-ToR_128g", f"{F}/tor-rtt.txt", f"{F}/coflow-pair.txt"),
    "rtt4-tor": ("T-ToR_128g", f"{F}/tor-rtt4.txt", f"{F}/coflow-4.txt"),
    "join4-tor": ("T-ToR_128g", f"{F}/tor-join4.txt", None),
    "inc16x4m-tor": ("T-ToR_128g", f"{S5}/incast-tor-n16-4m/flow.txt", None),
    "inc64x4m-tor": ("T-ToR_128g", f"{S5}/incast-tor-n64-4m/flow.txt", None),
    "stagger0-ro51": ("T-RO51_128g", f"{F}/stagger0.txt", f"{F}/coflow-pair.txt"),
    "stagger300-ro51": ("T-RO51_128g", f"{F}/stagger300.txt", f"{F}/coflow-pair.txt"),
    "stagger1234-ro51": ("T-RO51_128g", f"{F}/stagger1234.txt", f"{F}/coflow-pair.txt"),
    "rtt-ro51": ("T-RO51_128g", f"{F}/rtt.txt", f"{F}/coflow-pair.txt"),
    "join-ro51": ("T-RO51_128g", f"{F}/join.txt", None),
    "rail3-ro51": ("T-RO51_128g", f"{F}/rail3.txt", f"{F}/coflow-3.txt"),
    "inc4x4m-ro51": ("T-RO51_128g", f"{S5}/incast-ro51-n4-4m/flow.txt", None),
    "rev1-ro51": ("T-RO51_128g", f"{R}/rev1.txt", f"{R}/coflow-rev1.txt"),
    "rev2-ro51": ("T-RO51_128g", f"{R}/rev2.txt", f"{R}/coflow-rev2.txt"),
    "rev4-ro51": ("T-RO51_128g", f"{R}/rev4.txt", f"{R}/coflow-rev4.txt"),
}


def variant(name):
    """pronoia[_win<W>][_f<F>][_a<ABL>][_noprior] -> conf keys"""
    keys = {}
    for part in name.split("_")[1:]:
        if part.startswith("win"):
            keys["PRONOIA_WIN"] = int(part[3:])
        elif part.startswith("f"):
            keys["PRONOIA_FAIR"] = int(part[1:])
        elif part.startswith("a"):
            keys["PRONOIA_ABL"] = int(part[1:])
        elif part == "noprior":
            keys["PRONOIA_PRIOR"] = 0
        else:
            raise SystemExit(f"unknown variant key {part}")
    return keys


ALL = ["pronoia" + (f"_win{w}" if w else "") + (f"_f{f}" if f != 29 else "")
       for w, f in itertools.product((0, 1, 2, 3), (29, 30, 31, 32))]


def cases(group, vs):
    """(cases, repeats) of a group for the variants vs (also used by rc1-t5-prune)"""
    cases = []
    if group.startswith("s1"):
        for v in vs:
            for ecn in ("", "-e05"):
                for name, (topo, flow, coflow) in MICRO.items():
                    if name.endswith("-tor") != (group == "s1tor"):
                        continue
                    c = {"name": f"{name}-{v}{ecn}", "conf_files": [PN[ecn]], "topology": f"topo/s1/{topo}",
                         "workload": IDLE, "flow_file": flow, "threads": 2, "timeout_s": 1800,
                         "conf": {**MON_INCAST, **variant(v)}}
                    if coflow:
                        c["coflow_file"] = coflow
                    cases.append(c)
        repeats = 5 if group == "s1tor" else 1
    else:
        for v in vs:
            cp = {"PRONOIA_COLL_PRIOR": 2, **variant(v)}
            suffix = v.replace("pronoia", "pronoia_cp2", 1)
            for load, wl, ecns in (("trm", "tr-m_128g", ("", "-e05")), ("trd", "tr-d_128g", ("",))):
                for ecn in ecns:
                    cases.append({"name": f"{load}-tor-{suffix}{ecn}", "conf_files": [PN[ecn]], "topology": "topo/s1/T-ToR_128g",
                                  "workload": f"workloads/generated/s3-train/{wl}/workload.txt", "threads": 4,
                                  "timeout_s": 14400, "conf": {**MON_TRAIN, **cp}})
            for ecn in ("", "-e05"):
                cases.append({"name": f"mb2rr-ro51-{v}{ecn}", "conf_files": [PN[ecn]], "topology": "topo/s1/T-RO51_128g",
                              "workload": IDLE, "flow_file": f"{S5}/in-mb2/flow.txt", "coflow_file": f"{S5}/in-mb2/coflows.txt",
                              "threads": 2, "timeout_s": 7200, "conf": {**MON_INFER, **variant(v)}})
        repeats = 1
    return cases, repeats


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", required=True, choices=("s1tor", "s1ro51", "s2"))
    ap.add_argument("--variants", default=",".join(ALL))
    a = ap.parse_args()
    cs, repeats = cases(a.group, a.variants.split(","))
    d = {"id": "rc1-t5-screen", "conf_template": "configs/base.conf", "repeats": repeats, "env": {"AS_SEND_LAT": 3000},
         "cases": cs}
    (Path(__file__).parent / "spec.yaml").write_text(yaml.safe_dump(d, sort_keys=False))
    print(len(cs), "cases,", repeats, "SEED(s) each")
