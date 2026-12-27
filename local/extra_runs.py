#!/usr/bin/env python3
"""Two small sets of runs for the figures (user, 2026-12-24, 2026-12-28): four algorithms, SEED 1, simulators and parameters as in bench.py.

    python3 local/extra_runs.py run stair4|topo256 [--jobs N] [--only SIMULATOR] [--dry-run]
    python3 local/extra_runs.py table stair4|topo256

stair4    T-ToR_128g, local/flows/stair4.txt: four flows into GPU 0 start 2 ms apart; the sizes are such that with equal shares they also
          end 2 ms apart. Writes results/local/stair4-{rates,queue,runs}.csv:
            rates   every sender, bins of 10 us (time_ms = end of the bin) from its start to its end; bins without traffic are 0
            queue   the port to GPU 0, mean over time and largest value in the 10 us before time_ms
            runs    start, end and completion time of every flow
          stair4-j1..j14: the same with moved start times (as join4). Writes results/local/stair4-fct-gap.csv, 15 runs of each algorithm
          (stair4 = start set 0): completion times of the four flows, and the largest minus the smallest.
topo256   join4-j0, inc32x16m-j0, burst-j0 with the same flow files on T-ToR_256g, next to the runs of bench.py on T-ToR_128g.
          Writes results/local/topo256-check.csv, the metrics of convergence.csv and incast.csv; empty: not reached.
"""
import argparse, csv, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench

CASES = {"stair4": ["stair4"] + [f"stair4-j{j}" for j in range(1, 15)], "topo256": ["join4-j0", "inc32x16m-j0", "burst-j0"]}
BIN = 10_000


def settings(exp, case, algo):
    c = bench.settings(case, algo, "", {})
    if exp == "topo256":
        c.update(topology=bench.TOR.replace("128", "256"), workload=str(bench.HERE / "flows/idle_256g_workload.txt"))
    return c


def run_dir(exp, case, algo):
    b = bench.batch(f"rc1-local-{exp}", bench.SITE[algo])
    c = settings(exp, case, algo) if exp in CASES else bench.settings(case, algo, "", {})
    if not b or bench.state(b, c["name"], 1) != "finished":
        sys.exit(f"error: {exp} {c['name']} has not finished")
    if old := bench.stale(b, [c], (bench.ROOT / "bin" / bench.SITE[algo] / "VERSION").read_text().strip()):
        sys.exit(f"error: {old}")
    return b / c["name"] / "s1"


