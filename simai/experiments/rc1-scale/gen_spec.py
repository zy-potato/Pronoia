#!/usr/bin/env python3
"""Writes spec.yaml of rc1-scale: TR-M x T-ToR at 512 and 256 GPUs and TR-D x T-ToR at 256 GPUs (256 added 2026-12-22 at the user's ask for 128/256/512/1024) (user 2026-12-21, extra experiment 6, scale-up; the user asked
not to be woken, the thread decides and README.md records it). Inputs as rc1-t5-fix / rc1-t5-base at 128 GPUs with the
512-GPU topology (SimAI-exp topo/s1/T-ToR_512g) and workload (workloads/generated/s3-train/tr-m_512g). HPCC-paper ECN.
First a timing run (pronoia_cp2, SEED 1); the rest is run only if the time and memory allow.
  trm-tor512-pronoia_cp2       Pronoia (PRONOIA_COLL_PRIOR 2, as every training run)
  trm-tor512-pronoia_cp2_pr0   closed loop only
  trm-tor512-<cc>              dcqcn, timely, hpcc (SimAI-E2E configs, not tuned)

    python3 simai/experiments/rc1-scale/gen_spec.py [--check]
"""
import argparse, importlib.util, yaml
from pathlib import Path
here = Path(__file__).parent
_s = importlib.util.spec_from_file_location("screen", here.parent / "rc1-t5-screen" / "gen_spec.py")
sc = importlib.util.module_from_spec(_s)
_s.loader.exec_module(sc)
def base(load, n):
    return {"topology": f"topo/s1/T-ToR_{n}g", "workload": f"workloads/generated/s3-train/tr-{load}_{n}g/workload.txt",
            "threads": 4, "timeout_s": 172800}


def cases():
    out = []
    for load, n in (("m", 512), ("m", 256), ("d", 256)):   # TR-M 512 first: the case names already run keep their place
        B = base(load, n)
        out += [{"name": f"tr{load}-tor{n}-pronoia_cp2", "conf_files": [sc.PN[""]], **B, "conf": {**sc.MON_TRAIN, "PRONOIA_COLL_PRIOR": 2}},
                {"name": f"tr{load}-tor{n}-pronoia_cp2_pr0", "conf_files": [sc.PN[""]], **B,
                 "conf": {**sc.MON_TRAIN, "PRONOIA_COLL_PRIOR": 2, "PRONOIA_PRIOR": 0}}]
        for cc in ("dcqcn", "timely", "hpcc"):
            out.append({"name": f"tr{load}-tor{n}-{cc}", "conf_files": [f"configs/cc/{cc}.conf"], **B, "conf": dict(sc.MON_TRAIN)})
    # Strong scaling (user 2026-12-23: total training work fixed). Total = the 512-GPU load (2,097,152 tokens):
    # 128 GPUs 4 sequences per GPU, 256 GPUs 2, 512 unchanged (tr-m_512g). Workloads committed in simai/workloads/.
    # Monitor window 3 s (the 128-GPU iteration can pass 1 s); monitors only record.
    for n in (128, 256):
        B = {**base("m", n), "workload": f"workloads/generated/s3-train/tr-m-strong_{n}g/workload.txt"}
        for cc in ("dcqcn", "hpcc"):
            out.append({"name": f"trm-strong{n}-{cc}", "conf_files": [f"configs/cc/{cc}.conf"], **B, "conf": {**sc.MON_TRAIN, "MON_END": 3000000}})
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    text = yaml.safe_dump({"id": "rc1-scale", "conf_template": "configs/base.conf", "repeats": 1, "env": {"AS_SEND_LAT": 3000},
                           "cases": cases()}, sort_keys=False)
    if a.check:
        same = (here / "spec.yaml").read_text() == text
        print("spec.yaml of rc1-scale is", "up to date" if same else "NOT the output of gen_spec.py"); raise SystemExit(0 if same else 1)
    (here / "spec.yaml").write_text(text); print(len(cases()), "cases")
