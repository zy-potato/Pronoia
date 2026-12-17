#!/usr/bin/env python3
"""Reverse-path (ACK) queueing delay from a PRONOIA_TRACE 2 run (raw/pronoia_acks.txt).

    python3 simai/analysis/revdelay.py <run dir> [...] [--kv <gen dir s5/in-mb2>]

Every ACK line carries rev = arrival at the sender - the time the receiver queued the ACK (simulation clock, no
synchronization error). Per host pair the smallest rev seen in the run is the empty reverse path (propagation and
serialization of a 60-byte ACK on each hop); rev minus it is the ACK's queueing on the way back, which Pronoia counts as
queueing delay (it measures RTT - base RTT). Reported in ns and in packets (one 4156-byte data packet at 400 Gb/s =
83.1 ns; with ACK_HIGH_PRIO 1 an ACK waits for at most the packet in transmission on each hop).
With --kv: separately for the KV flows of the inference flows (flows.csv kind kv) and for all other flows.
"""
import collections, csv, sys
from pathlib import Path
PKT = 4156 * 8 / 400  # ns


def ip(n):
    return 0x0b000001 + ((n >> 8) << 16) + ((n & 0xff) << 8)


def q(xs, f):
    return xs[min(len(xs) - 1, int(f * (len(xs) - 1)))]


def main():
    a = sys.argv[1:]
    kv = set()
    if "--kv" in a:
        g = Path(a[a.index("--kv") + 1]); a = a[:a.index("--kv")] + a[a.index("--kv") + 2:]
        for r in csv.DictReader(open(g / "flows.csv")):
            if r["kind"] == "kv":
                kv.add((int(r["src"]), ip(int(r["dst"])), int(r["sport"])))
    for run in map(Path, a):
        revs = collections.defaultdict(list)   # (node, dip) -> [(key is kv, rev)]
        for line in open(run / "raw" / "pronoia_acks.txt"):
            if line[0] != "A":
                continue
            v = line.split()
            rev = int(v[8])
            if rev < 0:
                continue
            node, dip, sport = int(v[2]), int(v[3]), int(v[4])
            revs[(node, dip)].append(((node, dip, sport) in kv, rev))
        groups = collections.defaultdict(list)
        for pair, xs in revs.items():
            base = min(r for _, r in xs)
            for is_kv, r in xs:
                groups["kv" if is_kv else "other"].append(r - base)
                groups["all"].append(r - base)
        print(f"== {run}  ({len(revs)} host pairs)")
        for name in ("all", "kv", "other"):
            xs = sorted(groups.get(name, []))
            if not xs:
                continue
            n = len(xs)
            print(f"  {name:5s} ACKs {n:9d}  reverse queueing ns: mean {sum(xs) / n:7.1f}  P50 {q(xs, .5):6.0f}  P90 {q(xs, .9):6.0f}"
                  f"  P99 {q(xs, .99):6.0f}  P99.9 {q(xs, .999):6.0f}  max {xs[-1]:7.0f}"
                  f"  | in packets: mean {sum(xs) / n / PKT:.2f}  P99 {q(xs, .99) / PKT:.2f}  max {xs[-1] / PKT:.2f}"
                  f"  | share > 1 pkt {sum(x > PKT for x in xs) / n:.3f}")


if __name__ == "__main__":
    main()
