#!/usr/bin/env python3
"""Curves over time of the small scenarios, SEED 1, for the figures and for the explanation in docs/small-scenarios.md.

    nice python3 local/figs/small_series.py      writes results/local/{incast,join4,burst}-series.csv

All in T-ToR_128g, receiver GPU 0, whose port of switch 144 is the bottleneck. Columns: scenario, algorithm, time_us, metric, value
  queue_KB       that port, sampled every us; every row until 200 us (burst: 950-1500 us), then the largest value of every 10 us
  send_gbps      all senders together, at their network cards, bins of 10 us (time_us = end of the bin)
  senders        how many of them sent more than 1 Gb/s in the bin
  long_gbps      burst: the long flow alone;  gbps_<GPU>: join4, every sender alone, mean of 50 us (the window of the metric)
"""
import csv, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUNS, OUT = REPO.parent / "runs/202612", REPO / "results/local"
BATCH = dict(dcqcn="1222-rc1-local-small-base", hpcc="1222-rc1-local-small-base", oscar="1222-rc1-local-small-oscar", pronoia="1223-rc1-local-small-pronoia")
ABL = ["pronoia_start1bdp", "pronoia_onceperloop", "pronoia_sametarget", "pronoia_twoloops"]
ALGOS = ["pronoia", "oscar", "hpcc", "dcqcn"]


def one(job):
    case, a = job
    run = RUNS / BATCH[a.split("_")[0]] / f"{case}-{a}" / "s1"
    flows = [l.split() for l in open(run / "raw/fct.txt")]
    ip = lambda h: (int(h, 16) >> 8) & 0xffff
    src = sorted({ip(f[0]) for f in flows})
    assert {ip(f[1]) for f in flows} == {0}
    end = max(int(f[5]) + int(f[6]) for f in flows) / 1e3
    fine = (950, 1500) if case.startswith("burst") else (0, 200)
    out, q, last, t_last = [], defaultdict(float), 0.0, 0
    for l in open(run / "raw/monitor/qlen.csv"):
        x = l.split(",")
        if x[1] == "144" and x[2] == "1":
            t, v = int(x[0]) // 1000, int(x[5]) / 1e3
            for u in range(t_last, t):                       # a row is a change; the value stays until the next one
                q[u] = last
            last, t_last = v, t
            q[t] = v
    for u in range(t_last + 1, int(end) + 2):
        q[u] = last
    coarse = defaultdict(float)
    for t in sorted(q):
        if fine[0] <= t <= fine[1]:
            out.append((t, "queue_KB", q[t]))
        else:
            coarse[t // 10 * 10] = max(coarse[t // 10 * 10], q[t])
    out += [(t, "queue_KB", v) for t, v in coarse.items()]
    r = defaultdict(lambda: defaultdict(float))
    for x in csv.DictReader(open(run / "raw/monitor/bw.csv")):
        n = int(x["node"])
        if n in src and x["port"] == "2":
            r[n][int(x["time_ns"]) // 1000] = float(x["bw_gbps"])
    ts = range(10, int(end) + 11, 10)
    if case.startswith("join4"):
        for n in src:
            out += [(t, f"gbps_{n}", sum(r[n][u] for u in range(t - 40, t + 1, 10) if u > 0) / 5) for t in ts]
    else:
        out += [(t, "send_gbps", sum(r[n][t] for n in src)) for t in ts] + [(t, "senders", sum(r[n][t] > 1 for n in src)) for t in ts]
        if case.startswith("burst"):
            out += [(t, "long_gbps", r[16][t]) for t in ts]
    return [(case, a, t, m, f"{v:.1f}" if m != "senders" else v) for t, m, v in sorted(out, key=lambda x: (x[1], x[0]))]


def main():
    jobs = {"incast": [(c, a) for c in ("inc8tor16m-j0", "inc16x16m-j0", "inc32x16m-j0") for a in ALGOS],
            "join4": [("join4-j0", a) for a in ALGOS + ABL], "burst": [("burst-j0", a) for a in ALGOS]}
    with ProcessPoolExecutor(2) as ex:
        for name, j in jobs.items():
            with open(OUT / f"{name}-series.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow("scenario algorithm time_us metric value".split())
                for rows in ex.map(one, j):
                    w.writerows(rows)
            print(name, sum(1 for _ in open(OUT / f"{name}-series.csv")))


if __name__ == "__main__":
    sys.exit(main())
