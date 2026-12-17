#!/usr/bin/env python3
"""Stage 4: <case> vs <case>-maxrtt in one batch (rc1-pronoia-incast / -infer): mean ± 95% CI over the SEEDs of each
summary.json metric; -maxrtt = GLOBAL_T 1 (every QP's base RTT = the network's largest, before SimAI FIX-032).

    python3 simai/analysis/pair_summary.py <batch dir>
    python3 simai/analysis/pair_summary.py <batch dir> --vs law m22     (stage 4: case-law vs case-m22, same batch)"""
import json, math, statistics, sys
from pathlib import Path

T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776}


def stat(xs):
    mu = statistics.fmean(xs)
    ci = T95.get(len(xs) - 1, 1.96) * statistics.stdev(xs) / math.sqrt(len(xs)) if len(xs) > 1 else float("nan")
    return mu, ci


def spread(run):
    f = [int(l.split()[6]) for l in open(run / "raw" / "fct.txt")]
    return max(f) / min(f)


def metrics(run):
    s = json.loads((run / "summary.json").read_text())
    out = {"peak_q_MB": s["peak_qlen_bytes"] / 1e6, "pfc": s["pfc_pauses"], "cnp": s.get("cnps", 0)}
    if "makespan_over_ideal" in s:
        out.update(cct=s["makespan_over_ideal"], fct_max_min=spread(run))
    if "infer" in s:
        i = s["infer"]
        out.update(tpot_ms=i["tpot_ns"]["mean"] / 1e6, tpot_p99_ms=i["tpot_ns"]["p99"] / 1e6,
                   kv_slow=i["kv_slowdown"]["mean"], kv_slow_p99=i["kv_slowdown"]["p99"])
    return out


batch = Path(sys.argv[1])
VS = sys.argv[sys.argv.index("--vs") + 1:sys.argv.index("--vs") + 3] if "--vs" in sys.argv else None
cases = {}
for run in sorted(p for p in batch.glob("*/s*") if p.name[1:].isdigit() and (p / "summary.json").exists()):
    cases.setdefault(run.parent.name, []).append(metrics(run))
n = max(len(v) for v in cases.values())
if VS:
    print(f"# {batch}: -{VS[0]} → -{VS[1]}; mean ± 95% CI over {n} SEEDs")
    pairs = [(k.replace("-" + VS[1], "-" + VS[0]), k) for k in sorted(cases) if "-" + VS[1] in k]
else:
    print(f"# {batch}: per-pair base RTT (after) vs -maxrtt (before); mean ± 95% CI over {n} SEEDs")
    pairs = [(k + "-maxrtt", k) for k in sorted(cases) if not k.endswith("-maxrtt")]
for bname, c in pairs:
    b = cases.get(bname)
    if not b:
        continue
    a = cases[c]
    keys = [k for k in a[0] if k in b[0]]
    cells = []
    for k in keys:
        ma, ca = stat([x[k] for x in a]); mb, cb = stat([x[k] for x in b])
        cells.append(f"{k} {mb:.4g}±{cb:.2g} → {ma:.4g}±{ca:.2g}")
    print(f"{c:26s} " + " | ".join(cells))
