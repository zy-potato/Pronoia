#!/usr/bin/env python3
"""Stage 4 (second part): side-by-side incast metrics of Pronoia variants, from the summary.json and fct.txt of each run.

    python3 simai/analysis/variants.py <batch> [<batch> ...] --cases <regex> --cols <name=case-suffix-regex> ...

Cases are grouped by the case name with the variant tag removed: a run of case "tor-n64-4m-pronoia-m22-e05" in a batch
is column "m22" of row "tor-n64-4m-pronoia-e05" when --cols gives m22=-m22. Per cell: mean over the SEEDs of
makespan / ideal, peak queue (KB), slowest/fastest FCT; PFC is the sum. 95% CI half-widths (t, 5 SEEDs) in the
--ci table."""
import argparse, collections, json, math, re, statistics
from pathlib import Path

T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262}
ap = argparse.ArgumentParser()
ap.add_argument("batches", nargs="+")
ap.add_argument("--cols", nargs="+", required=True, help="name=label: label is the tag in the case name, e.g. m22=-m22 law=-law old=")
ap.add_argument("--ci", action="store_true")
a = ap.parse_args()
cols = [c.split("=", 1) for c in a.cols]
cells = collections.defaultdict(lambda: collections.defaultdict(list))
for b in a.batches:
    b, _, want = b.partition(":")                    # batch[:column] forces every run of the batch into one column
    for run in sorted(Path(b).glob("*/s*")):
        if not run.name[1:].isdigit() or not (run / "summary.json").is_file():
            continue
        case = run.parent.name
        s = json.loads((run / "summary.json").read_text())
        if "makespan_over_ideal" not in s:
            continue
        fct = [int(l.split()[6]) for l in open(run / "raw" / "fct.txt")]
        col, row = None, None
        for name, tag in cols:
            if want and name != want:
                continue
            if tag and tag in case:
                col, row = name, case.replace(tag, "")
                break
            if not tag and want == name:
                col, row = name, case
        if col is None:
            continue
        cells[row][col].append((s["makespan_over_ideal"], s["peak_qlen_bytes"] / 1e3, max(fct) / min(fct), s["pfc_pauses"]))


def m(xs, i, f):
    v = [x[i] for x in xs]
    mu = statistics.fmean(v)
    if not a.ci:
        return f.format(mu)
    ci = T95.get(len(v) - 1, 1.96) * statistics.stdev(v) / math.sqrt(len(v)) if len(v) > 1 else float("nan")
    return f.format(mu) + "±" + f.format(ci)


names = [c[0] for c in cols]
print("# makespan/ideal | peak queue KB | FCT max/min | PFC (sum); mean over SEEDs (n = runs per cell)")
print(f"{'case':34} " + " | ".join(f"{'makespan ' + ' / '.join(names):>30}" for _ in [0]) + " | peak KB | FCT max/min | PFC")
for row in sorted(cells):
    c = cells[row]
    parts = []
    for i, f in ((0, "{:.4f}"), (1, "{:.0f}"), (2, "{:.2f}")):
        parts.append(" / ".join(m(c[n], i, f) if c[n] else "-" for n in names))
    pfc = " / ".join(str(sum(x[3] for x in c[n])) if c[n] else "-" for n in names)
    print(f"{row:34} {parts[0]} | {parts[1]} | {parts[2]} | {pfc}   (n {'/'.join(str(len(c[n])) for n in names)})")
