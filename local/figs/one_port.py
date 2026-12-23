#!/usr/bin/env python3
"""Queue length and throughput of ONE port under all four algorithms, SEED 1, DeepSeek-V3, weak scaling (paper figure 5 b, c).

    nice python3 local/figs/one_port.py          writes results/local/train-weak-{128,256}-one-port.csv

The port has to be the same for all algorithms, or the curves cannot be compared:
  128 GPUs  145/17, the only port that is among the five busiest of each of the four algorithms
  256 GPUs  294/18, among the five busiest of Pronoia, OSCAR and DCQCN (HPCC's five busiest hold no port of the others);
            of the two such ports the one where the queue of Pronoia is the longer
Bins of 100 us, queue = mean over the bin; time 0 = start of the first flow of the run.
"""
import csv, json, subprocess, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUNS, OUT = REPO.parent / "runs/202612", REPO / "results/local"
BIN = 100_000
LOCAL = {"dcqcn": "1222-rc1-local-train-base/trm256-dcqcn", "hpcc": "1222-rc1-local-train-base/trm256-hpcc",
         "oscar": "1223-rc1-local-train-oscar/trm256-oscar", "pronoia": "1223-rc1-local-train-pronoia/trm256-pronoia"}
CLOUD = {"dcqcn": ("origin/e2-e3-specs", "runs/202612/1220-rc1-t5-base-paper/trm-tor-dcqcn/s1/derived.json"),
         "hpcc": ("origin/e2-e3-specs", "runs/202612/1220-rc1-t5-base-paper/trm-tor-hpcc/s1/derived.json"),
         "oscar": ("origin/pronoia-oscar-swift", "runs/202612/1221-rc1-oscar-swift-trm-tor/trm-tor-oscar/s1/derived.json")}


def from_raw(algo, node, port):
    """the same sums as simai/analysis/train_detail.py, for a given port"""
    run = RUNS / LOCAL[algo] / "s1"
    t0 = min(int(l.split()[5]) for l in open(run / "raw/fct.txt"))
    t1 = json.loads((run / "summary.json").read_text())["train_end_ns"]
    key = f",{node},{port},"
    pick = lambda f: [l.split(",") for l in open(run / "raw/monitor" / f) if key in l and l.split(",", 1)[1].startswith(key[1:])]
    q, g = defaultdict(float), defaultdict(float)
    rows = [(int(x[0]), int(x[5])) for x in pick("qlen.csv")]
    for (a, v), (b, _) in zip(rows, rows[1:] + [(t1, 0)]):
        a, b = max(a, t0), min(b, t1)
        while a < b and v:
            i = (a - t0) // BIN
            e = min(b, t0 + (i + 1) * BIN)
            q[i] += v * (e - a) / BIN
            a = e
    for x in pick("bw.csv"):
        if t0 < int(x[0]) <= t1 + BIN:
            g[(int(x[0]) - 1 - t0) // BIN] += float(x[3])
    return [(q[i], g[i]) for i in range((t1 - t0 + BIN - 1) // BIN)]


def kept(ports, node, port, q):
    p = next(p for p in ports if (p["node"], p["port"]) == (node, port))
    assert p["bin_ns"] == BIN
    return list(zip(p[q], p["gbps"]))


def write(gpus, node, port, series):
    p = OUT / f"train-weak-{gpus}-one-port.csv"
    with open(p, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("case algorithm seed node port time_ms queue_KB gbps".split())
        for a, s in series.items():
            for i, (q, g) in enumerate(s):
                w.writerow(["trm" + (gpus if gpus != "128" else ""), a, 1, node, port, f"{(i + .5) * BIN / 1e6:.2f}", f"{q / 1000:.2f}", f"{g:.1f}"])
    print(p.relative_to(REPO), {a: len(s) for a, s in series.items()})


def main():
    git = lambda ref, path: json.loads(subprocess.check_output(["git", "-C", str(REPO), "show", f"{ref}:{path}"]))
    s = {a: kept(git(*c)["hot"]["top5"], 145, 17, "q_mean") for a, c in CLOUD.items()}
    s["pronoia"] = kept(json.loads((RUNS / "1223-rc1-local-train-pronoia/trm-pronoia/s1/detail.json").read_text())["busiest"], 145, 17, "queue_bytes")
    write("128", 145, 17, s)
    with ProcessPoolExecutor(2) as ex:
        write("256", 294, 18, dict(zip(LOCAL, ex.map(from_raw, LOCAL, [294] * 4, [18] * 4))))


if __name__ == "__main__":
    sys.exit(main())
