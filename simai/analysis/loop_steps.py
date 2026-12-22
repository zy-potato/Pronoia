#!/usr/bin/env python3
"""Small-scenario results of one step of the closed-loop simplification (simai/experiments/rc1-loop-steps).

    python3 simai/analysis/loop_steps.py collect <batch dir> <out.csv>      one row per run and metric
    python3 simai/analysis/loop_steps.py compare <old.csv> <new.csv>        paired by (starts, SEED)

Metrics: incN -> done_ms (first start to last end), spread (slowest / fastest FCT), peak_MB, q_kb (mean over the middle half), pfc; rtt4, join4 -> ratio,
conv_us, util, q_kb, peak_MB (conv.py's definitions); burst -> burst_ms, rec_us, peak_MB; rev -> done_ms of the measured flow.
A change counts when the 95% interval of the paired difference (15 pairs, t) excludes 0 and the mean moves by >= 1%.
"""
import csv, json, math, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import conv  # noqa: E402
T = {4: 2.776, 9: 2.262, 14: 2.145}
LOWER_IS_BETTER = {"done_ms", "spread", "peak_MB", "pfc", "ratio", "conv_us", "q_kb", "burst_ms", "rec_us"}
NEVER = 20000.0   # conv_us of a run whose rates never stay within 10% (longer than any run's shared window)


def one(run, scen):
    s = json.loads((run / "summary.json").read_text())
    if s.get("status") != "finished":
        raise SystemExit(f"{run}: {s.get('status')}")
    out = dict(peak_MB=s["peak_qlen_bytes"] / 1e6, pfc=s["pfc_pauses"])
    fl = conv.fa.flows(run)
    if scen.startswith("inc"):
        f = [x["fct"] for x in fl]
        t0, t1 = min(x["start"] for x in fl), max(x["end"] for x in fl)
        out.update(done_ms=(t1 - t0) / 1e6, spread=max(f) / min(f),
                   q_kb=conv.fa.queue_stats(run, t0 + (t1 - t0) // 4, t0 + 3 * (t1 - t0) // 4)[0])
    elif scen in ("rtt4", "join4"):
        m = conv.shared(run)
        out.update(ratio=m["ratio"], conv_us=NEVER if m["conv_us"] is None else m["conv_us"], util=m["util"], q_kb=m["q_kb"])
    elif scen == "burst":
        m = conv.burst(run)
        out.update(burst_ms=m["burst_ms"], rec_us=m["rec_us"])
    else:
        out.update(done_ms=[x["fct"] for x in fl if x["src"] == 8][0] / 1e6)
    return out


def collect(batch, out):
    with open(out, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["scenario", "starts", "seed", "metric", "value"])
        for run in sorted(Path(batch).glob("*-j?/s?")):
            scen, j = run.parent.name.rsplit("-", 1)
            for k, v in one(run, scen).items():
                w.writerow([scen, j, run.name, k, f"{v:.6g}"])


def load(p):
    d = {}
    for r in csv.DictReader(open(p)):
        d.setdefault((r["scenario"], r["metric"]), {})[(r["starts"], r["seed"])] = float(r["value"])
    return d


def compare(old, new):
    a, b = load(old), load(new)
    print(f"{'scenario':9s} {'metric':9s} {'old':>10s} {'new':>10s} {'change':>8s} {'± 95%':>8s}  verdict")
    for k in a:
        if k not in b:
            continue
        ks = sorted(set(a[k]) & set(b[k]))
        x, y = [a[k][i] for i in ks], [b[k][i] for i in ks]
        d = [v - u for u, v in zip(x, y)]
        mu, md = statistics.fmean(x), statistics.fmean(d)
        h = T.get(len(d) - 1, 2.0) * statistics.stdev(d) / math.sqrt(len(d)) if len(d) > 1 else float("nan")
        scale = abs(mu) or 1.0
        sig = abs(md) > h and abs(md) / scale >= 0.01
        verdict = "" if not sig else "better" if (md < 0) == (k[1] in LOWER_IS_BETTER) else "WORSE"
        if verdict or "-v" in sys.argv:
            print(f"{k[0]:9s} {k[1]:9s} {mu:10.4g} {mu + md:10.4g} {100 * md / scale:+7.1f}% {100 * h / scale:7.1f}%  {verdict}")


if __name__ == "__main__":
    {"collect": collect, "compare": compare}[sys.argv[1]](*sys.argv[2:4])   # -v: also the metrics without a clear change
