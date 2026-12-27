#!/usr/bin/env python3
"""Writes local/flows/: the scenarios that local/bench.py adds to those of simai/experiments/rc1-loop-steps/flows.

    python3 local/gen_flows.py [<SimAI-E2E root>]
inc8tor4m-j0..j2, inc8tor16m-j0..j2   8 to 1 on T-ToR: the first 8 senders of inc16x4m, inc16x16m
incN-j0        N = 4, 12, 24, 48, 64 to 1, 4 MiB (T-ToR): the first N senders of the 64-to-1 flow file (robustness: flow count)
inc112x4m-j0   every GPU outside the receiver's server sends to GPU 0, 4 MiB each, at the same time
<scen>-j3..j5  the scenarios of rc1-loop-steps with new start times, each flow moved by its own 0-1 us (confirmation: starts
               that no choice was made on)
<scen>-j6..j14 more start times for the scenarios with one path, where SEED changes nothing
stair4-j1..j14 stair4.txt with moved start times, as join4-j1..j14; stair4.txt itself is the set without a move (j0)
mj-share, mj-burst: two jobs on one link, copied from simai/experiments/rc1-mjob of branch pronoia-oscar-swift."""
import random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E2E = Path(sys.argv[1] if len(sys.argv) > 1 else HERE.parents[1] / "network-sim")
OUT, STEPS = HERE / "flows", HERE.parent / "simai/experiments/rc1-loop-steps/flows"


def moved(name, lines, j):
    rng, out = random.Random(f"{name}-{j}"), [lines[0]]
    for l in lines[1:]:
        f = l.split()
        if len(f) >= 6:
            f[5] = f"{float(f[5]) + rng.randrange(1000) * 1e-9:.9f}"
        out.append(" ".join(f))
    return out


OUT.mkdir(exist_ok=True)
for name in ("inc8x4m", "inc16x4m", "inc32x4m", "inc8x16m", "inc16x16m", "inc32x16m", "join4", "rtt4", "burst", "rev4"):
    base = (STEPS / f"{name}-j0.txt").read_text().splitlines()
    for j in range(3, 15 if name in ("inc8x4m", "inc8x16m", "join4", "rtt4") else 6):
        (OUT / f"{name}-j{j}.txt").write_text("\n".join(moved(name, base, j)) + "\n")
for j in range(1, 15):
    (OUT / f"stair4-j{j}.txt").write_text("\n".join(moved("stair4", (OUT / "stair4.txt").read_text().splitlines(), j)) + "\n")
n64 = (E2E / "SimAI-exp/workloads/generated/s5/incast-tor-n64-4m/flow.txt").read_text().splitlines()
for n in (4, 12, 24, 48, 64):
    (OUT / f"inc{n}x4m-j0.txt").write_text("\n".join([str(n)] + n64[1:n + 1]) + "\n")
(OUT / "inc112x4m-j0.txt").write_text("\n".join(["112"] + [f"{g} 0 3 100 4194304 0.000000000" for g in range(16, 128)]) + "\n")
for m in (4, 16):
    for j in range(3):
        n16 = (STEPS / f"inc16x{m}m-j{j}.txt").read_text().splitlines()
        (OUT / f"inc8tor{m}m-j{j}.txt").write_text("\n".join(["8"] + n16[1:9]) + "\n")
