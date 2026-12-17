#!/usr/bin/env python3
"""Stage 4: before (platform forcing GLOBAL_T 1, i.e. maxRtt) vs after (SimAI FIX-032, per-pair base RTT) for the
fairness cases. Reads the text tables of simai/analysis/fairness.py.

    python3 simai/analysis/compare_gt.py <after table> <before table> [<before table> ...]

A case missing from the before tables prints "-". Values: mean over the SEEDs (5 per case)."""
import re, sys


def load(path):
    two, inc = {}, {}
    for line in open(path):
        x = line.split()
        if len(x) == 19 and x[1].isdigit():                      # shared-bottleneck row
            two[x[0]] = dict(ratio=float(x[2].split("±")[0]), jain=float(x[7].split("±")[0]), conv=x[12],
                             peak=float(x[14]), pfc=int(x[15]), cov=float(x[16]), q=float(x[17]), qsd=float(x[18]))
        elif len(x) >= 15 and x[1].isdigit() and re.match(r"(ro51|tor)-n\d+-", x[0]):
            inc[x[0]] = dict(cct=float(x[2].split("±")[0]), peak=float(x[7].split("±")[0]),
                             spread=float(x[12].split("±")[0]), pfc=int(x[-1]))
    return two, inc


after_two, after_inc = load(sys.argv[1])
before_two, before_inc = {}, {}
for p in sys.argv[2:]:
    t, i = load(p)
    for k, v in t.items():
        before_two.setdefault(k, v)
    for k, v in i.items():
        before_inc.setdefault(k, v)

f = lambda d, k, key, fmt: (fmt.format(d[k][key]) if k in d else "-")
print("== share ratio (max/min), mean of 5 SEEDs; before = GLOBAL_T forced 1 (maxRtt), after = per-pair base RTT")
print(f"{'case':14} {'ECN':5} | {'law bef':>8} {'law aft':>8} | {'b bef':>7} {'b aft':>7} | {'c bef':>7} {'c aft':>7} | {'w aft':>7} {'l aft':>7} | "
      f"{'conv law aft':>12} {'peakKB law bef/aft':>19} {'CoV law bef/aft':>16}")
cases = sorted({re.sub(r"-(law|b|c|w|l)(-e05)?$", "", k) for k in after_two})
for c in cases:
    for e in ("", "-e05"):
        k = lambda v: f"{c}-{v}{e}"
        print(f"{c:14} {'0.5BDP' if e else 'HPCC':5} | {f(before_two, k('law'), 'ratio', '{:.3f}'):>8} {f(after_two, k('law'), 'ratio', '{:.3f}'):>8} | "
              f"{f(before_two, k('b'), 'ratio', '{:.3f}'):>7} {f(after_two, k('b'), 'ratio', '{:.3f}'):>7} | "
              f"{f(before_two, k('c'), 'ratio', '{:.3f}'):>7} {f(after_two, k('c'), 'ratio', '{:.3f}'):>7} | "
              f"{f(after_two, k('w'), 'ratio', '{:.3f}'):>7} {f(after_two, k('l'), 'ratio', '{:.3f}'):>7} | "
              f"{f(after_two, k('law'), 'conv', '{}'):>12} {f(before_two, k('law'), 'peak', '{:.0f}'):>9}/{f(after_two, k('law'), 'peak', '{:.0f}'):<9} "
              f"{f(before_two, k('law'), 'cov', '{:.3f}'):>7}/{f(after_two, k('law'), 'cov', '{:.3f}'):<7}")
print("== incast: makespan/ideal, peak queue KB, FCT max/min, PFC (mean of 5 SEEDs)")
for c in sorted({re.sub(r"-(law|b|c|w|l)(-e05)?$", "", k) for k in after_inc}):
    for e in ("", "-e05"):
        for v in ("law", "b", "c", "w", "l"):
            k = f"{c}-{v}{e}"
            if k in after_inc:
                a, b = after_inc[k], before_inc.get(k)
                bs = f"{b['cct']:.4f} {b['peak']:7.0f} {b['spread']:5.2f} {b['pfc']}" if b else "-"
                print(f"{k:22} before {bs:28} after {a['cct']:.4f} {a['peak']:7.0f} {a['spread']:5.2f} {a['pfc']}")
