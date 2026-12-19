#!/usr/bin/env python3
"""P1 verdict of one pruning step (reports/2026-12-19-t5-prune-plan.md 3.1, thresholds of docs/decisions.md U8 / 2026-12-19).

    python3 simai/analysis/t5_prune.py --base <variant> --item <variant> <batch dir> [<batch dir> ...]

Variants as in rc1-t5-screen / rc1-t5-prune (training cases carry _cp2). The item may be deleted when no metric is
"clearly worse" than the base and every S2 metric still beats the three baselines (a metric the base already fails
needs only to be not clearly worse):
  S1 micro, 5 SEEDs: mean outside the base's 95 % CI on the bad side and more than 2 % off; 1 SEED: more than 2 % off;
     fairness also: fewer converged runs than the base by 2 or more of 5; any case: PFC from 0 to non-zero
  S2, SEED 1: iteration time and All-to-All CCT (mean, max) > +1 %, peak > +10 %, PFC from 0 to non-zero, KV mean or
     P99 > +3 %, TPOT mean or P99 > +1 % (mb2rr's queue peak is shown, not judged: inference metrics are KV and TPOT)
Baselines (SEED 1 for training, 1212-p0-s5-train; 5-SEED means for KV, 1213-p0-s5-infer; HPCC-paper ECN, and for KV
also the 0.5 BDP runs of rc1-pronoia-base05): see BASE below. Prints every metric and the verdict PASS / FAIL.
"""
import argparse, collections, math, re, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import step3, t5_screen  # noqa: E402

E2E = Path(__file__).resolve().parents[3] / "network-sim"
WORSE_LOW = {"jain"}            # every other metric: higher is worse
# best of DCQCN / TIMELY / HPCC per metric (lower is better), source in the module docstring
BASE = {("trm-tor", "hpcc"): {"iter": 199.037, "a2a": 6.130, "a2a_max": 8.158, "peak": 1.40, "pfc": 0},
        ("trd-tor", "hpcc"): {"iter": 193.760, "peak": 0.83, "pfc": 0},
        ("mb2rr-ro51", "hpcc"): {"kv_mean": 2.681, "kv_p99": 7.824},
        ("mb2rr-ro51", "-e05"): {"kv_mean": 3.106, "kv_p99": 9.631}}
T95 = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776}


def collect(batches, variants):
    data = collections.defaultdict(list)
    for b in batches:
        for run in sorted(p for p in b.glob("*/s*") if p.name[1:].isdigit()):
            m = t5_screen.NAME.match(run.parent.name)
            if not m or not (run / "summary.json").is_file():
                continue
            v = t5_screen.canon(m["v"])
            if v not in variants:
                continue
            base = m["base"]
            if base.startswith("mb2rr"):
                x = step3.mb2(run, E2E)
                met = dict(kv_mean=x["kv_mean"], kv_p99=x["kv_p99"], tpot=x["tpot"], tpot_p99=x["tpot_p99"],
                           peak=x["peak"], pfc=x["pfc"])
            else:
                met = t5_screen.run_metrics(run, base)
            data[(base, m["ecn"] or "hpcc", v)].append(met)
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("batches", type=Path, nargs="+")
    ap.add_argument("--base", required=True)
    ap.add_argument("--item", required=True)
    ap.add_argument("--only", help="comma-separated case prefixes (e.g. trm-tor)")
    a = ap.parse_args()
    step3.rp.load_s5(E2E)
    cv = lambda v: t5_screen.canon(v)
    base_v, item_v = cv(a.base), cv(a.item)
    data = collect(a.batches, {base_v, item_v, cv(a.base.replace("pronoia", "pronoia_cp2", 1)),
                               cv(a.item.replace("pronoia", "pronoia_cp2", 1))})
    cases = sorted({(c, e) for c, e, _ in data if not a.only or c.startswith(tuple(a.only.split(",")))})
    worse = []
    for c, e in cases:
        s2 = c.startswith(("trm", "trd", "mb2rr"))
        bv = cv(a.base.replace("pronoia", "pronoia_cp2", 1)) if c.startswith(("trm", "trd")) else base_v
        iv = cv(a.item.replace("pronoia", "pronoia_cp2", 1)) if c.startswith(("trm", "trd")) else item_v
        B, I = data.get((c, e, bv)), data.get((c, e, iv))
        if not B or not I:
            print(f"   {c} {e}: missing {'base' if not B else 'item'} runs")
            continue
        line = []
        for k in B[0]:
            bs = [r[k] for r in B if r.get(k) is not None and not (isinstance(r[k], float) and math.isnan(r[k]))]
            xs = [r[k] for r in I if r.get(k) is not None and not (isinstance(r[k], float) and math.isnan(r[k]))]
            if k == "conv":   # convergence: count the runs (None = never converged)
                nb, ni = sum(r.get("conv") is not None for r in B), sum(r.get("conv") is not None for r in I)
                line.append(f"conv {ni}/{len(I)} (base {nb}/{len(B)})")
                if len(B) >= 5 and nb - ni >= 2:
                    worse.append(f"{c} {e} conv {ni}/{len(I)} < {nb}/{len(B)}")
                continue
            if not bs or not xs:
                continue
            mb, mi = statistics.fmean(bs), statistics.fmean(xs)
            rel = (mi - mb) / abs(mb) if mb else (math.inf if mi > 0 else 0.0)
            bad = -rel if k in WORSE_LOW else rel
            if k == "pfc":
                flag = mb == 0 and mi > 0
            elif s2:
                lim = {"iter": .01, "a2a": .01, "a2a_max": .01, "peak": .10, "kv_mean": .03, "kv_p99": .03,
                       "tpot": .01, "tpot_p99": .01}.get(k)
                if c.startswith("mb2rr") and k == "peak":   # inference is judged by KV and TPOT (scenario-plan 4.4)
                    lim = None
                flag = lim is not None and bad > lim
            else:
                ci = T95.get(len(bs), 0) * statistics.stdev(bs) / math.sqrt(len(bs)) if len(bs) > 1 else 0.0
                outside = (mi > mb + ci) if k not in WORSE_LOW else (mi < mb - ci)
                flag = outside and bad > .02
            ref = BASE.get((c, e), {}).get(k)
            beat = ref is None or mi < ref or (k == "pfc" and mi <= ref)
            base_beat = ref is None or mb < ref or (k == "pfc" and mb <= ref)
            if flag:
                worse.append(f"{c} {e} {k} {mi:.4g} vs base {mb:.4g} ({rel:+.1%})")
            if not beat and base_beat:
                worse.append(f"{c} {e} {k} {mi:.4g} no longer better than the best baseline {ref}")
            line.append(f"{k} {mi:.4g} ({rel:+.1%}){' *' if flag else ''}{'' if beat else ' !b'}")
        print(f"   {c:14s} {e:5s} n={len(I)}  " + "  ".join(line))
    print(("FAIL" if worse else "PASS") + f"  {item_v} vs {base_v}")
    for w in worse:
        print("   worse:", w)


if __name__ == "__main__":
    main()
