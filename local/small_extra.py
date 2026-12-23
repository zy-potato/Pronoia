#!/usr/bin/env python3
"""Two small experiments on the final Pronoia (user, 2026-12-24): target queue scan, clock error. Small scenarios, Pronoia only.

    python3 local/small_extra.py run dscan|clock [--jobs N] [--only <regular expression>] [--dry-run]
    python3 local/small_extra.py table dscan|clock          writes results/local/{dscan,clock}.csv and -runs.csv

dscan   PRONOIA_D_FRAC 0 ... 1 (D / RTT_max), N = 8, on bin/pronoia (the final simulator, unchanged)
clock   clock error, on bin/pronoia-clock = the final simulator + local/patches/pronoia-clock.patch (local/setup.sh --clock)
          fixed   every host has one offset, uniform in [-eps, eps], for the whole run; all its time stamps use it
          noise   every time stamp of every packet (sent, received) has its own error, uniform in [-eps, eps]
Scenarios: join4 (15 sets of starts x SEED 1) and inc16x16m (3 sets of starts x SEED 1-5): 15 runs per value, as in bench.py.
The clock seed of a run is 1000 (j + 1) + SEED for set of starts j; it is the same for every eps, so the same draws are scaled by eps.

Steady part, one rule for everything (that of analysis/conv.py): W = from the start of the last flow to 50 us before the end of
the first flow that ends, in whole 10 us bins; the steady part is the second half of W. Bottleneck: the port to GPU 0 (node 144, port 1).
"""
import argparse, csv, json, re, statistics as st, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench

DFRAC = {"d0": 0, "d002": 0.02, "d005": 0.05, "d010": 0.1, "d1_7": "0.142857142857142857", "d025": 0.25, "d050": 0.5, "d100": 1}
EPS = (0, 50, 100, 200, 400, 1000)
MODE = {"fixed": 1, "noise": 2}
SCEN = {"join4": 15, "inc16x16m": 3}                    # sets of starts
FIELDS = "start_us end_us throughput_gbps queue_KB fastest_gbps slowest_gbps completion_ms pfc".split()
SHOW = {"dscan": ["throughput_gbps", "queue_KB", "completion_ms", "pfc"],
        "clock": ["throughput_gbps", "queue_KB", "fastest_gbps", "slowest_gbps", "completion_ms", "pfc"]}
SITE = {"dscan": "pronoia", "clock": "pronoia-clock"}


def cases(exp):
    out = []
    for s, n in SCEN.items():
        for j in range(n):
            var = {v: {"PRONOIA_D_FRAC": d} for v, d in DFRAC.items()} if exp == "dscan" else \
                  {f"{m}{e}": {"PRONOIA_CLOCK": k, "PRONOIA_CLOCK_EPS": e, "PRONOIA_CLOCK_SEED": j + 1} for m, k in MODE.items() for e in EPS}
            out += [bench.settings(f"{s}-j{j}", "pronoia", v, k) for v, k in var.items()]
    return out


def seeds(name):
    return range(1, 2) if name.startswith("join4") else range(1, 6)


def measure(run):
    conv, *_ = bench.tools()
    fa = conv.fa
    f = fa.flows(run)
    B, W = conv.BIN, conv.WIN
    a = (max(x["start"] for x in f) + B - 1) // B * B
    b = (min(x["end"] for x in f) - W) // B * B
    mid = a + (b - a) // 2 // B * B
    m = dict(l for l in csv.reader(open(run / "raw/monitor/meta.csv")) if len(l) == 2)
    assert b - mid >= W and b <= int(m["mon_end_ns"]), (run, a, b, m["mon_end_ns"])
    port = [r for r in csv.DictReader(open(run / "raw/monitor/bw.csv")) if r["node"] == "144" and r["port"] == "1"]
    thr = fa.mean_rate({int(r["time_ns"]): float(r["bw_gbps"]) for r in port}, mid, b)
    q = [(int(r["time_ns"]), int(r["port_bytes"])) for r in csv.DictReader(open(run / "raw/monitor/qlen.csv")) if r["node"] == "144" and r["port"] == "1"]
    area = sum(v * max(0, min(t2, b) - max(t, mid)) for (t, v), (t2, _) in zip(q, q[1:] + [(b, 0)]))
    r = fa.host_rates(run, [x["src"] for x in f])
    v = [fa.mean_rate(r[x["src"]], mid, b) for x in f]
    pfc = sum(1 for l in open(run / "raw/monitor/pfc.csv") if l.rstrip().endswith(",1"))          # type 1: pause
    return [mid / 1e3, b / 1e3, thr, area / (b - mid) / 1e3, max(v), min(v), (max(x["end"] for x in f) - min(x["start"] for x in f)) / 1e6, pfc]


