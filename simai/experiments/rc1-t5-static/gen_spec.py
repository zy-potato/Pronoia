#!/usr/bin/env python3
"""Writes spec.yaml of rc1-t5-static: the "baseline + static C/N start" control asked for on 2026-12-20 (user approval:
"加，补跑后跑"). It answers whether an operator who knows N could get Pronoia's Incast result by hand: DCQCN and HPCC
(SimAI-E2E configs/cc/<cc>.conf, not modified, not tuned) with one new default-off key, INIT_RATE_N = N, which starts
every new QP at C / N instead of line rate and changes nothing else (the CC raises or lowers the rate from there).
INIT_RATE_N lives on the pronoia branches (SimAI-Sender common.h, ns-3 rdma-hw.cc AddQueuePair); 0 = unchanged.

Cases: the 12 TR-mu cases of p0-s5-incast / rc1-t5-fix (T-RO51 same rail N = 4, 8, 15; T-ToR cross rack N = 16, 32, 64;
4 and 16 MiB) x {dcqcn, hpcc} x both ECN configurations (HPCC-paper maps, and -e05 = configs/cc/ecn-halfbdp.conf after
the baseline's file, as rc1-pronoia-base05), SEED 1-5: 48 cases, 240 runs. Inputs and monitors as rc1-t5-fix's TR-mu
cases. Name: inc<N>x<S>m-<topo>-<cc>_cn[-e05] (_cn = static C/N start). The baselines at line rate are p0-s5-incast
(HPCC-paper ECN) and rc1-pronoia-base05 (-e05); Pronoia with and without the prior is rc1-t5-fix / rc1-t5-ablate.

    python3 simai/experiments/rc1-t5-static/gen_spec.py [--check]
"""
import argparse, importlib.util, yaml
from pathlib import Path
here = Path(__file__).parent
_s = importlib.util.spec_from_file_location("fix", here.parent / "rc1-t5-fix" / "gen_spec.py")
fx = importlib.util.module_from_spec(_s)
_s.loader.exec_module(fx)
sc = fx.sc
CCS = ("dcqcn", "hpcc")


def cases():
    out = []
    for topo, topo_dir, n in fx.INCAST:
        for size in (4, 16):
            for cc in CCS:
                for ecn in fx.ECNS:
                    out.append({"name": f"inc{n}x{size}m-{topo}-{cc}_cn{ecn}",
                                "conf_files": [f"configs/cc/{cc}.conf"] + (["configs/cc/ecn-halfbdp.conf"] if ecn else []),
                                "topology": f"topo/s1/{topo_dir}", "workload": sc.IDLE,
                                "flow_file": f"{sc.S5}/incast-{topo}-n{n}-{size}m/flow.txt", "threads": 2,
                                "timeout_s": 1800, "conf": {**sc.MON_INCAST, "INIT_RATE_N": n}})
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    cs = cases()
    text = yaml.safe_dump({"id": "rc1-t5-static", "conf_template": "configs/base.conf", "repeats": 5,
                           "env": {"AS_SEND_LAT": 3000}, "cases": cs}, sort_keys=False)
    if a.check:
        same = (here / "spec.yaml").read_text() == text
        print("spec.yaml of rc1-t5-static is", "up to date" if same else "NOT the output of gen_spec.py")
        raise SystemExit(0 if same else 1)
    (here / "spec.yaml").write_text(text)
    print(len(cs), "cases ->", 5 * len(cs), "runs")
