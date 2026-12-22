#!/usr/bin/env python3
"""rc1-loop-steps: the small scenarios that decide each step of the closed-loop simplification.

    python3 simai/experiments/rc1-loop-steps/gen_spec.py [<SimAI-E2E root>]      writes flows/ and spec.yaml

Incast 8 (T-RO51), 16, 32, 64 to 1 (T-ToR), 4 and 16 MiB; four long flows with equal start (rtt4: two base RTTs), four that
join 300 us apart (join4), a 16 x 1 MiB burst into a long flow (burst), one flow against 2 or 4 reverse flows (rev2, rev4).
Every scenario runs as in its original batch (-j0) and with each start moved by an independent 0-1 us (-j1, -j2): SEEDs
only change the ECMP hash, so the moved starts are what gives a spread to compare a change with.
"""
import random, sys
from pathlib import Path
import yaml
HERE = Path(__file__).resolve().parent
E2E = Path(sys.argv[1] if len(sys.argv) > 1 else HERE.parents[3] / "network-sim")
S5 = E2E / "SimAI-exp/workloads/generated/s5"
TOR, RO51 = "topo/s1/T-ToR_128g", "topo/s1/T-RO51_128g"
SENS, REV = HERE.parent / "rc1-sens/flows", HERE.parent / "rc1-pronoia-rev/flows"
SCEN = {f"inc{n}x{m}m": (S5 / f"incast-{t}-n{n}-{m}m/flow.txt", topo)
        for n, t, topo in ((8, "ro51", RO51), (16, "tor", TOR), (32, "tor", TOR), (64, "tor", TOR)) for m in (4, 16)}
del SCEN["inc64x16m"]
SCEN |= {s: (SENS / f"tor-{s}.txt", TOR) for s in ("rtt4", "join4", "burst")}
SCEN |= {s: (REV / f"{s}.txt", RO51) for s in ("rev2", "rev4")}


def main():
    (HERE / "flows").mkdir(exist_ok=True)
    cases = []
    for name, (src, topo) in SCEN.items():
        lines = src.read_text().splitlines()
        for j in range(3):
            rng, out = random.Random(f"{name}-{j}"), [lines[0]]
            for l in lines[1:]:
                f = l.split()
                if len(f) >= 6 and j:
                    f[5] = f"{float(f[5]) + rng.randrange(1000) * 1e-9:.9f}"
                out.append(" ".join(f))
            (HERE / "flows" / f"{name}-j{j}.txt").write_text("\n".join(out) + "\n")
            cases.append(dict(name=f"{name}-j{j}", topology=topo, flow_file=f"flows/{name}-j{j}.txt", conf_files=["configs/cc/pronoia.conf"]))
    spec = dict(id="rc1-loop-steps", conf_template="configs/base.conf", repeats=5, env=dict(AS_SEND_LAT=3000),
                workload="workloads/generated/s5/idle_128g/workload.txt", threads=1, timeout_s=1800,
                conf=dict(MON_START=0, MON_END=100000, QLEN_MON_INTERVAL=1, BW_MON_INTERVAL=10, QP_MON_INTERVAL=1000), cases=cases)
    (HERE / "spec.yaml").write_text("# written by gen_spec.py\n" + yaml.safe_dump(spec, sort_keys=False))


main()
