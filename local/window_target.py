#!/usr/bin/env python3
"""Trial (user, 2026-12-28): the target queueing delay from the congestion window mu RTT, as Swift does, instead of the delivery rate mu.

    python3 local/window_target.py run|table        table writes results/local/window-target.csv, one row per run, and prints the summary

q* = D sqrt(C RTT_max / (mu RTT)), RTT: of the last packet of the batch, from sending it to receiving its ACK, queueing included. Nothing
else changes: PRONOIA_TARGET 1 on bin/pronoia-window-target = the final simulator + local/patches/pronoia-window-target.patch
(local/setup.sh --window-target). rtt4 and join4, the 15 sets of starts x SEED 1 of rc1-local-small, whose runs of the final version are
the ones to compare with.

r1-r4: the flows in the order of their senders, 8, 9 (same rack as the receiver, base RTT 4.162 us), 16, 32 (other racks, 8.324 us).
Steady part: from 1 ms after the last start to 50 us before the end of the first flow that ends (the end used in convergence.csv), in whole
10 us bins. converged, conv_ms: as in convergence.csv, from some time after the last start on, max / min <= 1.1 in every 50 us window.
"""
import csv, statistics as st, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench

SITE, EXP, SCEN, SENDERS = "pronoia-window-target", "rc1-local-wtarget", ("rtt4", "join4"), (8, 9, 16, 32)
NAMES = [f"{s}-j{j}" for s in SCEN for j in range(15)]


def measure(run):
    conv, *_ = bench.tools()
    fa, B = conv.fa, conv.BIN
    f = {x["src"]: x for x in fa.flows(run)}
    assert sorted(f) == sorted(SENDERS), run
    a = (max(x["start"] for x in f.values()) + 1_000_000 + B - 1) // B * B
    b = (min(x["end"] for x in f.values()) - conv.WIN) // B * B
    r = fa.host_rates(run, SENDERS)
    v = [fa.mean_rate(r[s], a, b) for s in SENDERS]
    c = bench.measure(run, run.parent.name.split("-")[0] + "-j0")
    return dict(rates=v, ratio=max(v) / min(v), conv_ms=c["converge_ms"], q_kb=fa.queue_stats(run, a, b)[0], pfc=c["pfc"], steady_ms=(b - a) / 1e6,
                jitter=";".join(f"{f[s]['start'] / 1e3:.3f}" for s in SENDERS))


def main():
    if sys.argv[1:] == ["run"]:
        return bench.runner(EXP, SITE, [bench.settings(n, "pronoia", "wtarget", {"PRONOIA_TARGET": 1}) for n in NAMES], [1], 4, False)
    if sys.argv[1:] != ["table"]:
        sys.exit(__doc__)
    b, old = bench.batch(EXP, SITE), bench.batch("rc1-local-small", "pronoia")
    for x, n in [(b, f"{n}-pronoia_wtarget") for n in NAMES] + [(old, f"{n}-pronoia") for n in NAMES]:
        assert bench.state(x, n, 1) == "finished", n
    with ProcessPoolExecutor(4) as ex:
        m = list(ex.map(measure, [b / f"{n}-pronoia_wtarget/s1" for n in NAMES] + [old / f"{n}-pronoia/s1" for n in NAMES]))
    new, ref = dict(zip(NAMES, m)), dict(zip(NAMES, m[len(NAMES):]))
    with open(bench.OUT / "window-target.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow("scene seed jitter r1 r2 r3 r4 ratio converged conv_ms q_kb pfc".split())
        for n in NAMES:
            x = new[n]
            assert x["jitter"] == ref[n]["jitter"], n
            w.writerow([n.split("-")[0], 1, x["jitter"], *(f"{r:.4f}" for r in x["rates"]), f"{x['ratio']:.4f}", int(x["conv_ms"] is not None),
                        "" if x["conv_ms"] is None else f"{x['conv_ms']:.3f}", f"{x['q_kb']:.3f}", x["pfc"]])
    for s in SCEN:
        for label, d in (("window target", new), ("final version", ref)):
            x = [d[n] for n in NAMES if n.startswith(s)]
            ci = lambda v: "%.2f ± %.2f" % bench.mean_ci(v)
            t = [y["conv_ms"] for y in x if y["conv_ms"] is not None]
            print(f"{s}, {label}: {len(x)} runs, steady part {min(y['steady_ms'] for y in x):.2f}-{max(y['steady_ms'] for y in x):.2f} ms")
            print("   short RTT", ci([st.fmean(y["rates"][:2]) for y in x]), "| long RTT", ci([st.fmean(y["rates"][2:]) for y in x]), "Gb/s | each flow",
                  *("%.2f" % st.fmean(y["rates"][i] for y in x) for i in range(4)), "| ratio", ci([y["ratio"] for y in x]))
            print("   converged", len(t), "of", len(x), "in", ci(t) + " ms" if t else "-", "| queue", ci([y["q_kb"] for y in x]), "KB | PFC", sum(y["pfc"] for y in x))


if __name__ == "__main__":
    main()
