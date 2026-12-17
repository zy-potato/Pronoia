#!/usr/bin/env python3
"""rc1-pronoia-rev: the measured flow GPU 8 -> 0 under reverse load (simai/experiments/rc1-pronoia-rev).

    python3 simai/analysis/rev_summary.py <batch dir>

Per case (mean ± 95% CI over the SEEDs): FCT of 8 -> 0 in ms (ideal: 128 MiB with 60-byte headers at 400 Gb/s plus
the pair's base RTT), the reverse flows' mean FCT, peak queue, and for Pronoia runs (PRONOIA_TRACE 2) the queueing of
the measured flow's ACKs on the way back (rev minus the pair's smallest rev), mean and P99 in ns.
"""
import collections, json, math, statistics, sys
from pathlib import Path
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776}
IDEAL = (134217728 + 32768 * 60) * 8 / 400 + 4170  # ns; 4.17 us same-rail base RTT


def node(h):
    ip = int(h, 16) - 0x0b000001
    return (ip >> 16) * 256 + ((ip >> 8) & 0xff)


def run_metrics(run):
    meas, rev = None, []
    for l in open(run / "raw" / "fct.txt"):
        x = l.split()
        if node(x[0]) == 8 and node(x[1]) == 0:
            meas = int(x[6])
        else:
            rev.append(int(x[6]))
    s = json.loads((run / "summary.json").read_text())
    out = dict(fct=meas / 1e6, rev_fct=statistics.fmean(rev) / 1e6 if rev else float("nan"), peak=s["peak_qlen_bytes"] / 1e3)
    acks = run / "raw" / "pronoia_acks.txt"
    if acks.exists():
        xs = [int(l.split()[8]) for l in open(acks) if l.startswith("A ") and l.split()[2] == "8" and int(l.split()[8]) >= 0]
        b = min(xs)
        q = sorted(x - b for x in xs)
        out.update(rq_mean=statistics.fmean(q), rq_p99=q[int(.99 * (len(q) - 1))])
    return out


def ms(xs):
    mu = statistics.fmean(xs)
    ci = T95.get(len(xs) - 1, 1.96) * statistics.stdev(xs) / math.sqrt(len(xs)) if len(xs) > 1 else float("nan")
    return f"{mu:.4f}±{ci:.4f}"


def main():
    b = Path(sys.argv[1])
    g = collections.defaultdict(list)
    for run in sorted(b.glob("*/s[0-9]*")):
        if (run / "summary.json").exists():
            g[run.parent.name].append(run_metrics(run))
    print(f"# {b}  ideal FCT of 8 -> 0: {IDEAL / 1e6:.4f} ms")
    for case, r in sorted(g.items()):
        line = (f"{case:18s} n={len(r)}  FCT 8->0 ms {ms([x['fct'] for x in r])}  reverse flows FCT ms {ms([x['rev_fct'] for x in r]) if not math.isnan(r[0]['rev_fct']) else '-':>16s}"
                f"  peak KB {statistics.fmean(x['peak'] for x in r):7.0f}")
        if "rq_mean" in r[0]:
            line += f"  ACK reverse queueing ns mean {statistics.fmean(x['rq_mean'] for x in r):7.0f} P99 {statistics.fmean(x['rq_p99'] for x in r):7.0f}"
        print(line)


if __name__ == "__main__":
    main()
