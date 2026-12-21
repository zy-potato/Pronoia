#!/usr/bin/env python3
"""Two-job sharing metrics of an rc1-mjob batch (simai/experiments/rc1-mjob).

    python3 simai/analysis/mjob.py <batch dir> [--csv out.csv]

mj-share (job A = GPU 16, 32; job B = GPU 8-15; all into GPU 0): over the second half of the window in which all 10
flows send (from the last start to 50 us before the first end), each job's share of the summed rate (flow-fair share:
A 0.2, B 0.8), Jain over the 10 flows, max/min flow rate, time-weighted mean queue of the busiest port, peak, PFC.
mj-burst (job A = GPU 16, 32, 48, 64 long flows; job B = 3 waves of 16 x 1 MiB at 1, 2, 3 ms): per wave the completion
time (last FCT end - wave start) over the line-rate ideal with 60-byte headers per 1000-byte payload, job A's summed
rate over [0.5, 1) ms (before), its lowest 50 us mean during the waves, its mean over [3.5, 4) ms, job A's max/min flow
rate in [0.5, 1) ms, peak queue, PFC. Uses fairness.py (main checkout) for the helpers.
"""
import collections, csv, importlib.util, json, math, statistics, sys
from pathlib import Path
_p = Path("/home/claude/pronoia/simai/analysis/fairness.py")
_s = importlib.util.spec_from_file_location("fairness", _p)
fa = importlib.util.module_from_spec(_s); _s.loader.exec_module(fa)
BIN, WIN, LINE = fa.BIN, fa.WIN, 400.0


def share(run):
    fl = fa.flows(run)
    t_from = (max(f["start"] for f in fl) + BIN - 1) // BIN * BIN
    t_end = (min(f["end"] for f in fl) - WIN) // BIN * BIN
    r = fa.host_rates(run, [f["src"] for f in fl])
    half = t_from + (t_end - t_from) // 2 // BIN * BIN
    m = {f["src"]: fa.mean_rate(r[f["src"]], half, t_end) for f in fl}
    A = sum(m[s] for s in (16, 32)); tot = sum(m.values())
    xs = list(m.values())
    q, qsd = fa.queue_stats(run, half, t_end)
    s = json.loads((run / "summary.json").read_text())
    return dict(shareA=A / tot, jain=tot ** 2 / (len(xs) * sum(x * x for x in xs)),
                ratio=max(xs) / min(xs) if min(xs) > 0 else math.inf, util=tot / LINE, q_kb=q,
                peak_kb=s["peak_qlen_bytes"] / 1e3, pfc=s["pfc_pauses"], window_us=(t_end - t_from) / 1e3)


def burst(run):
    fl = fa.flows(run)
    A = (16, 32, 48, 64)
    r = fa.host_rates(run, list(A))
    tot = collections.defaultdict(float)
    for s in A:
        for t, v in r[s].items():
            tot[t] += v
    ideal = 16 * 2 ** 20 / 1000 * 1060 * 8 / LINE
    waves = []
    for t0 in (1_000_000, 2_000_000, 3_000_000):
        e = max(f["end"] for f in fl if f["src"] >= 96 and abs(f["start"] - t0) < 1000)
        waves.append((e - t0) / ideal)
    t_last = max(f["end"] for f in fl if f["src"] >= 96)
    dip, t = math.inf, 1_000_000
    while t + WIN <= t_last:
        dip = min(dip, fa.mean_rate(tot, t, t + WIN)); t += BIN
    pre = [fa.mean_rate(r[s], 500_000, 1_000_000) for s in A]
    s = json.loads((run / "summary.json").read_text())
    return dict(wave1=waves[0], wave2=waves[1], wave3=waves[2], A_before=fa.mean_rate(tot, 500_000, 1_000_000), A_dip=dip,
                A_after=fa.mean_rate(tot, 3_500_000, 4_000_000), A_ratio=max(pre) / min(pre) if min(pre) > 0 else math.inf,
                peak_kb=s["peak_qlen_bytes"] / 1e3, pfc=s["pfc_pauses"])


def main():
    args = sys.argv[1:]; out_csv = None
    if "--csv" in args:
        i = args.index("--csv"); out_csv = args[i + 1]; del args[i:i + 2]
    rows = {}
    for batch in map(Path, args):
        got = collections.defaultdict(list)
        for run in sorted(p for p in batch.glob("*/s*") if p.name[1:].isdigit()):
            if (run / "summary.json").is_file():
                c = run.parent.name
                got[c].append(burst(run) if c.startswith("mj-burst") else share(run))
        rows.update(got)
    table = []
    for c in sorted(rows):
        d = {"case": c, "n": len(rows[c])}
        for k in rows[c][0]:
            v = [x[k] for x in rows[c]]
            d[k] = sum(v) if k == "pfc" else (math.inf if any(math.isinf(x) for x in v) else statistics.fmean(v))
        table.append(d)
        print(" ".join(f"{k}={v:.4g}" if isinstance(v, float) else f"{k}={v}" for k, v in d.items()))
    if out_csv:
        keys = sorted({k for d in table for k in d}, key=lambda k: (k != "case", k))
        with open(out_csv, "w", newline="") as f:
            w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(table)


if __name__ == "__main__":
    main()