def table(exp):
    b = bench.batch(f"rc1-local-{exp}", SITE[exp])
    todo, bad = [], {}
    build = (bench.ROOT / "bin" / SITE[exp] / "VERSION").read_text().strip()
    if old := bench.stale(b, cases(exp), build):
        sys.exit(f"error: no table: {old}")
    for c in cases(exp):
        for s in seeds(c["name"]):
            scen, v = c["name"].split("-j")[0], c["name"].split("_", 1)[1]
            state = bench.state(b, c["name"], s)
            (todo.append((scen, v, c["name"], s)) if state == "finished" else bad.setdefault((scen, v), []).append(f"{c['name']}/s{s}: {state}"))
    with ProcessPoolExecutor(2) as ex:
        got = list(ex.map(measure, [b / n / f"s{s}" for *_, n, s in todo], chunksize=8))
    key = lambda v: (f"{float(DFRAC[v]):.6g}",) if exp == "dscan" else (re.match(r"\D+", v)[0], re.search(r"\d+", v)[0])
    head = ["D_FRAC"] if exp == "dscan" else ["clock_error", "eps_ns"]
    with open(bench.OUT / f"{exp}-runs.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario", *head, "starts", "seed", *(["clock_seed"] if exp == "clock" else []), "steady_from_us", "steady_to_us", *FIELDS[2:]])
        for (scen, v, n, s), m in zip(todo, got):
            j = int(re.search(r"-j(\d+)", n)[1])
            w.writerow([scen, *key(v), j, s, *([1000 * (j + 1) + s] if exp == "clock" else []), *(f"{x:.10g}" if i in (0, 1, 7) else f"{x:.4f}" for i, x in enumerate(m))])
    with open(bench.OUT / f"{exp}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario", *head, "runs", "runs_failed", *(x for k in SHOW[exp] for x in (f"{k}_mean", f"{k}_ci95"))])
        for k in dict.fromkeys((c["name"].split("-j")[0], c["name"].split("_", 1)[1]) for c in cases(exp)):
            rows = [m for (scen, v, *_), m in zip(todo, got) if (scen, v) == k]
            cells = [f"{x:.4f}" for h in SHOW[exp] for x in bench.mean_ci([m[FIELDS.index(h)] for m in rows])] if rows else []
            w.writerow([k[0], *key(k[1]), len(rows), len(bad.get(k, [])), *cells])
    print(open(bench.OUT / f"{exp}.csv").read(), *(f"not finished: {x}" for v in bad.values() for x in v), sep="\n")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["run", "table"]); p.add_argument("exp", choices=list(SITE))
    p.add_argument("--jobs", type=int, default=2); p.add_argument("--only"); p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    if a.what == "table":
        return table(a.exp)
    c = [x for x in cases(a.exp) if not a.only or re.search(a.only, x["name"])]
    for group in ([x for x in c if x["name"].startswith("join4")], [x for x in c if not x["name"].startswith("join4")]):
        if group:
            bench.runner(f"rc1-local-{a.exp}", SITE[a.exp], group, list(seeds(group[0]["name"])), a.jobs, a.dry_run)


if __name__ == "__main__":
    main()
