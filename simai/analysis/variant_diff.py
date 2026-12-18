#!/usr/bin/env python3
"""Run-by-run difference between two variants of the same cases and SEEDs (T4: the m29 + PRONOIA_OWD prototype with
the receiver time from a side table, against the default with the receiver time carried by the ACK).

    python3 simai/analysis/variant_diff.py <batch A> <variant A> <batch B> <variant B>

Cases are matched by name with the variant replaced (<case>-<variant>[-e05]) and runs by SEED. Per case: how many
runs have an identical sorted fct.txt, the largest relative difference of the makespan (last flow end - first flow
start) and of any single flow's FCT, both over the SEEDs.
"""
import sys
from pathlib import Path


def fcts(run):
    out = {}
    for line in open(run / "raw" / "fct.txt"):
        v = line.split()
        if len(v) >= 7:
            out[(v[0], v[1], v[2], v[3])] = (int(v[5]), int(v[6]))   # sip dip sport dport -> start, fct
    return out


def main():
    a, va, b, vb = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), sys.argv[4]
    print(f"{'case':28s} {'identical':>9s} {'makespan max rel diff':>22s} {'flow FCT max rel diff':>22s}")
    worst_all = 0.0
    for ca in sorted(p for p in a.iterdir() if p.is_dir() and f"-{va}" in p.name):
        cb = b / ca.name.replace(f"-{va}", f"-{vb}")
        if not cb.is_dir():
            continue
        same = n = 0
        dm = df = 0.0
        for ra in sorted(ca.glob("s*")):
            rb = cb / ra.name
            if not (ra / "raw" / "fct.txt").is_file() or not (rb / "raw" / "fct.txt").is_file() or ".old" in ra.name:
                continue
            fa, fb = fcts(ra), fcts(rb)
            n += 1
            same += fa == fb
            span = lambda f: max(s + t for s, t in f.values()) - min(s for s, t in f.values())
            dm = max(dm, abs(span(fa) - span(fb)) / span(fa))
            for k in fa.keys() & fb.keys():
                df = max(df, abs(fa[k][1] - fb[k][1]) / fa[k][1])
        worst_all = max(worst_all, dm)
        print(f"{ca.name.replace('-' + va, ''):28s} {same:4d}/{n:<4d} {dm:22.2e} {df:22.2e}")
    print(f"largest makespan difference over all cases: {worst_all:.2e}")


if __name__ == "__main__":
    main()
