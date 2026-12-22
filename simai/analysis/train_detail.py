#!/usr/bin/env python3
"""The parts of a training run that the paper's training figures need besides the averages: completion time of the flows by
flow size, distribution of the queue length, and queue and throughput over time of the busiest ports.

    python3 simai/analysis/train_detail.py <run dir> [...]          writes <run>/detail.json (kept small; raw/ can go afterwards)

Definitions, the same as simai/analysis/keep_derived.py of branch e2-e3-specs:
  size classes   <1, 1-4, 4-16, 16-64, >=64 MiB
  slowdown       completion time / completion time of the same flow alone (fct.txt, columns 7 and 8)
  queue length   every egress port of every switch (ToR up, spine down, host down; not NICs, not NVSwitch), sampled every us,
                 weighted by time, from the start of the first flow to the end of the iteration. Empty queues count.
  busiest port   the largest integral of queue length over time; the five busiest are kept, in bins of 100 us
"""
import csv, json, math, sys
from collections import Counter, defaultdict
from pathlib import Path

SIZES = [(0, 1), (1, 4), (4, 16), (16, 64), (64, 1e9)]
SIZE_NAMES = ["<1 MiB", "1-4 MiB", "4-16 MiB", "16-64 MiB", ">=64 MiB"]
LO, HI, NB = 2.0, 8.0, 1200           # log10 bytes: bins of the queue length histogram
BIN = 100_000                         # ns, of the series


def quantile(v, q):
    v = sorted(v)
    return v[max(0, math.ceil(q * len(v)) - 1)] if v else None


def flows(run):
    """[(size class, completion time ms, slowdown)]"""
    out = []
    for l in open(run / "raw/fct.txt"):
        x = l.split()
        b = next(i for i, (lo, hi) in enumerate(SIZES) if lo <= int(x[4]) / 2 ** 20 < hi)
        out.append((b, int(x[6]) / 1e6, round(int(x[6]) / int(x[7]), 4)))
    return out


def ports(run):
    rows = list(csv.DictReader(open(run / "raw/monitor/ports.csv")))
    tor = {r["node"] for r in rows if r["kind"] == "switch-host"}
    kind = {"switch-host": lambda r: "host down", "switch-switch": lambda r: "ToR up" if r["node"] in tor else "spine down"}
    return {(int(r["node"]), int(r["port"])): kind[r["kind"]](r) for r in rows if r["kind"] in kind}


def changes(run):
    """(port, queue length, from, to): qlen.csv holds a row when a port's queue changed; it stays until the port's next row"""
    last = {}
    with open(run / "raw/monitor/qlen.csv") as f:
        next(f)
        for l in f:
            x = l.split(",")
            t, k = int(x[0]), (int(x[1]), int(x[2]))
            if k in last:
                yield k, last[k][1], last[k][0], t
            last[k] = t, int(x[5])
    for k, (t, v) in last.items():
        yield k, v, t, None


def detail(run):
    run = Path(run)
    t0 = min(int(l.split()[5]) for l in open(run / "raw/fct.txt"))
    t1 = json.loads((run / "summary.json").read_text())["train_end_ns"]
    kind = ports(run)
    area, ns, small = Counter(), {k: [0] * NB for k in ("ToR up", "spine down", "host down")}, Counter()
    series = defaultdict(lambda: defaultdict(float))
    for k, v, a, b in changes(run):
        a, b = max(a, t0), t1 if b is None else min(b, t1)
        if k not in kind or v <= 0 or b <= a:
            continue
        area[k] += v * (b - a)
        if v < 10 ** LO:
            small[kind[k]] += b - a
        else:
            ns[kind[k]][min(NB - 1, int((math.log10(v) - LO) / (HI - LO) * NB))] += b - a
        s = series[k]
        while a < b:
            i = (a - t0) // BIN
            e = min(b, t0 + (i + 1) * BIN)
            s[i] += v * (e - a)
            a = e
    n = Counter(kind.values())
    top = [k for k, _ in area.most_common(5)]
    m = dict(r for r in csv.reader(open(run / "raw/monitor/meta.csv")) if len(r) == 2)
    step, gbps = int(m["bw_interval_ns"]), {k: defaultdict(float) for k in top}
    with open(run / "raw/monitor/bw.csv") as f:
        next(f)
        for l in f:
            x = l.split(",")
            k, t = (int(x[1]), int(x[2])), int(x[0])
            if k in gbps and t0 < t <= t1 + step:       # a row at t covers the interval that ends at t
                gbps[k][(t - 1 - t0) // max(BIN, step)] += float(x[3]) * step / max(BIN, step)
    bins = (t1 - t0 + BIN - 1) // BIN
    out = dict(window_ns=[t0, t1], flows=flows(run),
               queue={k: dict(ports=n[k], zero_ns=n[k] * (t1 - t0) - small[k] - sum(ns[k]), small_ns=small[k], ns=ns[k]) for k in ns},
               busiest=[dict(node=k[0], port=k[1], kind=kind[k], bin_ns=BIN, queue_bytes=[round(series[k][i] / BIN) for i in range(bins)],
                             gbps=[round(gbps[k][i], 2) for i in range(bins)]) for k in top])
    (run / "detail.json").write_text(json.dumps(out, separators=(",", ":")))
    return out


def load(run):
    p = Path(run) / "detail.json"
    return json.loads(p.read_text()) if p.is_file() else detail(run)


def by_size(details):
    """{size class or 'all': (flows, P99 ms, P99 slowdown)} over the flows of all runs together"""
    f = [tuple(x) for d in details for x in d["flows"]]
    out = {}
    for i, name in enumerate(SIZE_NAMES + ["all"]):
        g = [x for x in f if i == len(SIZE_NAMES) or x[0] == i]
        if g:
            out[name] = len(g), quantile([x[1] for x in g], .99), quantile([x[2] for x in g], .99)
    return out


def queue_cdf(details, kinds=("ToR up", "spine down", "host down")):
    """[(queue length in bytes, share of port-time at or below it)] over all runs together, from the empty queue on"""
    zero = sum(d["queue"][k]["zero_ns"] for d in details for k in kinds)
    small = sum(d["queue"][k]["small_ns"] for d in details for k in kinds)
    ns = [sum(x) for x in zip(*(d["queue"][k]["ns"] for d in details for k in kinds))]
    total, c = zero + small + sum(ns), zero
    out = [(0, c / total)]
    c += small
    for i, x in enumerate(ns):
        c += x
        if x:
            out.append((10 ** (LO + (i + 1) * (HI - LO) / NB), c / total))
    return out


def at(cdf, q):
    return next((b for b, c in cdf if c >= q - 1e-12), cdf[-1][0])


if __name__ == "__main__":
    for r in sys.argv[1:]:
        d = detail(r)
        c = queue_cdf([d])
        print(r, "queue KB: P99 %.0f, P99.9 %.0f, P99.99 %.0f, empty %.1f%%" % (*(at(c, q) / 1e3 for q in (.99, .999, .9999)), 100 * c[0][1]))
        for k, (n, a, b) in by_size([d]).items():
            print(f"  {k:10s} {n:6d} flows   P99 {a:8.3f} ms   P99 slowdown {b:6.2f}")
