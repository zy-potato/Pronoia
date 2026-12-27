#!/usr/bin/env python3
"""Update-by-update comparison of the SimAI implementation with the reference (src/reference/pronoia.py).

    python3 simai/tests/ref_vs_trace.py <run dir> [<run dir> ...]

A run with PRONOIA_TRACE 2 writes every flow start and ACK (raw/pronoia_acks.txt) and one line per rate update
(raw/pronoia_trace.txt). Each flow's ACKs go, in order, through a fresh reference object; it must update at exactly the
same ACKs and compute the same y, mu, q, T, u and R, to the precision the trace prints. Exit status 0 only if all match.
"""
import collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src/reference"))
from pronoia import Pronoia  # noqa: E402

KEYS = {"PRONOIA_N": "N", "PRONOIA_D_FRAC": "d", "PRONOIA_LOOPS": "loops", "PRONOIA_TARGET": "target"}


def check(run):
    conf = {l.split()[0]: l.split()[1] for l in open(run / "run.conf") if len(l.split()) > 1}
    kw = {v: float(conf[k]) for k, v in KEYS.items() if k in conf}
    rtt_max = next(int(l.split()[0].split("=")[1]) for l in open(run / "raw/stdout.log") if l.startswith("maxRtt="))
    with open(run / "raw/pronoia_trace.txt") as f:
        cols = f.readline().split()
        rows = collections.defaultdict(collections.deque)
        for l in f:
            r = dict(zip(cols, l.split()))
            rows[r["node"], r["dip"], r["sport"]].append(r)
    ref, n, bad = {}, 0, []
    for l in open(run / "raw/pronoia_acks.txt"):
        v = l.split()
        if v[0] == "#":
            continue
        t, key = int(v[1]), tuple(v[2:5])
        if v[0] == "S":
            C, T0, F0, win = float(v[5]), int(v[6]), int(v[7]), int(v[8])
            ref[key] = p = Pronoia(C, T0, F0, rtt_max, **kw)
            if p.win != win:
                bad.append(f"{key} t={t}: start window SimAI {win} ref {p.win}")
        elif v[0] == "P":
            ref[key].on_resume(t)
        elif ref[key].on_ack(t, *map(int, v[5:8])):
            n += 1
            r, p = rows[key].popleft() if rows[key] else {"now": "none"}, ref[key]
            if r["now"] != str(t):
                bad.append(f"{key} t={t}: the reference updates, SimAI's next update is at {r['now']}")
                break
            want = {k: "%.1f" % p.sample[k] for k in ("y", "q", "T")} | {"mu": "%.6g" % p.sample["mu"], "u": "%.6f" % p.sample["u"], "R": "%.6g" % p.R}
            diff = [k for k in want if abs(float(r[k]) - float(want[k])) > {"y": .11, "q": .11, "T": .11, "u": 2e-6}.get(k, 2e-6 * abs(float(want[k])))]
            if diff:
                bad.append(f"{key} t={t}: " + ", ".join(f"{k} SimAI {r[k]} ref {want[k]}" for k in diff))
    left = sum(map(len, rows.values()))
    if left:
        bad.append(f"{left} SimAI updates that the reference did not make")
    print("FAIL" if bad or not n else "PASS", run, f"{len(ref)} flows, {n} updates")
    print("\n".join("    " + b for b in bad[:5]), end="\n" if bad else "")
    return not bad and n > 0


if __name__ == "__main__":
    sys.exit(0 if all([check(Path(a)) for a in sys.argv[1:]]) else 1)
