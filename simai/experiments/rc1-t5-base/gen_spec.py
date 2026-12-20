#!/usr/bin/env python3
"""Writes spec.yaml of rc1-t5-base: the three baselines (DCQCN, TIMELY, HPCC; SimAI-E2E configs/cc/<cc>.conf, not
modified, not tuned) rerun with their raw outputs kept, for the E2 comparisons that need more than SimAI-E2E's
summaries (per-collective CCT, FCT slowdown by flow size, TTFT/TPOT CDFs), and the 0.5 BDP training baselines (fix
plan E4). User approval 2026-12-20 (items 1-3). Inputs exactly as the batches they reproduce:
  train  trm-tor-<cc>[-e05], trd-tor-<cc>[-e05]   = p0-s5-train trm/trd-tor-ecmp-<cc> (T-ToR, static ECMP)   SEED 1-5
         trm-ro51-<cc>[-e05]                      = p0-s5-train trm-ro51-<cc> (no ECMP: SEED 1)
  infer  mb2rr-ro51-<cc>[-e05]                    = p0-s5-infer mb2-rr-<cc> / rc1-pronoia-base05 mb2-rr-<cc>-e05  SEED 1-5
-e05: configs/cc/ecn-halfbdp.conf after the baseline's file (as rc1-pronoia-base05). The HPCC-paper ECN runs must equal
SimAI-E2E's summaries (end, PFC, peak queue, CNPs); the -e05 mb2rr runs must equal rc1-pronoia-base05's.

    python3 simai/experiments/rc1-t5-base/gen_spec.py [--names paper|ro51|infer|e05] [--check]
"""
import argparse, yaml
from pathlib import Path
here = Path(__file__).parent
CCS = ("dcqcn", "timely", "hpcc")
MON_TRAIN = {"MON_START": 0, "MON_END": 1000000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 100, "QP_MON_INTERVAL": 1000}
MON_INFER = {"MON_START": 0, "MON_END": 1000000, "QLEN_MON_INTERVAL": 10, "BW_MON_INTERVAL": 100, "QP_MON_INTERVAL": 1000}


def files(cc, ecn):
    return [f"configs/cc/{cc}.conf"] + (["configs/cc/ecn-halfbdp.conf"] if ecn else [])


def cases():
    out = []
    for ecn in ("", "-e05"):
        for load, wl, topo, topo_dir in (("trm", "tr-m_128g", "tor", "T-ToR_128g"), ("trd", "tr-d_128g", "tor", "T-ToR_128g"),
                                         ("trm", "tr-m_128g", "ro51", "T-RO51_128g")):
            for cc in CCS:
                out.append({"name": f"{load}-{topo}-{cc}{ecn}", "conf_files": files(cc, ecn), "topology": f"topo/s1/{topo_dir}",
                            "workload": f"workloads/generated/s3-train/{wl}/workload.txt", "threads": 4, "timeout_s": 14400,
                            "conf": dict(MON_TRAIN)})
        for cc in CCS:
            out.append({"name": f"mb2rr-ro51-{cc}{ecn}", "conf_files": files(cc, ecn), "topology": "topo/s1/T-RO51_128g",
                        "workload": "workloads/generated/s5/idle_128g/workload.txt", "flow_file": "workloads/generated/s5/in-mb2/flow.txt",
                        "threads": 4, "timeout_s": 7200, "conf": dict(MON_INFER)})
    return out


GROUPS = {"paper": lambda n: not n.endswith("-e05") and "-tor-" in n,          # training x T-ToR, HPCC-paper ECN, 5 SEEDs
          "ro51": lambda n: n.startswith("trm-ro51-"),                          # both ECN, SEED 1
          "infer": lambda n: n.startswith("mb2rr-"),                            # both ECN, 5 SEEDs
          "e05": lambda n: n.endswith("-e05") and "-tor-" in n}                 # training x T-ToR, 0.5 BDP, 5 SEEDs

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--names", choices=list(GROUPS))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    cs = cases()
    if a.names:
        print(",".join(c["name"] for c in cs if GROUPS[a.names](c["name"])))
        raise SystemExit(0)
    text = yaml.safe_dump({"id": "rc1-t5-base", "conf_template": "configs/base.conf", "repeats": 5,
                           "env": {"AS_SEND_LAT": 3000}, "cases": cs}, sort_keys=False)
    if a.check:
        same = (here / "spec.yaml").read_text() == text
        print("spec.yaml of rc1-t5-base is", "up to date" if same else "NOT the output of gen_spec.py")
        raise SystemExit(0 if same else 1)
    (here / "spec.yaml").write_text(text)
    n = {g: sum(f(c["name"]) for c in cs) for g, f in GROUPS.items()}
    print(len(cs), "cases;", n, "->", 5 * (n["paper"] + n["infer"] + n["e05"]) + n["ro51"], "runs")
