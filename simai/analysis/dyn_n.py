#!/usr/bin/env python3
"""rc1-dyn-n table: per variant and scenario, mean over SEEDs (95% CI half width) of the makespan over the line-rate
ideal (all bytes, 52 B headers, back to back), peak switch queue, PFC pauses, and the mean per-wave completion over the
wave's ideal (wave = flows with the same start time; ideal = its bytes on the wire at line rate).
    python3 simai/analysis/dyn_n.py <batch dir> [--csv out.csv]"""
import argparse, collections, csv, json, math, statistics as st
from pathlib import Path
LINE, PAY, HDR = 400e9, 4096, 52
T95 = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776}


def ci(v):
    m = st.mean(v)
    return m, (T95.get(len(v), 1.96) * st.stdev(v) / math.sqrt(len(v)) if len(v) > 1 else 0.0)


def wire(b):
    return b + -(-b // PAY) * HDR


def run_metrics(run):
    lines = [l.split() for l in open(run / "raw" / "fct.txt")] if (run / "raw" / "fct.txt").is_file() else \
        [l.split() for l in json.loads((run / "derived.json").read_text())["fct"]]
    waves = collections.defaultdict(list)
    for x in lines:
        waves[int(x[5])].append((int(x[4]), int(x[5]) + int(x[6])))
    t0 = min(waves); end = max(e for w in waves.values() for _, e in w)
    total = sum(wire(s) for w in waves.values() for s, _ in w)
    per = [(max(e for _, e in w) - t) / (sum(wire(s) for s, _ in w) * 8 / LINE * 1e9) for t, w in waves.items()]
    s = json.loads((run / "summary.json").read_text())
    return {"mk": (end - t0) / (total * 8 / LINE * 1e9), "wave": st.mean(per), "wave_max": max(per),
            "peak": s["peak_qlen_bytes"] / 1e6, "pfc": s["pfc_pauses"]}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("batch"); ap.add_argument("--csv"); a = ap.parse_args()
    res = collections.defaultdict(list)
    for run in sorted(Path(a.batch).glob("*/s*")):
        if (run / "summary.json").is_file() and json.loads((run / "summary.json").read_text()).get("status") == "finished":
            res[run.parent.name].append(run_metrics(run))
    rows = []
    for case, v in sorted(res.items()):
        r = [case, len(v)] + [f"{ci([x[k] for x in v])[0]:.4g}±{ci([x[k] for x in v])[1]:.2g}" for k in ("mk", "wave", "wave_max", "peak", "pfc")]
        rows.append(r); print("  ".join(map(str, r)))
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            w = csv.writer(f); w.writerow(["case", "n", "makespan/ideal", "wave/ideal mean", "wave/ideal max", "peak MB", "PFC"]); w.writerows(rows)


if __name__ == "__main__":
    main()
