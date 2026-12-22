#!/usr/bin/env python3
"""Screening while the algorithm changes: the shortened DeepSeek-V3 training (rc1-loop-steps/trm-mini.txt), SEED 1-4.

    python3 local/mini.py <directory in bin/> [NAME:KEY=VALUE[,KEY=VALUE] ...]      runs what is missing, then prints the table

"base" without keys is always included. Batches: runs/*/*-rc1-debug-mini-<directory>. Differences are paired by SEED.
top20: mean of the 20 highest queue events (one event: a switch port above 20 KB), steadier than the single maximum.
"""
import collections, json, statistics as st, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import bench as b
SEEDS = range(1, 5)


def measure(r):
    c = r / "mini.json"
    if c.is_file():
        return json.loads(c.read_text())
    conv, s5, coll, D = b.tools()
    (r / "summary.json").write_text(json.dumps(s5.run_metrics(r)))
    s, kind = json.loads((r / "summary.json").read_text()), D.ports(r)
    ev, pk = [], collections.defaultdict(int)
    for l in open(r / "raw/monitor/qlen.csv"):
        x = l.split(",")
        k = (x[1], x[2])
        if x[0][0] == "t" or (int(x[1]), int(x[2])) not in kind:
            continue
        q = int(x[5])
        if q > 20000:
            pk[k] = max(pk[k], q)
        elif pk[k]:
            ev.append(pk.pop(k))
    fct = sorted(int(l.split()[6]) / 1e6 for l in open(r / "raw/fct.txt"))
    cct = coll.summary(r)[0]
    m = dict(iter_ms=s["train_end_ns"] / 1e6, peak_MB=s["peak_qlen_bytes"] / 1e6, top20_MB=st.fmean(sorted(ev + list(pk.values()))[-20:]) / 1e6,
             cct_ms=cct["cct_mean_ms"], cct_p99=cct["cct_p99_ms"], fct_ms=st.fmean(fct), fct_p99=fct[int(.99 * len(fct))], pfc=s["pfc_pauses"])
    c.write_text(json.dumps(m))
    return m


def main():
    site, vs = sys.argv[1], {"base": {}}
    for v in sys.argv[2:]:
        n, _, ks = v.partition(":")
        vs[n] = dict(kv.split("=") for kv in ks.split(","))
    cases = []
    for n, keys in vs.items():
        c = b.settings("trm", "pronoia", "", keys)
        c.update(name=f"mini-pronoia_{n}", workload=str(b.REPO / "simai/experiments/rc1-loop-steps/trm-mini.txt"), timeout_s=3600)
        c["conf"]["BW_MON_INTERVAL"] = 100
        cases.append(c)
    b.runner("rc1-debug-mini", site, cases, list(SEEDS), int(__import__("os").environ.get("JOBS", b.default_jobs("train"))), False)
    d = b.batch("rc1-debug-mini", site)
    runs = [(n, s, d / f"mini-pronoia_{n}" / f"s{s}") for n in vs for s in SEEDS]
    with ProcessPoolExecutor(6) as p:
        m = {(n, s): x for (n, s, _), x in zip(runs, p.map(measure, [r[2] for r in runs]))}
    ks = list(m["base", 1])
    print(f"{'':14s}" + "".join(f"{k:>20s}" for k in ks))
    for n in vs:
        out = ""
        for k in ks:
            a = st.fmean(m[n, s][k] for s in SEEDS)
            dl, h = b.mean_ci([m[n, s][k] - m["base", s][k] for s in SEEDS])
            out += f"{a:8.3f}" + (" " * 12 if n == "base" else f"{dl:+6.3f}±{h:<5.3f}")
        print(f"{n:14s}{out}")


if __name__ == "__main__":
    main()
