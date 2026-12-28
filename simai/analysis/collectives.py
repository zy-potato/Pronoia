#!/usr/bin/env python3
"""Completion time of every collective of a training run, over all ranks and all communication groups.

    python3 simai/analysis/collectives.py <run dir> [...]      a table per run

Definition: one collective is one operation of one group (its name in ncclFlowModel_detailed_flows.csv holds the kind, the group
and the layer). Its completion time runs from the start of the group's first flow to the end of its last flow (fct.txt), so it
includes waiting between the steps of a ring. Every collective counts once. (ncclFlowModel_EndToEnd.csv, the older source, is
the view of rank 0 only: 16 collectives of a TR-M iteration.)

Mapping flows to collectives: fct.txt has no collective name, so flows are matched by (source, destination, size); where a key
occurs several times (the same group in several layers, the steps of a ring) the k-th to start is the k-th in the file, which
is written in the order the operations are issued.
"""
import csv, math, statistics, sys
from collections import defaultdict
from pathlib import Path


def node(ip):
    return (int(ip, 16) >> 8) & 0xffff


def load(run):
    """[(kind, name, number of flows, start ns, end ns)]"""
    raw = Path(run) / "raw"
    named = defaultdict(list)
    with open(raw / "ncclFlowModel_detailed_flows.csv") as f:
        for r in csv.DictReader(f):
            named[int(r["src"]), int(r["dest"]), int(r["flow_size"])].append(r["collective"])
    flows = defaultdict(list)
    for l in open(raw / "fct.txt"):
        x = l.split()
        flows[node(x[0]), node(x[1]), int(x[4])].append((int(x[5]), int(x[5]) + int(x[6])))
    if {k: len(v) for k, v in flows.items()} != {k: len(v) for k, v in named.items()}:
        raise SystemExit(f"{run}: fct.txt and ncclFlowModel_detailed_flows.csv do not hold the same flows")
    c = {}
    for k, v in flows.items():
        for name, (a, b) in zip(named[k], sorted(v)):
            n, t0, t1 = c.get(name, (0, a, b))
            c[name] = (n + 1, min(t0, a), max(t1, b))
    op = {"1": "ReduceScatter", "2": "AllGather", "3": "AllReduce", "4": "AllToAll"}      # ComType, SimCCL/src/mock/*/MockNcclChannel.h
    out = []
    for name, (n, a, b) in c.items():
        p = name.split("_")                       # <kind, one or two words>_<group>_<layer>_<pass>_<operation>_<bytes>
        out.append((f"{'_'.join(p[:-5])} {op.get(p[-2], p[-2])}", name, n, a, b))
    return out


def summary(run):
    """ms: mean, P99 and maximum over all collectives, and the mean of each kind"""
    c = load(run)
    d = sorted((b - a) / 1e6 for *_, a, b in c)
    out = dict(cct_mean_ms=statistics.fmean(d), cct_p99_ms=d[math.ceil(0.99 * len(d)) - 1], cct_max_ms=d[-1])
    kinds = defaultdict(list)
    for k, _, _, a, b in c:
        kinds[k].append((b - a) / 1e6)
    out.update({f"cct {k} mean_ms": statistics.fmean(v) for k, v in sorted(kinds.items())})
    return out, {k: len(v) for k, v in kinds.items()}


if __name__ == "__main__":
    for r in sys.argv[1:]:
        s, n = summary(r)
        print(r, f"{sum(n.values())} collectives", n)
        for k, v in s.items():
            print(f"  {k:36s} {v:9.3f}")
