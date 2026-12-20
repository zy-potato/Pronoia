#!/usr/bin/env python3
"""Writes spec.yaml of rc1-t5-fix: E2 of reports/2026-12-18-t5-fix-plan.md section 6, run on the final control law
(win1_f30, the build's default after the T5 code convergence: SimAI-Sender 8687415, ns-3 668fb9a; HANDOFF.md
2026-12-19). One variant, so the plan's four screening variants v0-v3 collapse to `pronoia` (training loads with
PRONOIA_COLL_PRIOR 2, as every T5 training run). The only Pronoia keys left are PRONOIA_TRACE, PRONOIA_COLL_PRIOR and
PRONOIA_PRIOR (docs/code-map.md section 3); PRONOIA_FAIR / WIN / ABL no longer exist.

Cases (scenario-plan 4.4, RC1), inputs and monitors as the batches they are compared with:
  TR-mu   inc<N>x<S>m-<topo>-pronoia[-e05]    the 12 cases of p0-s5-incast / rc1-pronoia-incast
                                               (T-RO51 same rail N = 4, 8, 15; T-ToR cross rack N = 16, 32, 64; 4 and 16 MiB)
  infer   mb2rr-ro51-pronoia[-e05]             IN-128 mb2, as p0-s5-infer / rc1-pronoia-infer
  train   trm-tor-pronoia_cp2[-e05]            TR-M x T-ToR, as p0-s5-train / rc1-pronoia-t5
          trd-tor-pronoia_cp2[-e05]            TR-D x T-ToR (ring collectives)
          trm-ro51-pronoia_cp2[-e05]           TR-M x T-RO51 (no ECMP: one SEED, the result does not depend on it)
Both ECN configurations (HPCC-paper maps, and -e05 = K_min 0.5 BDP). Every case runs SEED 1-5 except trm-ro51 (SEED 1).

    python3 simai/experiments/rc1-t5-fix/gen_spec.py             # writes spec.yaml (repeats 5)
    python3 simai/experiments/rc1-t5-fix/gen_spec.py --names five # case names run with 5 SEEDs, comma separated
    python3 simai/experiments/rc1-t5-fix/gen_spec.py --names one  # case names run with 1 SEED (trm-ro51)
    python3 simai/experiments/rc1-t5-fix/gen_spec.py --check      # exit 1 if spec.yaml is not what this script writes

rc1-t5-ablate (E3') builds its cases with cases(prior=0) below.
"""
import argparse, importlib.util, yaml
from pathlib import Path
here = Path(__file__).parent
_s = importlib.util.spec_from_file_location("screen", here.parent / "rc1-t5-screen" / "gen_spec.py")
sc = importlib.util.module_from_spec(_s)
_s.loader.exec_module(sc)   # constants only (monitors, configs, S5 paths), shared with rc1-t5-screen / rc1-t5-prune
S5 = sc.S5
INCAST = [("ro51", "T-RO51_128g", n) for n in (4, 8, 15)] + [("tor", "T-ToR_128g", n) for n in (16, 32, 64)]
ECNS = ("", "-e05")
ONE_SEED = ("trm-ro51",)   # loads whose result does not depend on the SEED (no ECMP)


def cases(prior=1, groups=("incast", "infer", "trm-tor", "trd-tor", "trm-ro51")):
    """Pronoia cases with PRONOIA_PRIOR <prior>; names carry _pr0 when the prior is off (docs/naming.md)."""
    pr = {} if prior == 1 else {"PRONOIA_PRIOR": prior}
    tag = "" if prior == 1 else f"_pr{prior}"
    out = []
    if "incast" in groups:
        for topo, topo_dir, n in INCAST:
            for size in (4, 16):
                for ecn in ECNS:
                    out.append({"name": f"inc{n}x{size}m-{topo}-pronoia{tag}{ecn}", "conf_files": [sc.PN[ecn]],
                                "topology": f"topo/s1/{topo_dir}", "workload": sc.IDLE,
                                "flow_file": f"{S5}/incast-{topo}-n{n}-{size}m/flow.txt", "threads": 2,
                                "timeout_s": 1800, "conf": {**sc.MON_INCAST, **pr}})
    if "infer" in groups:
        for ecn in ECNS:
            c = {"name": f"mb2rr-ro51-pronoia{tag}{ecn}", "conf_files": [sc.PN[ecn]], "topology": "topo/s1/T-RO51_128g",
                 "workload": sc.IDLE, "flow_file": f"{S5}/in-mb2/flow.txt", "coflow_file": f"{S5}/in-mb2/coflows.txt",
                 "threads": 2, "timeout_s": 7200, "conf": {**sc.MON_INFER, **pr}}
            out.append(c)
    for load, wl, topo, topo_dir in (("trm", "tr-m_128g", "tor", "T-ToR_128g"), ("trd", "tr-d_128g", "tor", "T-ToR_128g"),
                                     ("trm", "tr-m_128g", "ro51", "T-RO51_128g")):
        if f"{load}-{topo}" not in groups:
            continue
        for ecn in ECNS:
            out.append({"name": f"{load}-{topo}-pronoia_cp2{tag}{ecn}", "conf_files": [sc.PN[ecn]],
                        "topology": f"topo/s1/{topo_dir}", "workload": f"workloads/generated/s3-train/{wl}/workload.txt",
                        "threads": 4, "timeout_s": 14400, "conf": {**sc.MON_TRAIN, "PRONOIA_COLL_PRIOR": 2, **pr}})
    return out


def write(exp_id, cs, check=False):
    """Write spec.yaml; with check, only say (exit status) whether the committed spec.yaml equals what would be written."""
    d = {"id": exp_id, "conf_template": "configs/base.conf", "repeats": 5, "env": {"AS_SEND_LAT": 3000}, "cases": cs}
    path, text = here.parent / exp_id / "spec.yaml", yaml.safe_dump(d, sort_keys=False)
    if check:
        same = path.is_file() and path.read_text() == text
        print(f"{path.name} of {exp_id} is {'up to date' if same else 'NOT the output of gen_spec.py'}")
        raise SystemExit(0 if same else 1)
    path.write_text(text)


def one_seed(name):
    return name.startswith(ONE_SEED)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--names", choices=("five", "one"), help="print the case names of one group instead of writing spec.yaml")
    ap.add_argument("--check", action="store_true", help="only check that spec.yaml is up to date")
    a = ap.parse_args()
    cs = cases()
    if a.check:
        write("rc1-t5-fix", cs, check=True)
    if a.names:
        print(",".join(c["name"] for c in cs if one_seed(c["name"]) == (a.names == "one")))
    else:
        write("rc1-t5-fix", cs)
        five = sum(not one_seed(c["name"]) for c in cs)
        print(len(cs), "cases:", five, "x 5 SEEDs +", len(cs) - five, "x 1 SEED =", five * 5 + len(cs) - five, "runs")
