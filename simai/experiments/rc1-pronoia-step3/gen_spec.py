#!/usr/bin/env python3
"""Writes spec.yaml of rc1-pronoia-step3 (stage 4, step 3: m22's open issues). Variants x cases x ECN chosen on the
command line; inputs exactly as the batches they come from (scenario mapping in README.md):

  incast cases  <topo>-n<N>-<size>   S5 incast (p0-s5-incast, rc1-pronoia-incast), monitors QLEN 1 / BW 10 / QP 10 us
  fair cases    as rc1-pronoia-conv (rc1-pronoia-fair flows), same monitors
  mb2-rr        S5 IN-128 dual micro-batch, round robin (p0-s5-infer, rc1-pronoia-infer), monitors QLEN 10 / BW 100 / QP 1000

    python3 simai/experiments/rc1-pronoia-step3/gen_spec.py law m22 --cases mb2-rr,tor-n64-4m [--ecn e05] [--trace 1]
        [--repeats 1] [--set KEY=V,...]
"""
import argparse, yaml
from pathlib import Path
VARIANTS = {"law": 0, "m22": 22}  # name: PRONOIA_FAIR (PRONOIA_WIRE 1 is the default); new candidates are added here
F = "../rc1-pronoia-fair/flows"
S5 = "workloads/generated/s5"
FAIR = {"stagger0": ("T-RO51_128g", "stagger0", "coflow-pair"), "stagger300": ("T-RO51_128g", "stagger300", "coflow-pair"),
        "stagger1234": ("T-RO51_128g", "stagger1234", "coflow-pair"), "join": ("T-RO51_128g", "join", None),
        "rail3": ("T-RO51_128g", "rail3", "coflow-3"), "tor-rtt": ("T-ToR_128g", "tor-rtt", "coflow-pair"),
        "tor-rtt4": ("T-ToR_128g", "tor-rtt4", "coflow-4"), "tor-join4": ("T-ToR_128g", "tor-join4", None)}
INFER_MON = {"MON_START": 0, "MON_END": 1000000, "QLEN_MON_INTERVAL": 10, "BW_MON_INTERVAL": 100, "QP_MON_INTERVAL": 1000}
ap = argparse.ArgumentParser()
ap.add_argument("variants", nargs="+")
ap.add_argument("--cases", required=True)
ap.add_argument("--ecn", default="paper,e05", help="paper (HPCC-paper maps), e05 (K_min 0.5 BDP), or both")
ap.add_argument("--trace", type=int, default=0)
ap.add_argument("--repeats", type=int, default=1)
ap.add_argument("--set", default="", help="extra conf keys for every case, KEY=V,KEY=V")
a = ap.parse_args()
extra = dict(kv.split("=") for kv in a.set.split(",") if kv)
cases = []
for v in a.variants:
    name_v, _, fair = v.partition(":")      # law, m22, or <name>:<PRONOIA_FAIR> for a new candidate
    fair = int(fair) if fair else VARIANTS[name_v]
    for ecn in a.ecn.split(","):
        conf_file = "configs/cc/pronoia.conf" if ecn == "paper" else "configs/cc/pronoia-ecn-halfbdp.conf"
        sfx = "" if ecn == "paper" else "-e05"
        for name in a.cases.split(","):
            c = {"name": f"{name}-{name_v}{sfx}", "conf_files": [conf_file]}
            conf = {"PRONOIA_FAIR": fair, **({"PRONOIA_TRACE": a.trace} if a.trace else {}), **extra}
            if name == "mb2-rr":
                c.update(topology="topo/s1/T-RO51_128g", flow_file=f"{S5}/in-mb2/flow.txt",
                         coflow_file=f"{S5}/in-mb2/coflows.txt", timeout_s=7200)
                conf = {**INFER_MON, **conf}
            elif name in FAIR:
                topo, flow, cof = FAIR[name]
                c.update(topology=f"topo/s1/{topo}", flow_file=f"{F}/{flow}.txt")
                if cof:
                    c["coflow_file"] = f"{F}/{cof}.txt"
            else:
                c.update(topology=f"topo/s1/{'T-RO51_128g' if name.startswith('ro51') else 'T-ToR_128g'}",
                         flow_file=f"{S5}/incast-{name}/flow.txt")
            c["conf"] = conf
            cases.append(c)
d = {"id": "rc1-pronoia-step3", "conf_template": "configs/base.conf", "repeats": a.repeats, "env": {"AS_SEND_LAT": 3000},
     "workload": "workloads/generated/s5/idle_128g/workload.txt", "threads": 2, "timeout_s": 1800,
     "conf": {"MON_START": 0, "MON_END": 100000, "QLEN_MON_INTERVAL": 1, "BW_MON_INTERVAL": 10, "QP_MON_INTERVAL": 10},
     "cases": cases}
(Path(__file__).parent / "spec.yaml").write_text(yaml.safe_dump(d, sort_keys=False))
print(len(cases), "cases")
