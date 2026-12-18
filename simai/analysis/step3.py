#!/usr/bin/env python3
"""Side-by-side metrics of Pronoia variants and the three baselines (step 3), in actual time.

    python3 simai/analysis/step3.py --e2e <SimAI-E2E root> <batch or case dir> ... [--cases a,b] [--csv out.csv]

Runs are grouped by case directory name (<case>-<variant or cc>[-e05]); several batches may be given (e.g. the
Pronoia batch, rc1-pronoia-base05 and the main environment's 1213-p0-s5-incast / -infer). Per group: mean ± 95% CI
half-width (t distribution), P50 and max over the SEEDs (5 SEEDs: max = P99).
  incast  makespan ms (ideal: line rate with the 60-byte header of every 4096-byte packet, plus one flow's base FCT),
          peak queue KB, PFC pauses, slowest / fastest FCT
  fair    long flows into one GPU (rc1-pronoia-fair flows): throughput share max/min and Jain over the second half of
          the all-sending window, rate CoV, mean / peak queue KB (simai/analysis/fairness.py)
  mb2-rr  KV transfer time mean and P99 per run in ms (ideal: wire bytes at line rate + base RTT), TPOT mean / P99 ms,
          peak queue MB, PFC pauses, CNPs
"""
import argparse, collections, csv, json, math, os, statistics, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import rc1_pronoia as rp  # noqa: E402
import fairness as fa     # noqa: E402

T95 = fa.T95
GEN = "SimAI-exp/workloads/generated/s5/in-mb2"


def stat(xs):
    xs = sorted(xs)
    n = len(xs)
    mu = statistics.fmean(xs)
    ci = T95.get(n - 1, 1.96) * statistics.stdev(xs) / math.sqrt(n) if n > 1 else float("nan")
    return mu, ci, statistics.median(xs), xs[-1]


def fmt(xs, f="{:.3f}"):
    if not xs:
        return "-"
    mu, ci, p50, mx = stat(xs)
    return f"{f.format(mu)}±{f.format(ci)} ({f.format(p50)}/{f.format(mx)})"


def kind(case):
    if case.startswith(("mb2-rr", "mb2rr")):   # old and new (naming.md) names
        return "mb2"
    return "incast" if fa.is_incast(case) else "fair"


_kv = None


def kv_meta(e2e):
    global _kv
    if _kv is None:
        from infer_metrics import ip_to_node  # noqa: F401  (s5 path set by rp.load_s5)
        _kv = {}
        for r in csv.DictReader(open(Path(e2e) / GEN / "flows.csv")):
            if r["kind"] == "kv":
                _kv[(int(r["src"]), int(r["dst"]), int(r["sport"]))] = int(r["size"])
    return _kv


