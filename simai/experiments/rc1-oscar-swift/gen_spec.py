#!/usr/bin/env python3
"""Writes spec.yaml of rc1-oscar-swift: the new baselines OSCAR (CC_MODE 13) and Swift (CC_MODE 14, base target 25 us
and 6.25 us) on the E2 scenarios, from the review branch pronoia-oscar-swift (user 2026-12-21: run from the review
branch, Swift both targets; not merged). Configs simai/configs/oscar.conf, swift.conf (not tuned); -e05 adds
configs/cc/ecn-halfbdp.conf after them, as rc1-t5-base. Inputs and monitors as rc1-t5-fix (Pronoia) and rc1-t5-base
(baselines) for the same scenario. Groups:
  incast   TR-mu, the 12 cases x both ECN, SEED 1-5                      (approved)
  trm-tor  TR-M x T-ToR, both ECN, SEED 1-5                              (approved)
  trd-tor  TR-D x T-ToR, both ECN, SEED 1-5                              (approved 2026-12-21)
  trm-ro51 TR-M x T-RO51, both ECN, SEED 1 (no ECMP)                     (approved 2026-12-21)
  infer    IN-128 mb2-rr x T-RO51, both ECN, SEED 1-5                    (approved 2026-12-21)
  scale    OSCAR only, TR-M and TR-D x T-ToR at 256 GPUs and TR-M at 512 (added 2026-12-22), HPCC-paper ECN, SEED 1 first (user 2026-12-22: 128/256/512/1024
           as an extension, 256 maybe as the main size; Swift dropped)

    python3 simai/experiments/rc1-oscar-swift/gen_spec.py [--names GROUP] [--check]
"""
import argparse, importlib.util, yaml
from pathlib import Path
here = Path(__file__).parent
_s = importlib.util.spec_from_file_location("fix", here.parent / "rc1-t5-fix" / "gen_spec.py")
fx = importlib.util.module_from_spec(_s)
_s.loader.exec_module(fx)
sc = fx.sc
_b = importlib.util.spec_from_file_location("base", here.parent / "rc1-t5-base" / "gen_spec.py")
bs = importlib.util.module_from_spec(_b)
_b.loader.exec_module(bs)
# variant -> (config file, extra keys)
CCS = {"oscar": ("configs/cc/oscar.conf", {}), "swift25": ("configs/cc/swift.conf", {}),
       "swift6": ("configs/cc/swift.conf", {"SWIFT_BASE_TARGET_NS": 6250})}


def files(cc, ecn):
    return [CCS[cc][0]] + (["configs/cc/ecn-halfbdp.conf"] if ecn else [])


def cases():
    out = []
    for topo, topo_dir, n in fx.INCAST:
        for size in (4, 16):
            for cc in CCS:
                for ecn in fx.ECNS:
                    out.append({"name": f"inc{n}x{size}m-{topo}-{cc}{ecn}", "conf_files": files(cc, ecn),
                                "topology": f"topo/s1/{topo_dir}", "workload": sc.IDLE,
                                "flow_file": f"{sc.S5}/incast-{topo}-n{n}-{size}m/flow.txt", "threads": 2,
                                "timeout_s": 1800, "conf": {**sc.MON_INCAST, **CCS[cc][1]}})
    for load, wl, topo, topo_dir in (("trm", "tr-m_128g", "tor", "T-ToR_128g"), ("trd", "tr-d_128g", "tor", "T-ToR_128g"),
                                     ("trm", "tr-m_128g", "ro51", "T-RO51_128g")):
        for cc in CCS:
            for ecn in fx.ECNS:
                out.append({"name": f"{load}-{topo}-{cc}{ecn}", "conf_files": files(cc, ecn), "topology": f"topo/s1/{topo_dir}",
                            "workload": f"workloads/generated/s3-train/{wl}/workload.txt", "threads": 4, "timeout_s": 14400,
                            "conf": {**bs.MON_TRAIN, **CCS[cc][1]}})
    for load, n in (("trm", 256), ("trd", 256), ("trm", 512)):
        out.append({"name": f"{load}-tor{n}-oscar", "conf_files": files("oscar", ""), "topology": f"topo/s1/T-ToR_{n}g",
                    "workload": f"workloads/generated/s3-train/tr-{load[2]}_{n}g/workload.txt", "threads": 4,
                    "timeout_s": 172800, "conf": dict(bs.MON_TRAIN)})
    for n in (128, 256):   # strong scaling (user 2026-12-23): total = the 512-GPU load; 128 GPUs 4 sequences per GPU, 256 GPUs 2
        out.append({"name": f"trm-strong{n}-oscar", "conf_files": files("oscar", ""), "topology": f"topo/s1/T-ToR_{n}g",
                    "workload": f"workloads/generated/s3-train/tr-m-strong_{n}g/workload.txt", "threads": 4,
                    "timeout_s": 172800, "conf": {**bs.MON_TRAIN, "MON_END": 3000000}})
    for cc in CCS:
        for ecn in fx.ECNS:
            out.append({"name": f"mb2rr-ro51-{cc}{ecn}", "conf_files": files(cc, ecn), "topology": "topo/s1/T-RO51_128g",
                        "workload": f"{sc.S5}/idle_128g/workload.txt", "flow_file": f"{sc.S5}/in-mb2/flow.txt",
                        "threads": 4, "timeout_s": 7200, "conf": {**bs.MON_INFER, **CCS[cc][1]}})
    return out


GROUPS = {"incast": lambda n: n.startswith("inc"), "trm-tor": lambda n: n.startswith("trm-tor-"),
          "trd-tor": lambda n: n.startswith("trd-tor-"), "trm-ro51": lambda n: n.startswith("trm-ro51-"),
          "infer": lambda n: n.startswith("mb2rr-"),
          "scale": lambda n: "-tor256-" in n or "-tor512-" in n or "-strong" in n}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--names", choices=list(GROUPS))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    cs = cases()
    if a.names:
        print(",".join(c["name"] for c in cs if GROUPS[a.names](c["name"])))
        raise SystemExit(0)
    text = yaml.safe_dump({"id": "rc1-oscar-swift", "conf_template": "configs/base.conf", "repeats": 5,
                           "env": {"AS_SEND_LAT": 3000}, "cases": cs}, sort_keys=False)
    if a.check:
        same = (here / "spec.yaml").read_text() == text
        print("spec.yaml of rc1-oscar-swift is", "up to date" if same else "NOT the output of gen_spec.py")
        raise SystemExit(0 if same else 1)
    (here / "spec.yaml").write_text(text)
    print(len(cs), "cases:", {g: sum(f(c["name"]) for c in cs) for g, f in GROUPS.items()})
