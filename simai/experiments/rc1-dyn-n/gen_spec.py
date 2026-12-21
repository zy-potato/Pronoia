#!/usr/bin/env python3
"""Writes the flow files and spec.yaml of rc1-dyn-n: Incast whose N changes from wave to wave (user 2026-12-21: run first,
to decide whether the prior beats a hand-set static C/N start once N varies). One receiver (GPU 0), waves of N flows of
4 MiB each; the N of the waves (fixed lists, below) and the senders of each wave (random.Random(1) over the pool, as the
TR-mu senders: T-ToR cross rack = GPUs 16-127, T-RO51 same rail = GPUs 8, 16, ..., 120):
  T-ToR   N = 16, 64, 8, 32, 48, 4, 64, 24  (mean 32.5, min 4, max 64)
  T-RO51  N = 4, 15, 8, 2, 12, 6, 15, 3     (mean 8.1, min 2, max 15)
Two arrival patterns: seq = each wave starts when the previous one would end at line rate (N x 4 MiB x 8 / 400 Gb/s
after it, payload only), so N changes but waves do not overlap ideally; ovl = each wave starts halfway through the
previous one's ideal time, so waves overlap.
Variants (all on the INIT_RATE_N build, SimAI-Sender 67b4342 / ns-3 b9b035e; configs and ECN maps as rc1-t5-static):
  dcqcn, hpcc                     line-rate start (the baselines)
  dcqcn_cnX, hpcc_cnX             static start C / X for X = the list's min, mean (rounded), max: one hand-set N for all waves
  pronoia                         prior: per wave, B = bytes of the flows into the receiver starting together (entry.h)
  pronoia_pr0                     closed loop only (PRONOIA_PRIOR 0)
x both ECN (HPCC-paper maps, -e05 = 0.5 BDP) x SEED 1-5.
    python3 simai/experiments/rc1-dyn-n/gen_spec.py [--check]
"""
import importlib.util, random, sys, yaml
from pathlib import Path
here = Path(__file__).parent
_s = importlib.util.spec_from_file_location("fix", here.parent / "rc1-t5-fix" / "gen_spec.py")
fx = importlib.util.module_from_spec(_s)
_s.loader.exec_module(fx)
sc = fx.sc
SIZE = 4 * 2 ** 20
LINE = 400e9
WAVES = {"tor": ("T-ToR_128g", list(range(16, 128)), [16, 64, 8, 32, 48, 4, 64, 24]),
         "ro51": ("T-RO51_128g", list(range(8, 128, 8)), [4, 15, 8, 2, 12, 6, 15, 3])}


def flows(topo, pattern):
    _, pool, ns = WAVES[topo]
    rng = random.Random(1)
    out, t, prev = [], 0.0, 0.0
    for k, n in enumerate(ns):
        if k:
            t += prev if pattern == "seq" else prev / 2
        for src in sorted(rng.sample(pool, n)):
            out.append(f"{src} 0 3 100 {SIZE} {t:.9f}")
        prev = n * SIZE * 8 / LINE
    return [str(len(out))] + out


def static_ns(topo):
    ns = WAVES[topo][2]
    return {"min": min(ns), "mean": round(sum(ns) / len(ns)), "max": max(ns)}


def cases():
    out = []
    for topo, (topo_dir, _, _) in WAVES.items():
        for pattern in ("seq", "ovl"):
            ff = f"flows/incast-dyn-{topo}-{pattern}.txt"
            for ecn in fx.ECNS:
                def case(name, files, conf):
                    out.append({"name": f"dyn-{topo}-{pattern}-{name}{ecn}", "conf_files": files, "topology": f"topo/s1/{topo_dir}",
                                "workload": sc.IDLE, "flow_file": ff, "threads": 2, "timeout_s": 1800, "conf": {**sc.MON_INCAST, **conf}})
                for cc in ("dcqcn", "hpcc"):
                    files = [f"configs/cc/{cc}.conf"] + (["configs/cc/ecn-halfbdp.conf"] if ecn else [])
                    case(cc, files, {})
                    for tag, n in static_ns(topo).items():
                        case(f"{cc}_cn{n}", files, {"INIT_RATE_N": n})
                case("pronoia", [sc.PN[ecn]], {})
                case("pronoia_pr0", [sc.PN[ecn]], {"PRONOIA_PRIOR": 0})
    return out


if __name__ == "__main__":
    check = "--check" in sys.argv
    for topo in WAVES:
        for pattern in ("seq", "ovl"):
            p = here / "flows" / f"incast-dyn-{topo}-{pattern}.txt"
            text = "\n".join(flows(topo, pattern)) + "\n"
            if check and p.read_text() != text:
                raise SystemExit(f"{p} is not the output of gen_spec.py")
            if not check:
                p.write_text(text)
    cs = cases()
    text = yaml.safe_dump({"id": "rc1-dyn-n", "conf_template": "configs/base.conf", "repeats": 5,
                           "env": {"AS_SEND_LAT": 3000}, "cases": cs}, sort_keys=False)
    if check:
        same = (here / "spec.yaml").read_text() == text
        print("spec.yaml of rc1-dyn-n is", "up to date" if same else "NOT the output of gen_spec.py")
        raise SystemExit(0 if same else 1)
    (here / "spec.yaml").write_text(text)
    print(len(cs), "cases x 5 SEEDs =", 5 * len(cs), "runs; static N:", {t: static_ns(t) for t in WAVES})
