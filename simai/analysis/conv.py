#!/usr/bin/env python3
"""Convergence and stability metrics of an rc1-conv batch (simai/experiments/rc1-conv), every algorithm side by side.

    python3 simai/analysis/conv.py <batch dir> [<batch dir> ...] [--csv out.csv]   (a later batch's case replaces an earlier one's)

Shared-bottleneck cases (stagger0, join, rtt, tor-rtt4, tor-join4): fairness.py's definitions (window from the last start
to 50 us before the first end; ratio and Jain of the senders' mean rates over the second half; conv = time after the last
start from which every 50 us window has max/min <= 1.1; rate CoV; time-weighted mean and sd of the busiest port's queue)
plus util = sum of the senders' mean rates / 400 Gb/s over the same half. A sender with zero rate makes ratio inf.
tor-burst (long flow GPU 16 -> 0 at 0, 16 x 1 MiB into GPU 0 at 1 ms):
  burst ms   last burst FCT end - 1 ms; ideal = 16 MiB with 60-byte headers per 1000-byte payload at 400 Gb/s
  pre Gbps   long flow's mean rate over [0.5, 1.0) ms
  dip Gbps   its lowest 50 us mean rate from 1 ms to the burst's end
  rec us     time from the burst's end until a 50 us window of the long flow is >= 90 % of pre; nan if never before its end
Per case: mean over SEEDs (95% CI t for the main metric). Uses simai/analysis/fairness.py (main checkout) for the helpers.
"""
import collections, csv, importlib.util, json, math, statistics, sys
from pathlib import Path
_p = Path(__file__).resolve().parent / "fairness.py"
if not _p.is_file():
    _p = Path("/home/claude/pronoia/simai/analysis/fairness.py")
_s = importlib.util.spec_from_file_location("fairness", _p)
fa = importlib.util.module_from_spec(_s)
_s.loader.exec_module(fa)
LINE = 400.0
BIN, WIN = fa.BIN, fa.WIN


def shared(run):
    fl = fa.flows(run)
    t_from = (max(f["start"] for f in fl) + BIN - 1) // BIN * BIN
    t_end = (min(f["end"] for f in fl) - WIN) // BIN * BIN
    rates = fa.host_rates(run, [f["src"] for f in fl])
    half = t_from + (t_end - t_from) // 2 // BIN * BIN
    m = [fa.mean_rate(rates[f["src"]], half, t_end) for f in fl]
    conv, t = None, t_from
    while t + WIN <= t_end:
        w = [fa.mean_rate(rates[f["src"]], t, t + WIN) for f in fl]
        if min(w) <= 0 or max(w) / min(w) > fa.CONV:
            conv = None
        elif conv is None:
            conv = t - t_from
        t += WIN
    cov = []
    for f in fl:
        xs = [rates[f["src"]].get(t, 0.0) for t in range(half + BIN, t_end + 1, BIN)]
        cov.append(statistics.pstdev(xs) / statistics.fmean(xs) if xs and statistics.fmean(xs) > 0 else float("nan"))
    q_mu, q_sd = fa.queue_stats(run, half, t_end)
    s = json.loads((run / "summary.json").read_text())
    return dict(ratio=max(m) / min(m) if min(m) > 0 else math.inf, jain=sum(m) ** 2 / (len(m) * sum(x * x for x in m)),
                conv_us=None if conv is None else conv / 1e3, util=sum(m) / LINE, cov=statistics.fmean(cov),
                q_kb=q_mu, q_sd=q_sd, peak_kb=s["peak_qlen_bytes"] / 1e3, pfc=s["pfc_pauses"])


def burst(run):
    fl = fa.flows(run)
    long = max(fl, key=lambda f: f["end"] - f["start"]) if False else [f for f in fl if f["src"] == 16][0]
    b = [f for f in fl if f["src"] != 16]
    t0 = min(f["start"] for f in b)
    t_b = max(f["end"] for f in b)
    ideal = 16 * 2 ** 20 / 1000 * 1060 * 8 / LINE                      # ns
    r = fa.host_rates(run, [16])[16]
    pre = fa.mean_rate(r, 500_000, 1_000_000)
    dip, t = math.inf, t0
    while t + WIN <= t_b:
        dip = min(dip, fa.mean_rate(r, t, t + WIN)); t += BIN
    rec, t = float("nan"), (t_b + BIN - 1) // BIN * BIN
    while t + WIN <= long["end"]:
        if fa.mean_rate(r, t, t + WIN) >= 0.9 * pre:
            rec = (t - t_b) / 1e3; break
        t += BIN
    s = json.loads((run / "summary.json").read_text())
    return dict(burst_ms=(t_b - t0) / 1e6, ideal_ms=ideal / 1e6, pre=pre, dip=dip if dip < math.inf else float("nan"), rec_us=rec,
                long_ms=long["fct"] / 1e6, peak_kb=s["peak_qlen_bytes"] / 1e3, pfc=s["pfc_pauses"])


def ci(xs):
    xs = [x for x in xs if x is not None and not (isinstance(x, float) and math.isnan(x))]
    if not xs:
        return float("nan"), float("nan"), 0
    n = len(xs)
    if any(math.isinf(x) for x in xs):
        return math.inf, float("nan"), n
    return statistics.fmean(xs), (fa.T95.get(n - 1, 1.96) * statistics.stdev(xs) / math.sqrt(n) if n > 1 else float("nan")), n


def main():
    args = sys.argv[1:]
    out_csv = None
    if "--csv" in args:
        i = args.index("--csv"); out_csv = args[i + 1]; del args[i:i + 2]
    rows = {}
    for batch in map(Path, args):
        got = collections.defaultdict(list)
        for run in sorted(p for p in batch.glob("*/s*") if p.name[1:].isdigit()):
            if (run / "summary.json").is_file():
                c = run.parent.name
                got[c].append(burst(run) if c.startswith("tor-burst") else shared(run))
        rows.update(got)
    table = []
    for c in sorted(rows):
        r = rows[c]
        d = {"case": c, "n": len(r)}
        for k in r[0]:
            mu, h, n = ci([x[k] for x in r])
            d[k] = mu
            if k in ("ratio", "conv_us", "burst_ms", "rec_us"):
                d[k + "_ci"] = h
            if k == "conv_us":
                d["conv_runs"] = n
            if k == "rec_us":
                d["rec_runs"] = n
        d["pfc"] = sum(x["pfc"] for x in r)
        table.append(d)
    for d in table:
        print(" ".join(f"{k}={v:.4g}" if isinstance(v, float) else f"{k}={v}" for k, v in d.items()))
    if out_csv:
        keys = sorted({k for d in table for k in d}, key=lambda k: (k != "case", k))
        with open(out_csv, "w", newline="") as f:
            w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(table)


if __name__ == "__main__":
    main()
