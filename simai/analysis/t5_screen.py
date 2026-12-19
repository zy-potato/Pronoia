#!/usr/bin/env python3
"""Screening table of the T5 fix plan C candidates (rc1-t5-screen, S1 micro-benchmarks).

    python3 simai/analysis/t5_screen.py <batch dir> [<batch dir> ...] [--csv out.csv]

Case names <base>-<variant>[-e05] (simai/experiments/rc1-t5-screen/gen_spec.py). Per base case, ECN and variant, the
mean over the SEEDs (T-ToR 5, T-RO51 1) of:
  two or more long flows (stagger*, rtt*, join*, rail3): max/min rate ratio and Jain (fairness.py: second half of the
      window in which all send), convergence time (us; "-" if the 1.1 criterion never holds), completion of all flows
      (ms), peak queue (KB), PFC pause frames
  incast (inc*): CCT (ms; all flows' end - first start), peak queue, PFC
  rev*: FCT of the measured flow 8 -> 0 (ms), mean FCT of the reverse flows, peak queue
  training (trm-tor, trd-tor; S2, SEED 1): iteration time (ms), All-to-All (EP) CCT mean and max, peak queue of all
      ports, of switch-to-switch links (ToR <-> spine) and of receiver downlinks (ToR -> GPU) in MB, PFC pause frames
and the change against the variant "pronoia" (A + B only, the build's default; "pronoia_cp2" for training) of the same
case and ECN. Variant keys are put in a fixed order (cp, win, f), so trm-tor-pronoia_cp2_f31_win1-trace2 (PRONOIA_TRACE
is read only) counts as pronoia_cp2_win1_f31.
"""
import argparse, collections, csv, json, re, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fairness, rev_summary, t5_train  # noqa: E402

NAME = re.compile(r"^(?P<base>.+?)-(?P<v>pronoia[^-]*)(?P<ecn>-e05)?(-trace\d)?$")
ORDER = ("cp", "win", "f", "a", "noprior")


def canon(v):
    parts = v.split("_")[1:]
    key = lambda x: next(i for i, o in enumerate(ORDER) if x.startswith(o))
    return "_".join(["pronoia"] + sorted(parts, key=key))


def class_peaks(run):
    """peak queue (MB) by port class from qlen.csv and ports.csv (T-ToR_128g: leaves 144-151, spines 152-167)"""
    peer = {}
    import csv as _csv
    for r in _csv.DictReader(open(run / "raw" / "monitor" / "ports.csv")):
        peer[(int(r["node"]), int(r["port"]))] = int(r["peer"])
    best = collections.defaultdict(int)
    with open(run / "raw" / "monitor" / "qlen.csv") as f:
        next(f)
        for line in f:
            _, n, pt, _, _, b = line.split(",")
            n, b = int(n), int(b)
            cls = "down" if n < 152 and peer.get((n, int(pt)), 999) < 128 else "fabric"
            if b > best[cls]:
                best[cls] = b
    return best["fabric"] / 1e6, best["down"] / 1e6


def run_metrics(run, base):
    if base.startswith(("trm", "trd")):
        m = t5_train.metrics(run)
        a2a = m["cct"].get("ALLTOALL_EP", [float("nan")])
        fab, down = class_peaks(run)
        return dict(iter=m["iter_ms"], a2a=statistics.fmean(a2a), a2a_max=max(a2a), peak=m["peak_MB"], fabric=fab,
                    down=down, pfc=m["pfc"])
    s = json.loads((run / "summary.json").read_text())
    fl = fairness.flows(run)
    span = (max(f["end"] for f in fl) - min(f["start"] for f in fl)) / 1e6
    out = dict(peak=s["peak_qlen_bytes"] / 1e3, pfc=s["pfc_pauses"], span=span)
    if base.startswith("inc"):
        return out
    if base.startswith("rev"):
        r = rev_summary.run_metrics(run)
        out.update(fct=r["fct"], rev_fct=r["rev_fct"])
        return out
    t = fairness.two_flow(run)
    out.update(ratio=t["ratio"], jain=t["jain"], conv=t["conv_us"])
    return out


def mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.fmean(xs) if xs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("batches", type=Path, nargs="+")
    ap.add_argument("--csv", type=Path)
    a = ap.parse_args()
    data = collections.defaultdict(list)      # (base, ecn, variant) -> [metrics]
    for b in a.batches:
        for run in sorted(p for p in b.glob("*/s*") if p.name[1:].isdigit()):
            m = NAME.match(run.parent.name)
            if not m or not (run / "summary.json").is_file():
                continue
            key = (m["base"], m["ecn"] or "", canon(m["v"]))
            data[key].append(run_metrics(run, m["base"]))
    rows = []
    for (base, ecn, v), rs in sorted(data.items()):
        agg = {k: mean([r.get(k) for r in rs]) for k in rs[0]}
        agg.update(base=base, ecn=ecn or "hpcc", variant=v, n=len(rs),
                   conv_runs=sum(r.get("conv") is not None for r in rs) if "conv" in rs[0] else None)
        rows.append(agg)
    ref = {(r["base"], r["ecn"]): r for r in rows if r["variant"] in ("pronoia", "pronoia_cp2")}
    cols = {"inc": ("span", "peak", "pfc"), "rev": ("fct", "rev_fct", "peak", "pfc"),
            "flows": ("ratio", "jain", "conv", "span", "peak", "pfc"),
            "train": ("iter", "a2a", "a2a_max", "peak", "fabric", "down", "pfc")}
    last = None
    for r in rows:
        kind = "inc" if r["base"].startswith("inc") else "rev" if r["base"].startswith("rev") else \
            "train" if r["base"].startswith(("trm", "trd")) else "flows"
        if (r["base"], r["ecn"]) != last:
            last = (r["base"], r["ecn"])
            print(f"\n== {r['base']}  ECN {r['ecn']}  (n = SEEDs)   " + "  ".join(f"{c:>16}" for c in cols[kind]))
        base = ref.get((r["base"], r["ecn"]))
        cells = []
        for c in cols[kind]:
            x = r.get(c)
            if x is None:
                cells.append(f"{'-':>16}")
                continue
            f = {"ratio": "{:.3f}", "jain": "{:.4f}", "conv": "{:.0f}", "span": "{:.4f}", "fct": "{:.4f}",
                 "rev_fct": "{:.4f}", "peak": "{:.2f}" if kind == "train" else "{:.0f}", "pfc": "{:.1f}",
                 "iter": "{:.3f}", "a2a": "{:.3f}", "a2a_max": "{:.3f}", "fabric": "{:.2f}", "down": "{:.2f}"}[c].format(x)
            y = base.get(c) if base else None
            if y not in (None, 0) and r["variant"] not in ("pronoia", "pronoia_cp2"):
                f += f" ({(x - y) / abs(y) * 100:+.1f}%)"
            cells.append(f"{f:>16}")
        extra = f"  conv {r['conv_runs']}/{r['n']}" if r.get("conv_runs") is not None else ""
        print(f"   {r['variant']:22s} n={r['n']}" + "".join(cells) + extra)
    if a.csv:
        keys = ["base", "ecn", "variant", "n", "ratio", "jain", "conv", "conv_runs", "span", "fct", "rev_fct", "peak", "pfc",
                "iter", "a2a", "a2a_max", "fabric", "down"]
        with open(a.csv, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    main()
