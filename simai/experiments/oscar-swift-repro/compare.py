#!/usr/bin/env python3
"""Point-by-point comparison of the OSCAR paper's Fig. 9b microburst: the authors' simulator (github.com/NASA-NJU/OSCAR,
output JSON of config fig9b.json and of the same config with RoCEv2Swift) vs the port in SimAI's ns-3 (run.sh output).
    python3 compare.py --ref <dir with oscar.json, swift.json> --port <run.sh out dir> --out <dir>
Writes compare.csv (one row per CC and metric), repro_<cc>.png (bottleneck queue and throughput over time, both
simulators), and prints the table. Time 0 = the long flow's start; the short flows start at 100 us."""
import argparse, csv, json, statistics as st
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_END = 400  # us shown and compared
WINDOWS = [("burst_0_50", 100, 150), ("burst_50_160", 150, 260), ("after", 280, 400)]


def step(points, grid):
    """value of a step function (time us, value), sorted, on the grid (last value at or before each point)"""
    out, j, v = [], 0, 0.0
    for t in grid:
        while j < len(points) and points[j][0] <= t:
            v = points[j][1]; j += 1
        out.append(v)
    return out


def ref(path):
    d = json.load(open(path))
    t0 = min(f["startNs"] for f in d["flowStatistics"])
    q = d["switchStatistics"][0]["portStats"][15]["queueStats"][0]
    ql = [((x["timeNs"] - t0) / 1e3, x["lengthBytes"] / 1e3) for x in q["qLength"]]
    th = [((x["timeNs"] - t0) / 1e3, x["throughputBitps"] / 1e9) for x in q["deviceThroughput"]]
    fct = {f["flowId"]: f["fctNs"] / 1e3 for f in d["flowStatistics"]}
    return ql, th, fct


def port(d):
    d = Path(d)
    rows = list(csv.DictReader(open(d / "monitor" / "qlen.csv")))
    sw = [r for r in rows if r["node"] == "18"]
    best = [r["port"] for r in csv.DictReader(open(d / "monitor" / "ports.csv")) if r["node"] == "18" and r["peer"] == "15"][0]
    # SwitchNode::PrintSwitchQlen writes a row when a queue's length changed since the last sample (1 us), with
    # the whole port's bytes in port_bytes: a step function, held until the next row
    flows = [l.split() for l in open(d / "fct.txt")]
    t0 = min(int(f[5]) for f in flows)
    ql = [(0.0, 0.0)] + [((int(r["time_ns"]) - t0) / 1e3, int(r["port_bytes"]) / 1e3) for r in sw if r["port"] == best]
    bw = [r for r in csv.DictReader(open(d / "monitor" / "bw.csv")) if r["node"] == "18" and r["port"] == best]
    th = [((int(r["time_ns"]) - t0) / 1e3, float(r["bw_gbps"])) for r in bw]
    fct = {}
    for f in flows:
        fct[(int(f[0], 16) >> 8) & 0xffff] = int(f[6]) / 1e3   # source node from the source IP
    return ql, th, fct


def metrics(ql, fct):
    grid = [i * 0.5 for i in range(int(T_END * 2) + 1)]
    v = step(ql, grid)
    m = {}
    for name, a, b in WINDOWS:
        w = [x for t, x in zip(grid, v) if a <= t < b]
        m[f"qmean_{name}_KB"] = st.mean(w)
        m[f"qpeak_{name}_KB"] = max(w)
    m["short_fct_mean_us"] = (fct[1] + fct[2]) / 2
    return m, grid, v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--port", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rows = []
    for cc in ("oscar", "swift"):
        rq, rt, rf = ref(Path(a.ref) / f"{cc}.json")
        pq, pt, pf = port(Path(a.port) / cc)
        rm, grid, rv = metrics(rq, rf)
        pm, _, pv = metrics(pq, pf)
        diff = [abs(x - y) for t, x, y in zip(grid, rv, pv) if 100 <= t < 300]
        for k in rm:
            rows.append([cc, k, f"{rm[k]:.2f}", f"{pm[k]:.2f}", f"{pm[k] - rm[k]:+.2f}"])
        rows.append([cc, "queue_abs_diff_mean_100_300us_KB", "", "", f"{st.mean(diff):.2f}"])
        fig, ax = plt.subplots(2, 1, figsize=(5, 4), sharex=True, constrained_layout=True)
        ax[0].plot(grid, rv, label="authors' simulator", color="#3949AB")
        ax[0].plot(grid, pv, label="port (SimAI ns-3)", color="#FB8C00", ls="--")
        ax[0].set_ylabel("Queue (KB)"); ax[0].legend(frameon=False, fontsize=8); ax[0].grid(ls="--", lw=0.5)
        ax[1].plot([t for t, _ in rt if t <= T_END], [x for t, x in rt if t <= T_END], color="#3949AB")
        ax[1].plot([t for t, _ in pt if t <= T_END], [x for t, x in pt if t <= T_END], color="#FB8C00", ls="--")
        ax[1].set_ylabel("Throughput (Gb/s)"); ax[1].set_xlabel("Time (us)"); ax[1].grid(ls="--", lw=0.5)
        ax[0].set_title(f"{cc.upper() if cc == 'oscar' else 'Swift'}: OSCAR paper Fig. 9b microburst", fontsize=9)
        fig.savefig(out / f"repro_{cc}.png", dpi=200)
    with open(out / "compare.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["cc", "metric", "authors", "port", "port - authors"]); w.writerows(rows)
    for r in rows:
        print("  ".join(r))


if __name__ == "__main__":
    main()