def stair4():
    fa = bench.tools()[0].fa
    rates, queue, runs = [], [], []
    for a in bench.ALGOS:
        r = run_dir("stair4", "stair4", a)
        f = sorted(([fa.node(x[0]), fa.node(x[1]), int(x[4]), int(x[5]), int(x[5]) + int(x[6])] for x in map(str.split, open(r / "raw/fct.txt"))), key=lambda x: x[3])
        last = max(x[4] for x in f)
        m = dict(x for x in csv.reader(open(r / "raw/monitor/meta.csv")) if len(x) == 2)
        assert len(f) == 4 and int(m["mon_end_ns"]) > last, r
        v = fa.host_rates(r, [x[0] for x in f])
        for s, d, size, t0, t1 in f:
            runs.append(["stair4", a, 1, s, d, size, f"{t0 / 1e6:.6f}", f"{t1 / 1e6:.6f}", f"{(t1 - t0) / 1e6:.6f}"])
            rates += [["stair4", a, s, f"{t / 1e6:.3f}", f"{v[s].get(t, 0.0):.2f}"] for t in range(t0 // BIN * BIN + BIN, (t1 + BIN - 1) // BIN * BIN + 1, BIN)]
        q = [(int(x["time_ns"]), int(x["port_bytes"])) for x in csv.DictReader(open(r / "raw/monitor/qlen.csv")) if (x["node"], x["port"]) == ("144", "1")]
        end = (last + BIN - 1) // BIN * BIN
        area, top = [0.0] * (end // BIN), [0] * (end // BIN)
        for (t, b), (t2, _) in zip(q, q[1:] + [(end, 0)]):               # a row holds until the port's next one
            t2 = min(t2, end)
            while t < t2:
                i = t // BIN; e = min(t2, (i + 1) * BIN)
                area[i] += b * (e - t); top[i] = max(top[i], b); t = e
        queue += [["stair4", a, f"{(i + 1) * BIN / 1e6:.3f}", f"{area[i] / BIN / 1e3:.3f}", f"{top[i] / 1e3:.3f}"] for i in range(len(area))]
    for name, head, rows in (("rates", "scenario algorithm sender time_ms gbps", rates), ("queue", "scenario algorithm time_ms queue_mean_KB queue_max_KB", queue),
                             ("runs", "scenario algorithm seed sender receiver size_bytes start_ms end_ms fct_ms", runs)):
        with open(bench.OUT / f"stair4-{name}.csv", "w", newline="") as h:
            w = csv.writer(h); w.writerow(head.split()); w.writerows(rows)
    print(*(",".join(map(str, x)) for x in runs), sep="\n")
    stair4_gap()


def stair4_gap():
    out, gap = [], {}
    for a in bench.ALGOS:
        for j, c in enumerate(CASES["stair4"]):
            r = run_dir("stair4", c, a)
            fa = bench.tools()[0].fa
            f = {fa.node(x[0]): (int(x[4]), int(x[5]), int(x[6])) for x in map(str.split, open(r / "raw/fct.txt"))}
            want = {int(x[0]): (int(x[4]), round(float(x[5]) * 1e9)) for x in map(str.split, open(bench.FLOWS / f"{c}.txt")) if len(x) == 6}
            assert {s: x[:2] for s, x in f.items()} == want and len(f) == 4, r
            t = [f[s][2] / 1e6 for s in want]
            gap.setdefault(a, []).append(max(t) - min(t))
            out.append([a, 1, j, ";".join(f"{x[1] / 1e3:.3f}" for x in want.values()), *(f"{x:.6f}" for x in t), f"{gap[a][-1]:.6f}"])
    with open(bench.OUT / "stair4-fct-gap.csv", "w", newline="") as h:
        w = csv.writer(h); w.writerow("algorithm seed start_set start_us fct_ms_8 fct_ms_16 fct_ms_9 fct_ms_32 fct_gap_ms".split()); w.writerows(out)
    for a, v in gap.items():
        print(f"{a:8} mean %.3f ± %.3f ms" % bench.mean_ci(v), f"min {min(v):.3f} max {max(v):.3f} |", *(f"{x:.3f}" for x in v))
    for a in bench.ALGOS[:-1]:
        print(f"{a} - pronoia, same starts: %.3f ± %.3f ms" % bench.mean_ci([x - y for x, y in zip(gap[a], gap["pronoia"])]))


def topo256():
    out = []
    for c in CASES["topo256"]:
        for a in bench.ALGOS:
            x, y = (bench.measure(run_dir(e, c, a), c) for e in ("small", "topo256"))
            out += [[c, a, 1, k, *("" if v is None else f"{v:.6g}" for v in (x[k], y[k])), "" if None in (x[k], y[k]) else f"{y[k] - x[k]:.6g}"] for k in x]
    with open(bench.OUT / "topo256-check.csv", "w", newline="") as h:
        w = csv.writer(h); w.writerow("case algorithm seed metric T-ToR_128g T-ToR_256g difference".split()); w.writerows(out)
    print(*(",".join(map(str, x)) for x in out), sep="\n")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["run", "table"]); p.add_argument("exp", choices=list(CASES))
    p.add_argument("--jobs", type=int, default=1); p.add_argument("--dry-run", action="store_true")
    p.add_argument("--only", choices=list(dict.fromkeys(bench.SITE.values())))
    a = p.parse_args()
    if a.what == "table":
        return globals()[a.exp]()
    for site in [a.only] if a.only else dict.fromkeys(bench.SITE.values()):
        bench.runner(f"rc1-local-{a.exp}", site, [settings(a.exp, c, g) for c in CASES[a.exp] for g in bench.ALGOS if bench.SITE[g] == site], [1], a.jobs, a.dry_run)


if __name__ == "__main__":
    main()