def mb2(run, e2e):
    from infer_metrics import ip_to_node
    s = json.loads((run / "summary.json").read_text()) if (run / "summary.json").exists() else rp.metrics(run)
    kv = kv_meta(e2e)
    act, ideal = [], []
    for line in open(run / "raw" / "fct.txt"):
        sip, dip, sport, dport, size, start, dur, base = line.split()
        k = (ip_to_node(sip), ip_to_node(dip), int(sport))
        if k in kv and int(size) == kv[k]:
            act.append(int(dur) / 1e6)
            # fct.txt base = pair base RTT + (payload + 48 B of non-INT header per packet) at line rate (entry.h
            # qp_finish, every CC); ideal = pair base RTT + wire bytes (60 B header per packet) at line rate
            rtt = int(base) - (kv[k] + -(-kv[k] // 4096) * 48) * 8 / 400
            ideal.append((rtt + rp.wire(kv[k]) * 8 / 400) / 1e6)
    act_s = sorted(act)
    i = s["infer"]
    return dict(kv_mean=statistics.fmean(act), kv_p99=act_s[int(.99 * (len(act_s) - 1))], kv_ideal=statistics.fmean(ideal),
                tpot=i["tpot_ns"]["mean"] / 1e6, tpot_p99=i["tpot_ns"]["p99"] / 1e6, peak=s["peak_qlen_bytes"] / 1e6,
                pfc=s["pfc_pauses"], cnp=s["cnps"], kv_sd=i["kv_slowdown"]["mean"])


def incast(run):
    m = rp.metrics(run)
    fct = [f["fct"] for f in fa.flows(run)]
    return dict(span=m["makespan_ns"] / 1e6, ideal=m["ideal_wire_ns"] / 1e6, peak=m["peak_qlen_bytes"] / 1e3,
                pfc=m["pfc_pauses"], spread=max(fct) / min(fct))


def fair(run):
    if not (run / "summary.json").exists():
        (run / "summary.json").write_text(json.dumps(rp.metrics(run)))
    r = fa.two_flow(run)
    return dict(ratio=r["ratio"], jain=r["jain"], cov=r["rate_cov"], q=r["q_mean_kb"], peak=r["peak_q_kb"], pfc=r["pfc"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--e2e", default=os.environ.get("SIMAI_E2E"))
    ap.add_argument("--cases", default="", help="only case groups whose name starts with one of these")
    ap.add_argument("--csv", type=Path)
    ap.add_argument("dirs", type=Path, nargs="+")
    a = ap.parse_args()
    rp.load_s5(a.e2e)
    pre = [x for x in a.cases.split(",") if x]
    groups = collections.defaultdict(list)
    for d in a.dirs:
        cands = [d] if d.name.startswith(tuple(pre or [""])) and list(d.glob("s*/manifest.json")) else sorted(p for p in d.iterdir() if p.is_dir())
        for cdir in cands:
            if pre and not cdir.name.startswith(tuple(pre)):
                continue
            for run in sorted(p for p in cdir.glob("s*") if p.name[1:].isdigit()):
                if not (run / "raw" / "fct.txt").exists():
                    continue
                k = kind(cdir.name)
                try:
                    res = mb2(run, a.e2e) if k == "mb2" else incast(run) if k == "incast" else fair(run)
                except Exception as e:  # noqa: BLE001
                    print(f"skip {run}: {e}", file=sys.stderr)
                    continue
                groups[(k, cdir.name)].append(res)
    rows = []
    for (k, case), r in sorted(groups.items()):
        if k == "incast":
            line = (f"{case:34s} n={len(r)}  makespan ms {fmt([x['span'] for x in r], '{:.4f}')} (ideal {r[0]['ideal']:.4f})"
                    f"  peak KB {fmt([x['peak'] for x in r], '{:.0f}')}  PFC {statistics.fmean(x['pfc'] for x in r):.0f}"
                    f"  FCT max/min {fmt([x['spread'] for x in r])}")
        elif k == "fair":
            line = (f"{case:34s} n={len(r)}  max/min {fmt([x['ratio'] for x in r])}  Jain {fmt([x['jain'] for x in r], '{:.4f}')}"
                    f"  CoV {statistics.fmean(x['cov'] for x in r):.3f}  q KB {statistics.fmean(x['q'] for x in r):.0f}"
                    f"  peak KB {fmt([x['peak'] for x in r], '{:.0f}')}  PFC {statistics.fmean(x['pfc'] for x in r):.0f}")
        else:
            line = (f"{case:34s} n={len(r)}  KV ms mean {fmt([x['kv_mean'] for x in r])} p99 {fmt([x['kv_p99'] for x in r])}"
                    f" (ideal mean {r[0]['kv_ideal']:.3f})  TPOT {statistics.fmean(x['tpot'] for x in r):.3f}/{statistics.fmean(x['tpot_p99'] for x in r):.3f} ms"
                    f"  peak MB {fmt([x['peak'] for x in r], '{:.2f}')}  PFC {statistics.fmean(x['pfc'] for x in r):.1f}"
                    f"  CNP {statistics.fmean(x['cnp'] for x in r):.0f}  [KV slowdown {statistics.fmean(x['kv_sd'] for x in r):.3f}]")
        print(line)
        rows.append({"kind": k, "case": case, "n": len(r), **{m: statistics.fmean(x[m] for x in r) for m in r[0]}})
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=sorted({k for r in rows for k in r}))
            w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()
