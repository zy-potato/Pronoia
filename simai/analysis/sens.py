#!/usr/bin/env python3
"""Sensitivity table of an rc1-sens batch (simai/experiments/rc1-sens): one row per variant, mean over SEEDs.

    python3 simai/analysis/sens.py <batch dir> [<training batch dir>] [--csv out.csv]

Incast (tor-n16-4m, tor-n64-4m, ro51-n8-4m): makespan / line-rate ideal (summary.json of rc1_pronoia.py), peak queue MB,
PFC. Convergence cases with conv.py's definitions: tor-rtt4 and tor-join4 max/min ratio, convergence time (us, mean over
the runs that converged, and how many did), queue mean KB; tor-burst peak MB and the long flow's recovery time (us).
Training (TR-M x T-ToR, SEED 1): iteration window ms and peak MB from summary.json.
"""
import collections, csv, importlib.util, json, math, statistics, sys
from pathlib import Path
_s = importlib.util.spec_from_file_location("conv", Path(__file__).resolve().parent / "conv.py")
cv = importlib.util.module_from_spec(_s); _s.loader.exec_module(cv)
ORDER = ["def", "w25", "w100", "n2", "n5", "a05", "a20", "d25", "d75"]


def mean(xs):
    xs = [x for x in xs if x is not None and not (isinstance(x, float) and math.isnan(x))]
    return statistics.fmean(xs) if xs else float("nan")


def main():
    args = sys.argv[1:]; out_csv = None
    if "--csv" in args:
        i = args.index("--csv"); out_csv = args[i + 1]; del args[i:i + 2]
    rows = collections.defaultdict(dict)
    for batch in map(Path, args):
        for case_dir in sorted(p for p in batch.iterdir() if p.is_dir()):
            scen, v = case_dir.name.rsplit("-", 1)
            runs = [r for r in sorted(case_dir.glob("s*")) if r.name[1:].isdigit() and (r / "summary.json").is_file()]
            if not runs:
                continue
            S = [json.loads((r / "summary.json").read_text()) for r in runs]
            if scen.startswith(("tor-n", "ro51-n")):
                rows[v][f"{scen} mk/ideal"] = mean([s["makespan_ns"] / s["ideal_wire_ns"] for s in S])
                rows[v][f"{scen} peak MB"] = mean([s["peak_qlen_bytes"] / 1e6 for s in S])
                rows[v][f"{scen} PFC"] = sum(s["pfc_pauses"] for s in S)
            elif scen == "tor-burst":
                b = [cv.burst(r) for r in runs]
                rows[v]["burst peak MB"] = mean([x["peak_kb"] / 1e3 for x in b])
                rows[v]["burst rec us"] = mean([x["rec_us"] for x in b])
                rows[v]["burst ms"] = mean([x["burst_ms"] for x in b])
            elif scen.startswith("tor-"):
                m = [cv.shared(r) for r in runs]
                rows[v][f"{scen} ratio"] = mean([x["ratio"] for x in m])
                c = [x["conv_us"] for x in m if x["conv_us"] is not None]
                rows[v][f"{scen} conv us"] = mean(c)
                rows[v][f"{scen} conv runs"] = len(c)
                rows[v][f"{scen} q KB"] = mean([x["q_kb"] for x in m])
            elif scen.startswith("trm-tor"):
                s = S[0]
                rows[v]["trm window ms"] = s.get("window_ns", s.get("train_end_ns", s["end_ns"])) / 1e6
                rows[v]["trm peak MB"] = s["peak_qlen_bytes"] / 1e6
                rows[v]["trm PFC"] = s["pfc_pauses"]
    keys = sorted({k for r in rows.values() for k in r})
    for v in [x for x in ORDER if x in rows]:
        print(v, " ".join(f"{k}={rows[v][k]:.4g}" if isinstance(rows[v].get(k), float) else f"{k}={rows[v].get(k)}" for k in keys))
    if out_csv:
        with open(out_csv, "w", newline="") as f:
            w = csv.writer(f); w.writerow(["variant"] + keys)
            for v in [x for x in ORDER if x in rows]:
                w.writerow([v] + [rows[v].get(k, "") for k in keys])


if __name__ == "__main__":
    main()
