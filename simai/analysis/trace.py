#!/usr/bin/env python3
"""Per-batch decomposition of Pronoia's rate updates from a PRONOIA_TRACE 1 run (raw/pronoia_trace.txt).

    python3 simai/analysis/trace.py <run dir> [--from us] [--to us] [--bins us]

Every batch sets R = clip(u r / rho) (or, on an increase step, max(R_old, u r / rho) + ai). Its log change is split as
    ln(R / R_old) = ln(r / R_old)  [lag: measured rate vs the rate in force]
                  + ln u           [target load]
                  - ln rho         [share of the arrivals]
                  + rest           [increase step: max() and + ai; clipping]
and summed per flow over the window, with how often each branch was taken:
    inc    increase step (u >= max(1, rho))
    hold   pkt < d <= D, u = 1, not an increase step
    above  d > D (u < 1)
    probe  d <= pkt, not an increase step
    capped y1 or y2 above the ECN cap (rho forced to 1), counted across branches
"""
import collections, math, sys
from pathlib import Path

COLS = "now node dip sport n n_ecn x1 y1 x2 y2 b0 cap d r rho_raw rho T u inc R_old R p ai".split()


def load(run):
    f = Path(run) / "raw" / "pronoia_trace.txt"
    rows = []
    with open(f) as fh:
        next(fh)
        for line in fh:
            v = line.split()
            rows.append({k: float(x) for k, x in zip(COLS, v)})
    rows.sort(key=lambda r: (r["now"], r["node"]))
    return rows


def conf(run, key, default=None):
    for line in open(Path(run) / "run.conf"):
        x = line.split()
        if x and x[0] == key:
            return x[1:]
    return default


def classify(r, D, pkt):
    if r["inc"]:
        return "inc"
    if r["d"] > D:
        return "above"
    if r["d"] <= pkt:
        return "probe"
    return "hold"


def main():
    run = Path(sys.argv[1])
    a = sys.argv[2:]
    opt = lambda k, d: float(a[a.index(k) + 1]) if k in a else d
    t0, t1, bins = opt("--from", 0) * 1e3, opt("--to", 1e12) * 1e3, opt("--bins", 0) * 1e3
    rows = [r for r in load(run) if t0 <= r["now"] < t1]
    kmin = dict(zip(*[iter(conf(run, "KMIN_MAP")[1:])] * 2))
    D = float(kmin["400000000000"]) * 1e3 * 8e9 / 400e9
    pkt = (4096 + 48) * 8e9 / 400e9
    print(f"# {run}  window {t0/1e3:.0f}-{min(t1, rows[-1]['now'])/1e3:.0f} us   D = {D:.0f} ns")
    by = collections.defaultdict(list)
    for r in rows:
        by[int(r["node"])].append(r)
    hdr = f"{'node':>4} {'batches':>7} {'mean R Gbps':>11} {'ln R/R0 sum':>11} {'lag':>8} {'ln u':>8} {'-ln rho':>8} {'rest':>8} | " \
          f"{'inc':>5} {'hold':>5} {'above':>5} {'probe':>5} {'capped':>6} {'ecn>0':>6} | {'mean T us':>9} {'mean y2':>8} {'mean d':>8} {'mean rho':>8}"
    print(hdr)
    for nd, rs in sorted(by.items()):
        s = collections.Counter()
        for r in rs:
            lag = math.log(r["r"] / r["R_old"])
            lu = math.log(max(r["u"], 1e-9))
            lr = -math.log(r["rho"])
            tot = math.log(r["R"] / r["R_old"])
            s["lag"] += lag; s["u"] += lu; s["rho"] += lr; s["rest"] += tot - lag - lu - lr; s["tot"] += tot
            s[classify(r, D, pkt)] += 1
            s["capped"] += (r["cap"] >= 0 and (r["y1"] > r["cap"] or r["y2"] > r["cap"]))
            s["ecn"] += r["n_ecn"] > 0
            s["T"] += r["T"]; s["y2"] += r["y2"]; s["d"] += r["d"]; s["rh"] += r["rho"]; s["R"] += r["R"]
        n = len(rs)
        print(f"{nd:4d} {n:7d} {s['R']/n/1e9:11.1f} {s['tot']:11.3f} {s['lag']:8.3f} {s['u']:8.3f} {s['rho']:8.3f} {s['rest']:8.3f} | "
              f"{s['inc']:5d} {s['hold']:5d} {s['above']:5d} {s['probe']:5d} {s['capped']:6d} {s['ecn']:6d} | "
              f"{s['T']/n/1e3:9.2f} {s['y2']/n:8.0f} {s['d']/n:8.0f} {s['rh']/n:8.4f}")
        # contribution of each branch to the total log change
        cb = collections.defaultdict(lambda: [0, 0.0, 0.0, 0.0, 0.0, 0.0])
        for r in rs:
            c = classify(r, D, pkt)
            x = cb[c]
            x[0] += 1
            x[1] += math.log(r["R"] / r["R_old"])
            x[2] += math.log(r["r"] / r["R_old"])
            x[3] += math.log(max(r["u"], 1e-9))
            x[4] += -math.log(r["rho"])
            x[5] += r["n_ecn"] / r["n"]
        for c, x in sorted(cb.items()):
            print(f"      {c:6} n {x[0]:6d}  ln R/R0 {x[1]:9.3f}  lag {x[2]:8.3f}  ln u {x[3]:8.3f}  -ln rho {x[4]:8.3f}  mean ecn frac {x[5]/x[0]:.4f}")
    if bins:
        print(f"# per {bins/1e3:.0f} us: node: mean R Gbps / sum ln R/R0 / batches inc-hold-above-probe")
        t = t0 if t0 else rows[0]["now"] // bins * bins
        end = rows[-1]["now"]
        while t < end and t < t1:
            line = [f"{t/1e3:8.0f}"]
            for nd, rs in sorted(by.items()):
                w = [r for r in rs if t <= r["now"] < t + bins]
                if not w:
                    line.append(f"{nd}: -")
                    continue
                cnt = collections.Counter(classify(r, D, pkt) for r in w)
                line.append(f"{nd}: {sum(r['R'] for r in w)/len(w)/1e9:6.1f} {sum(math.log(r['R']/r['R_old']) for r in w):+7.3f} "
                            f"{cnt['inc']}-{cnt['hold']}-{cnt['above']}-{cnt['probe']}")
            print("  ".join(line))
            t += bins


if __name__ == "__main__":
    main()
