#!/usr/bin/env python3
"""Stage-3 fair-convergence metrics of an rc1-pronoia-fair batch (simai/experiments/rc1-pronoia-fair).

    python3 simai/analysis/fairness.py <batch dir> [--per-run]

Two-flow cases (stagger*, rtt, join), throughput of each sender from bw.csv (10 us bins, as SimAI-E2E's S2 test C2):
  window   from the later flow's start to 50 us before the earlier flow's end (both sending)
  ratio    max / min of the two mean rates over the second half of the window
  Jain     (a + b)^2 / (2 (a^2 + b^2)) of the same means
  conv     time after the later start from which every 50 us window has max / min <= 1.1 to the end of the window
           (a metric threshold, not a control-law constant); "none" when that never holds
Incast cases (ro51-n4-4m, tor-n16-4m, tor-n64-4m): makespan / ideal and peak queue from summary.json
(simai/analysis/rc1_pronoia.py, S5 definitions), slowest / fastest FCT from fct.txt.
Per case: mean, 95% CI half-width (t distribution), P50 and max over the SEEDs (5 SEEDs: P99 = max).
"""
import collections, csv, json, math, statistics, sys
from pathlib import Path

BIN = 10_000            # ns, BW_MON_INTERVAL 10 us
WIN = 50_000            # ns, convergence-time window
CONV = 1.1
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262}


def node(ip_hex):
    return (int(ip_hex, 16) >> 8) & 0xFFFF


def flows(run):
    out = []
    for line in open(run / "raw" / "fct.txt"):
        x = line.split()
        out.append(dict(src=node(x[0]), start=int(x[5]), end=int(x[5]) + int(x[6]), fct=int(x[6])))
    return out


def host_rates(run, nodes):
    """{node: {bin end ns: Gbps}} summed over the node's ports"""
    r = {n: collections.defaultdict(float) for n in nodes}
    with open(run / "raw" / "monitor" / "bw.csv") as f:
        rd = csv.reader(f)
        next(rd)
        for t, nd, _, g in rd:
            nd = int(nd)
            if nd in r:
                r[nd][int(t)] += float(g)
    return r


def mean_rate(r, t0, t1):
    """mean Gbps over [t0, t1) from 10 us bins (a row at t covers [t - BIN, t); missing bins are 0)"""
    bins = range(t0 + BIN, t1 + 1, BIN)
    return sum(r.get(t, 0.0) for t in bins) / max(1, len(bins))


def two_flow(run):
    fl = flows(run)
    assert len(fl) == 2, run
    t_from = max(f["start"] for f in fl)
    t_from = (t_from + BIN - 1) // BIN * BIN                  # first whole bin after the later start
    # the earlier flow's sender stops about an RTT before its FCT: leave out the last WIN before its end
    t_end = (min(f["end"] for f in fl) - WIN) // BIN * BIN
    rates = host_rates(run, [f["src"] for f in fl])
    half = t_from + (t_end - t_from) // 2 // BIN * BIN
    m = [mean_rate(rates[f["src"]], half, t_end) for f in fl]
    conv, t = None, t_from
    while t + WIN <= t_end:
        w = [mean_rate(rates[f["src"]], t, t + WIN) for f in fl]
        if min(w) <= 0 or max(w) / min(w) > CONV:
            conv = None
        elif conv is None:
            conv = t - t_from
        t += WIN
    ratio = max(m) / min(m)
    jain = sum(m) ** 2 / (2 * sum(x * x for x in m))
    s = json.loads((run / "summary.json").read_text())
    return dict(ratio=ratio, jain=jain, conv_us=None if conv is None else conv / 1e3, rates=m,
                window_us=(t_end - t_from) / 1e3, peak_q_kb=s["peak_qlen_bytes"] / 1e3, pfc=s["pfc_pauses"])


def incast(run):
    s = json.loads((run / "summary.json").read_text())
    fct = [f["fct"] for f in flows(run)]
    return dict(cct=s["makespan_over_ideal"], peak_q_kb=s["peak_qlen_bytes"] / 1e3, pfc=s["pfc_pauses"],
                spread=max(fct) / min(fct))


def stat(xs):
    xs = sorted(xs)
    n = len(xs)
    mu = statistics.fmean(xs)
    ci = T95.get(n - 1, 1.96) * statistics.stdev(xs) / math.sqrt(n) if n > 1 else float("nan")
    return mu, ci, statistics.median(xs), xs[-1]


def fmt(xs, f="{:.3f}"):
    mu, ci, p50, mx = stat(xs)
    return f"{f.format(mu)}±{f.format(ci)} p50 {f.format(p50)} max {f.format(mx)}"


def main():
    batch = Path(sys.argv[1])
    per_run = "--per-run" in sys.argv
    rows = collections.defaultdict(list)
    for run in sorted(p for p in batch.glob("*/s*") if p.name[1:].isdigit()):   # not s<N>.old-<time> (runner --force)
        if not (run / "summary.json").is_file():
            print(f"skip {run} (no summary.json)")
            continue
        case = run.parent.name
        res = incast(run) if case.startswith(("ro51-", "tor-")) else two_flow(run)
        rows[case].append(res)
        if per_run:
            print(run.relative_to(batch), {k: (round(v, 4) if isinstance(v, float) else v) for k, v in res.items()})
    print(f"# {batch}  (SimAI; 5 SEEDs per case unless noted; mean±95% CI, P50, max)")
    print("== two flows into GPU 0 on T-RO51_128g (128 MiB each); throughput share while both send")
    print(f"{'case':24} {'n':>2} {'max/min ratio':>36} {'Jain':>36}  {'converged (runs)':>16} {'conv us (mean of conv.)':>22} {'peak q KB':>10} {'PFC':>4}")
    for case in sorted(c for c in rows if not c.startswith(("ro51-", "tor-"))):
        r = rows[case]
        conv = [x["conv_us"] for x in r if x["conv_us"] is not None]
        print(f"{case:24} {len(r):2d} {fmt([x['ratio'] for x in r]):>36} {fmt([x['jain'] for x in r], '{:.4f}'):>36}  "
              f"{len(conv):>9d}/{len(r):<6d} {statistics.fmean(conv) if conv else float('nan'):22.0f} "
              f"{statistics.fmean(x['peak_q_kb'] for x in r):10.0f} {sum(x['pfc'] for x in r):4d}")
    print("== incast (S5 flow files, 4 MiB per flow): makespan / ideal, peak queue, slowest/fastest FCT")
    print(f"{'case':24} {'n':>2} {'makespan/ideal':>36} {'peak q KB':>40} {'FCT max/min':>36} {'PFC':>4}")
    for case in sorted(c for c in rows if c.startswith(("ro51-", "tor-"))):
        r = rows[case]
        print(f"{case:24} {len(r):2d} {fmt([x['cct'] for x in r], '{:.4f}'):>36} {fmt([x['peak_q_kb'] for x in r], '{:.0f}'):>40} "
              f"{fmt([x['spread'] for x in r]):>36} {sum(x['pfc'] for x in r):4d}")


if __name__ == "__main__":
    main()
