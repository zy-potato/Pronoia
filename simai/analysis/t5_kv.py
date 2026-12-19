#!/usr/bin/env python3
"""K1/K2 (reports/2026-12-19-t5-prune-plan.md section 4): how the T5 window (PRONOIA_WIN) acts on each flow.

    python3 simai/analysis/t5_kv.py --e2e ../network-sim <run dir> [<run dir> ...] [--kv]

Needs PRONOIA_TRACE 2 (raw/pronoia_acks.txt, raw/pronoia_trace.txt). A packet is window-bound when it leaves at the
exact time an ACK of its own QP arrived (the window opened; paced packets leave on the pacing timer). Per run, over the
flows (--kv: only the KV transfers of mb2rr): FCT, share of window-bound packets, and per batch the measured rate r
against the rate set by the update before (R_old), the queueing delay d against D, and the ACK's reverse wait y_rev.
"""
import argparse, collections, csv, statistics
from pathlib import Path


def node(ip):
    ip -= 0x0b000001
    return (ip >> 16) * 256 + ((ip >> 8) & 0xff)


def load(run):
    acks, trace = collections.defaultdict(list), collections.defaultdict(list)
    for line in open(run / "raw" / "pronoia_acks.txt"):
        x = line.split()
        if x[0] == "A":  # A now node dip sport ts cnp acked rev unsent
            acks[(int(x[2]), node(int(x[3])), int(x[4]))].append((int(x[1]), int(x[5]), int(x[8])))
    for line in open(run / "raw" / "pronoia_trace.txt"):
        if not line[0].isdigit():
            continue
        x = line.split()  # now node dip sport n n_ecn x1 y1 x2 y2 b0 cap d r rho_raw rho T u inc R_old R p ai win
        trace[(int(x[1]), node(int(x[2])), int(x[3]))].append((int(x[0]), float(x[12]), float(x[13]), float(x[19]), float(x[20]), int(x[23])))
    return acks, trace


def fcts(run):
    out = {}
    for line in open(run / "raw" / "fct.txt"):
        sip, dip, sport, dport, size, start, dur, base = line.split()
        out[(node(int(sip, 16)), node(int(dip, 16)), int(sport))] = (int(size), int(dur))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", type=Path, nargs="+")
    ap.add_argument("--e2e", type=Path, default=Path(__file__).resolve().parents[3] / "network-sim")
    ap.add_argument("--kv", action="store_true")
    a = ap.parse_args()
    kv = None
    if a.kv:
        kv = {(int(r["src"]), int(r["dst"]), int(r["sport"])): int(r["size"])
              for r in csv.DictReader(open(a.e2e / "SimAI-exp/workloads/generated/s5/in-mb2/flows.csv")) if r["kind"] == "kv"}
    for run in a.runs:
        acks, trace = load(run)
        fct = fcts(run)
        D = None
        bound = tot = 0
        fl, ratio, ratio_b, over, yrev = [], [], [], [], []
        for k, al in acks.items():
            if kv is not None and k not in kv:
                continue
            arrivals = {now for now, _, _ in al}
            nb = sum(ts in arrivals for _, ts, _ in al)
            bound += nb
            tot += len(al)
            if k in fct:
                fl.append((fct[k][1] / 1e6, nb / len(al)))
            yrev += [rev for _, _, rev in al if rev >= 0]
            for (now, d, r, R_old, R, win) in trace.get(k, []):
                ratio.append(r / R_old)
                over.append(d)
        if not tot:
            print(run.name, "no flows"); continue
        fl.sort()
        print(f"{run.parent.name if run.name.startswith('s') else run.name:40s} flows {len(fl)}  FCT ms mean {statistics.fmean(x for x, _ in fl):.3f}"
              f" p99 {fl[int(.99 * (len(fl) - 1))][0]:.3f}  window-bound packets {bound / tot:.1%}"
              f"  r/R_old mean {statistics.fmean(ratio):.3f} (p10 {sorted(ratio)[len(ratio) // 10]:.3f})"
              f"  d mean {statistics.fmean(over):.0f} ns  rev ACK wait mean {statistics.fmean(yrev):.0f} ns")
        slow = fl[-max(1, len(fl) // 20):]
        print(f"   slowest 5% of flows: FCT mean {statistics.fmean(x for x, _ in slow):.3f} ms, window-bound share {statistics.fmean(b for _, b in slow):.1%};"
              f" fastest half: {statistics.fmean(b for _, b in fl[:len(fl) // 2]):.1%}")


if __name__ == "__main__":
    main()
