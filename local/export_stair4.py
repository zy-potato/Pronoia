#!/usr/bin/env python3
"""stair4, the 15 sets of start times (0-14) of each algorithm (user, 2026-12-28), from the raw results of extra_runs.py; runs nothing.

    python3 local/export_stair4.py

Writes results/local/stair4-rates-each.csv.gz and stair4-runs-each.csv: the columns of stair4-rates.csv and stair4-runs.csv after a first
column start_set (0: the set without a move, the runs in those two files). Checks that the rows of set 0 are the lines of those files.
"""
import csv, gzip, io, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench, extra_runs as er

JOBS = [(j, c, a) for j, c in enumerate(er.CASES["stair4"]) for a in bench.ALGOS]


def one(job):
    j, c, a = job
    r, fa, B = er.run_dir("stair4", c, a), bench.tools()[0].fa, er.BIN
    f = sorted(((fa.node(x[0]), fa.node(x[1]), int(x[4]), int(x[5]), int(x[5]) + int(x[6])) for x in map(str.split, open(r / "raw/fct.txt"))), key=lambda x: x[3])
    want = [(int(x[0]), int(x[1]), int(x[4]), round(float(x[5]) * 1e9)) for x in map(str.split, open(bench.FLOWS / f"{c}.txt")) if len(x) == 6]
    m = dict(x for x in csv.reader(open(r / "raw/monitor/meta.csv")) if len(x) == 2)
    assert [x[:4] for x in f] == want and int(m["mon_end_ns"]) > max(x[4] for x in f), r
    v = fa.host_rates(r, [x[0] for x in f])
    rates, runs = [], []
    for s, d, size, t0, t1 in f:
        runs.append([j, "stair4", a, 1, s, d, size, f"{t0 / 1e6:.6f}", f"{t1 / 1e6:.6f}", f"{(t1 - t0) / 1e6:.6f}"])
        rates += [[j, "stair4", a, s, f"{t / 1e6:.3f}", f"{v[s].get(t, 0.0):.2f}"] for t in range(t0 // B * B + B, (t1 + B - 1) // B * B + 1, B)]
    return rates, runs


def text(old, rows):
    h = io.StringIO(newline="")
    w = csv.writer(h); w.writerow(["start_set"] + next(csv.reader(open(old)))); w.writerows(rows)
    zero = "".join(x.split(",", 1)[1] for x in h.getvalue().splitlines(True) if x.split(",", 1)[0] in ("start_set", "0"))
    assert zero.encode() == old.read_bytes(), f"set 0 differs from {old}"
    print(old.name, "set 0 identical,", len(rows), "rows")
    return h.getvalue().encode()


def main():
    with ProcessPoolExecutor(4) as ex:
        out = list(ex.map(one, JOBS))
    rates, runs = ([x for o in out for x in o[i]] for i in (0, 1))
    a, b = text(bench.OUT / "stair4-rates.csv", rates), text(bench.OUT / "stair4-runs.csv", runs)
    (bench.OUT / "stair4-rates-each.csv.gz").write_bytes(gzip.compress(a, mtime=0))
    (bench.OUT / "stair4-runs-each.csv").write_bytes(b)


if __name__ == "__main__":
    main()
