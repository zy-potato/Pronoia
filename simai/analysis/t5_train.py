#!/usr/bin/env python3
"""Training-run metrics for T5 (the prior of collective messages): iteration time, CCT by collective type, peak queue,
PFC pause frames. SimAI's own measures: the iteration is summary.json train_end_ns (the workload's end); the CCT of a
collective is SimAI's "total comm" of its layer and pass (raw/ncclFlowModel_EndToEnd.csv, rank 0's view), typed by the
workload file (the layer's fwd / ig / wg communication column).
NOTE (2026-12-22): this CCT is rank 0's view only, not the whole job; treat it as "rank 0 view, to be recomputed" until
the all-rank, all-group script (branch pronoia-closed-loop, from per-flow data) replaces it. Iteration time, queue and PFC
are not affected.

    python3 simai/analysis/t5_train.py <batch, case or run dir> [...] [--csv out.csv]

Every run dir is <case>/s<SEED>; a batch dir is expanded to its runs. Times in ms.
"""
import argparse, collections, csv, json, statistics, sys
from pathlib import Path
E2E = Path(__file__).resolve().parents[3] / "network-sim"   # SimAI-E2E checkout beside this repository


def comm_types(workload):
    """layer name -> {"fwd": type, "ig": type, "wg": type} from the SimAI workload file."""
    out = {}
    for line in open(workload):
        v = line.split()
        if len(v) >= 12 and not v[0].isdigit() and v[2].lstrip("-").isdigit():
            out[v[0]] = {"fwd": v[3], "ig": v[6], "wg": v[9]}
    return out


def metrics(run):
    if (run / "summary.json").is_file():
        s = json.load(open(run / "summary.json"))
    else:   # a finished run of a batch still running: SimAI-E2E's S5 definitions, as the runner's summary.json
        sys.path.insert(0, str(E2E / "SimAI-runs" / "analysis"))
        import s5
        s = s5.run_metrics(run)
    m = json.load(open(run / "manifest.json"))
    wl = m["command"][m["command"].index("-w") + 1]
    types = comm_types(wl)
    cct = collections.defaultdict(list)
    rows = list(csv.reader(open(run / "raw" / "ncclFlowModel_EndToEnd.csv")))
    hdr = next(r for r in rows if r and r[0] == "layer_name")
    col = {"fwd": hdr.index("fwd total comm"), "wg": hdr.index("wg total comm"), "ig": hdr.index("ig total comm")}
    for r in rows:
        if r and r[0] in types:
            for p, i in col.items():
                t = types[r[0]][p]
                if t != "NONE" and float(r[i]) > 0.01:
                    cct[t].append(float(r[i]) / 1000)
    exposed = sum(v["exposed_us"] for v in s.get("collectives_by_column", {}).values()) / 1000
    return {"case": run.parent.name, "seed": s.get("seed"), "status": s.get("status"),
            "iter_ms": s.get("train_end_ns", 0) / 1e6, "exposed_ms": exposed,
            "peak_MB": s.get("peak_qlen_bytes", 0) / 1e6, "pfc": s.get("pfc_pauses"), "cct": dict(cct)}


def runs(paths):
    done = lambda r: (r / "summary.json").is_file() or "finished" in (r / "raw/monitor/meta.csv").read_text(errors="ignore") \
        if (r / "raw/monitor/meta.csv").is_file() else (r / "summary.json").is_file()
    for p in map(Path, paths):
        if (p / "manifest.json").is_file():
            yield p
        else:   # a case dir (its SEEDs) or a batch dir (its cases' SEEDs); finished runs only
            yield from sorted(x.parent for x in list(p.glob("s*/manifest.json")) + list(p.glob("*/s*/manifest.json")) if done(x.parent))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--csv")
    a = ap.parse_args()
    out = []
    for run in runs(a.paths):
        m = metrics(run)
        out.append(m)
        cct = "  ".join(f"{t} {statistics.mean(v):.3f}/{max(v):.3f}" for t, v in sorted(m["cct"].items()))
        print(f"{m['case']:<26} s{m['seed']} {m['status']:<8} iter {m['iter_ms']:8.3f}  exposed {m['exposed_ms']:7.3f}  "
              f"peak {m['peak_MB']:6.2f} MB  PFC {m['pfc']:>7}  CCT mean/max: {cct}")
    if a.csv:
        types = sorted({t for m in out for t in m["cct"]})
        with open(a.csv, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["case", "seed", "iter_ms", "exposed_ms", "peak_MB", "pfc"] + [f"{t}_{k}" for t in types for k in ("mean", "max")])
            for m in out:
                w.writerow([m["case"], m["seed"], f"{m['iter_ms']:.4f}", f"{m['exposed_ms']:.4f}", f"{m['peak_MB']:.4f}", m["pfc"]]
                           + [f"{f(m['cct'][t]):.4f}" if t in m["cct"] else "" for t in types for f in (statistics.mean, max)])


if __name__ == "__main__":
    main()
