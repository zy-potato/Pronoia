#!/usr/bin/env python3
"""Per case and ECN setting: Pronoia variants against the three baselines (and the law), from step3.py --csv.

    python3 simai/analysis/verdict.py <step3 csv> --variants law,m22,m24 [--only incast,fair,mb2]

For every metric (lower is better except Jain) a variant passes when it is at least as good as the best of DCQCN,
TIMELY, HPCC (means over the SEEDs; ties within 0.5 % count as at least as good for times and ratios, within one
1 KB for queues). Prints the table and, per variant, the failures.
"""
import collections, csv, sys
LOWER = {"incast": ["span", "peak", "pfc", "spread"], "fair": ["ratio", "cov", "q", "peak", "pfc"],
         "mb2": ["kv_mean", "kv_p99", "tpot", "tpot_p99", "peak", "pfc"]}
HIGHER = {"fair": ["jain"]}
CCS = ("dcqcn", "timely", "hpcc")


def split(case):
    e05 = case.endswith("-e05")
    base = case[:-4] if e05 else case
    head, _, var = base.rpartition("-")
    return head, var, "e05" if e05 else "paper"


def tol(m, best, kind=""):
    if m in ("peak", "q"):
        return 0.001 if kind == "mb2" else 1.0   # one KB (mb2-rr reports the peak in MB; was 1 MB there before T4)
    if m == "pfc":
        return 0.0
    return abs(best) * 0.005


def main():
    a = sys.argv[1:]
    var = a[a.index("--variants") + 1].split(",")
    only = a[a.index("--only") + 1].split(",") if "--only" in a else list(LOWER)
    rows = list(csv.DictReader(open(a[0])))
    tab = collections.defaultdict(dict)
    kinds = {}
    for r in rows:
        head, v, ecn = split(r["case"])
        tab[(head, ecn)][v] = r
        kinds[(head, ecn)] = r["kind"]
    fails = collections.defaultdict(list)
    for key in sorted(tab):
        k = kinds[key]
        if k not in only or not all(c in tab[key] for c in CCS):
            continue
        t = tab[key]
        print(f"== {key[0]} {key[1]}")
        for m in LOWER[k] + HIGHER.get(k, []):
            hi = m in HIGHER.get(k, [])
            vals = {c: float(t[c][m]) for c in CCS + tuple(var) if c in t and t[c].get(m) not in (None, "")}
            best = (max if hi else min)(vals[c] for c in CCS)
            line = f"   {m:9s} " + " ".join(f"{c}={vals[c]:.4g}" for c in CCS) + " | " + " ".join(
                f"{v}={vals[v]:.4g}" + ("" if (vals[v] >= best - tol(m, best, k) if hi else vals[v] <= best + tol(m, best, k)) else "✗")
                for v in var if v in vals)
            print(line)
            for v in var:
                if v in vals and not (vals[v] >= best - tol(m, best, k) if hi else vals[v] <= best + tol(m, best, k)):
                    fails[v].append(f"{key[0]} {key[1]} {m} {vals[v]:.4g} (best baseline {best:.4g})")
    for v in var:
        print(f"## {v}: {len(fails[v])} failures")
        for f in fails[v]:
            print("   ", f)


if __name__ == "__main__":
    main()
