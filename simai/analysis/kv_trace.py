#!/usr/bin/env python3
"""Rate trajectory of the KV flows of an inference run with PRONOIA_TRACE 1 (step 3, mb2-rr diagnosis).

    python3 simai/analysis/kv_trace.py <gen dir (s5/in-mb2)> <run dir> [<run dir> ...] [--flows]

Per KV flow (flows.csv kind kv): FCT and its ideal (size on the wire at line rate + base RTT), the time-weighted mean
of the rate in force R / C, the share of time below C / 2, the cuts (a batch setting R below 0.7 of the rate before)
and their recovery time (until R is back to 0.9 of the rate before the cut), and how the cuts' batches decided:
the queueing delay d against D, and the branch (inc: increase step; above: d > D; else below D, not increasing).
The rows are split by whether the KV sender and receiver are on the same rail (T-RO51: one ASW, no spine) or not.
"""
import collections, csv, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from trace import COLS, conf  # noqa: E402

C = 400e9
WIRE = 4152 / 4096


def ip(n):
    return 0x0b000001 + ((n >> 8) << 16) + ((n & 0xff) << 8)


def kv_flows(gen):
    out = {}
    for r in csv.DictReader(open(gen / "flows.csv")):
        if r["kind"] == "kv":
            out[(int(r["src"]), ip(int(r["dst"])), int(r["sport"]))] = (int(r["src"]), int(r["dst"]), int(r["size"]))
    return out


def load(run, keys):
    rows = collections.defaultdict(list)
    with open(run / "raw" / "pronoia_trace.txt") as fh:
        next(fh)
        for line in fh:
            v = line.split(maxsplit=4)
            k = (int(v[1]), int(v[2]), int(v[3]))
            if k in keys:
                rows[k].append(dict(zip(COLS, map(float, line.split()))))
    for k in rows:
        rows[k].sort(key=lambda r: r["now"])
    return rows


def fcts(run):
    from_hex = lambda h: (int(h, 16) - 0x0b000001)
    out = {}
    for line in open(run / "raw" / "fct.txt"):
        sip, dip, sport, dport, size, start, dur, base = line.split()
        s = from_hex(sip)
        out[((s >> 16) * 256 + ((s >> 8) & 0xff), int(dip, 16), int(sport))] = (int(start), int(dur), int(base))
    return out


def analyse(rows, start, dur, D):
    """time-weighted mean R / C, share of time below C / 2, cuts with recovery time and the deciding batch"""
    t, R = start, rows[0]["R_old"] if rows else C
    area = low = 0.0
    cuts = []
    end = start + dur
    for r in rows:
        now = min(r["now"], end)
        area += R * (now - t); low += (now - t) if R < C / 2 else 0
        t, R = now, r["R"]
        if r["R"] < 0.7 * r["R_old"]:
            cuts.append({"t": r["now"], "before": r["R_old"], "after": r["R"], "d": r["d"], "D": D, "rho": r["rho"],
                         "u": r["u"], "branch": "inc" if r["inc"] else ("above" if r["d"] > D else "below"), "rec": None})
    area += R * (end - t); low += (end - t) if R < C / 2 else 0
    for c in cuts:  # recovery: first batch after the cut with R >= 0.9 of the rate before it
        for r in rows:
            if r["now"] > c["t"] and r["R"] >= 0.9 * c["before"]:
                c["rec"] = r["now"] - c["t"]
                break
    return area / dur / C, low / dur, cuts


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    gen, runs = Path(a[0]), [Path(x) for x in a[1:]]
    kv = kv_flows(gen)
    for run in runs:
        D = float(dict(zip(*[iter(conf(run, "KMIN_MAP")[1:])] * 2))["400000000000"]) * 8e3 / 400  # ns (K_min KB at 400G)
        rows, fct = load(run, kv), fcts(run)
        print(f"== {run}  (D = {D:.0f} ns)")
        groups = collections.defaultdict(list)
        for k, (src, dst, size) in sorted(kv.items(), key=lambda x: x[1]):
            start, dur, base = fct[k]
            mean, low, cuts = analyse(rows[k], start, dur, D)
            ideal = size * WIRE * 8 / C + base
            same = src % 8 == dst % 8
            rec = [c["rec"] for c in cuts if c["rec"] is not None]
            br = collections.Counter(c["branch"] for c in cuts)
            groups[same].append((dur, ideal, mean, low, len(cuts), rec, br))
            if "--flows" in sys.argv:
                print(f"  {src:3d}->{dst:3d} {'same' if same else 'xrail'} {size / 1e6:6.1f} MB  FCT {dur / 1e6:6.3f} ms (ideal {ideal / 1e6:5.3f})"
                      f"  mean R/C {mean:.3f}  t(R<C/2) {low:.2f}  cuts {len(cuts):3d}  rec mean {sum(rec) / max(1, len(rec)) / 1e3:6.1f} us"
                      f"  branch {dict(br)}  batches {len(rows[k])}")
        for same, g in sorted(groups.items()):
            n = len(g)
            rec = [x for row in g for x in row[5]]
            br = sum((row[6] for row in g), collections.Counter())
            print(f"  {'same rail ' if same else 'cross rail'} n={n:2d}  FCT mean {sum(x[0] for x in g) / n / 1e6:6.3f} ms (ideal {sum(x[1] for x in g) / n / 1e6:5.3f})"
                  f"  FCT/ideal mean {sum(x[0] / x[1] for x in g) / n:.3f}  mean R/C {sum(x[2] for x in g) / n:.3f}"
                  f"  t(R<C/2) {sum(x[3] for x in g) / n:.3f}  cuts/flow {sum(x[4] for x in g) / n:5.1f}"
                  f"  recovery mean {sum(rec) / max(1, len(rec)) / 1e3:6.1f} us  p90 {sorted(rec)[int(.9 * (len(rec) - 1))] / 1e3 if rec else 0:6.1f} us  branch {dict(br)}")


if __name__ == "__main__":
    main()
