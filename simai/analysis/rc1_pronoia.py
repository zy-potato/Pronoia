#!/usr/bin/env python3
"""Pronoia validation metrics, with SimAI-E2E's S5 definitions (SimAI-runs/analysis/s5.py) for everything they cover.

    python3 simai/analysis/rc1_pronoia.py --e2e <SimAI-E2E root> <batch dir> [--ref <SimAI-E2E p0-s5 batch dir>]
        one row per run (writes summary.json beside each manifest.json):
        incast -> makespan / ideal; training -> window and exposed communication; inference -> TPOT and KV slowdown.
        With --ref, baseline cases rerun in the batch are compared with the reference summaries (must be IDENTICAL).
    python3 simai/analysis/rc1_pronoia.py --e2e <root> --coflows <gen dir> <run dir> ...
        per-coflow completion time and slowdown of inference runs (dispatch / combine / KV).
    python3 simai/analysis/rc1_pronoia.py --e2e <root> --fct-hash <run dir> ...
        sha256 of the sorted fct.txt (thread-order independent), to compare runs across builds and machines.

--e2e may also be given as the environment variable SIMAI_E2E (deploy/run.sh and deploy/check.sh set it).
"""
import argparse, collections, csv, hashlib, json, os, sys
from pathlib import Path

KEYS = ("end_ns", "pfc_pauses", "cnps", "peak_qlen_bytes")
PAYLOAD, HDR = 4096, 60   # payload (base.conf) and on-wire header of a TIMELY data packet: PPP 14 + IPv4 20 + UDP 8
# + SeqTs 18 (seq 8, pg 2, INT ts 8); DCQCN packets carry 52 B (no INT), HPCC 94 B (5-hop INT); one bound for the baselines.
# Pronoia: 60 B up to T5 A, 52 B since (PRONOIA_TX_TS 1: the sender keeps its send times), its own bound
A_ONLY_BUILDS = ("4aab8d3",)  # SimAI-Sender commit of T5 A alone: TX_TS 1 by default but not yet printed in stdout.log


def run_hdr(run):
    """on-wire header bytes of the run's data packets for the ideal bound: 52 B for Pronoia with PRONOIA_TX_TS 1"""
    conf = {l.split()[0]: l.split()[1:] for l in open(run / "run.conf") if l.split()}
    if conf.get("CC_MODE", ["0"])[0] != "12":
        return HDR
    for line in open(run / "raw" / "stdout.log"):
        if line.startswith("Pronoia: PRONOIA_FAIR ") and "PRONOIA_TX_TS" in line:
            return 52 if line.split()[6] == "1" else 60
    dep = run.parent.parent / "pronoia-deploy.json"
    tx0 = conf.get("PRONOIA_TX_TS", ["1"])[0] == "0"
    if dep.is_file() and json.loads(dep.read_text()).get("simai", "")[:7] in A_ONLY_BUILDS and not tx0:
        return 52
    return HDR


def wire(size, hdr=HDR):
    """bytes on the wire for a message of size payload bytes"""
    return size + -(-size // PAYLOAD) * hdr


def load_s5(e2e):
    sys.path.insert(0, str(Path(e2e) / "SimAI-runs" / "analysis"))
    global s5
    import s5  # noqa: E402


def metrics(run):
    out = s5.run_metrics(run)
    if out.get("status") != "finished":
        return out
    man = json.loads((run / "manifest.json").read_text())
    if "incast" in str(man.get("flow_file") or ""):          # n flows of one size into one receiver
        fct = [l.split() for l in open(run / "raw" / "fct.txt")]
        n, size = len(fct), int(fct[0][4])
        single = sum(int(x[7]) for x in fct) / n               # base FCT of one flow alone
        ideal = single + (n - 1) * size * 8 / s5.LINE_BPS * 1e9
        ideal_wire = single + (n - 1) * wire(size, run_hdr(run)) * 8 / s5.LINE_BPS * 1e9   # line-rate bound with headers
        span = max(int(x[5]) + int(x[6]) for x in fct) - min(int(x[5]) for x in fct)
        out.update(n=n, size_bytes=size, makespan_ns=span, makespan_over_ideal=span / ideal, ideal_wire_ns=ideal_wire)
    return out


def row(m):
    head = f"{m['case']:28s} s{m['seed']} {m.get('status') or '-':8s}"
    if m.get("status") != "finished":
        return head
    tail = f"  PFC {m.get('pfc_pauses'):7d}  peakQ {m.get('peak_qlen_bytes', 0) / 1e6:6.2f} MB  CNP {m.get('cnps')}"
    if "makespan_over_ideal" in m:
        return head + f"  makespan {m['makespan_ns'] / 1e6:.4f} ms (ideal {m['ideal_wire_ns'] / 1e6:.4f})" + tail
    if "train_end_ns" in m:
        ex = sum(v["exposed_us"] for v in m.get("collectives_by_column", {}).values())
        return head + f"  window {m['train_end_ns'] / 1e6:8.3f} ms  exposed comm {ex / 1e3:7.3f} ms" + tail
    if "infer" in m:
        i = m["infer"]
        return (head + f"  TPOT {i['tpot_ns']['mean'] / 1e6:.3f}/{i['tpot_ns']['p99'] / 1e6:.3f} ms"
                f"  KV slowdown {i['kv_slowdown']['mean']:.3f}/{i['kv_slowdown']['p99']:.3f}" + tail)
    return head + tail


def coflows(run, gen, gbps=400):
    """Completion time (us) and slowdown of every coflow (one All-to-All step x layer x micro-batch, or one KV
    transfer); slowdown = completion / (bytes of the busiest NIC in the coflow at line rate)."""
    from infer_metrics import ip_to_node
    meta, sizes = {}, {}
    for r in csv.DictReader(open(gen / "flows.csv")):
        if int(r["size"]):
            meta[(int(r["src"]), int(r["dst"]), int(r["sport"]))] = (int(r["index"]), r["kind"])
            sizes[int(r["index"])] = int(r["size"])
    cof = dict(map(int, l.split()) for l in open(gen / "coflows.txt"))
    load = collections.defaultdict(int)
    for (src, dst, _), (idx, kind) in meta.items():
        load[(kind, cof[idx], "s", src)] += sizes[idx]
        load[(kind, cof[idx], "d", dst)] += sizes[idx]
    bound = collections.defaultdict(int)
    for (kind, c, _, _), b in load.items():
        bound[(kind, c)] = max(bound[(kind, c)], b)
    span = {}
    for line in open(run / "raw" / "fct.txt"):
        sip, dip, sport, dport, size, start, dur, sa = line.split()
        key = (ip_to_node(sip), ip_to_node(dip), int(sport))
        if key not in meta:
            continue
        idx, kind = meta[key]
        c = (kind, cof[idx])
        s, e = int(start), int(start) + int(dur)
        lo, hi = span.get(c, (s, e))
        span[c] = (min(lo, s), max(hi, e))
    out = collections.defaultdict(list)
    for c, (lo, hi) in span.items():
        ideal = bound[c] * 8 / gbps / 1000
        out[c[0]].append(((hi - lo) / 1000, (hi - lo) / 1000 / ideal))
    return out


def fct_hash(run):
    lines = sorted(open(run / "raw" / "fct.txt").read().splitlines())
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--e2e", default=os.environ.get("SIMAI_E2E"), help="SimAI-E2E root (or SIMAI_E2E)")
    ap.add_argument("--ref", type=Path, help="SimAI-E2E batch to compare rerun baselines with")
    ap.add_argument("--coflows", type=Path, metavar="GEN_DIR", help="per-coflow completion of the given runs")
    ap.add_argument("--fct-hash", action="store_true", help="print sha256 of each run's sorted fct.txt")
    ap.add_argument("paths", type=Path, nargs="+", help="batch dir, or run dirs with --coflows / --fct-hash")
    a = ap.parse_args()
    if not a.e2e:
        sys.exit("give --e2e <SimAI-E2E root> or set SIMAI_E2E")
    load_s5(a.e2e)
    if a.fct_hash:
        for run in a.paths:
            print(fct_hash(run), run)
        return
    if a.coflows:
        for run in a.paths:
            for kind, v in sorted(coflows(run, a.coflows).items()):
                t, sl = sorted(x for x, _ in v), sorted(y for _, y in v)
                q = lambda x, f: x[int(f * (len(x) - 1))]
                print(f"{run.parent.name:28s} {kind:8s} n={len(v):4d}  cct_us mean {sum(t) / len(t):8.1f} p99 {q(t, .99):8.1f}"
                      f"  | slowdown mean {sum(sl) / len(sl):5.2f} p50 {q(sl, .5):5.2f} p99 {q(sl, .99):5.2f}")
        return
    bad = 0
    for batch in a.paths:
        for run in sorted(p for p in batch.glob("*/s*") if p.name[1:].isdigit()):  # not s<N>.old-<time> (runner --force)
            if not (run / "manifest.json").exists():
                continue
            packed = (run / "summary.json").exists() and not (run / "raw" / "monitor" / "qlen.csv").exists()
            if packed:   # raw/ was gzip-packed after its summary was written: keep that summary
                m = json.loads((run / "summary.json").read_text())
            else:
                m = metrics(run)
                (run / "summary.json").write_text(json.dumps(m, indent=1))
            print(row(m))
            if a.ref and "pronoia" not in m["case"]:
                ref = a.ref / m["case"] / f"s{m['seed']}" / "summary.json"
                if ref.exists():
                    r = json.loads(ref.read_text())
                    same = all(r.get(k) == m.get(k) for k in KEYS)
                    bad += not same
                    print(f"    vs {ref.parent}: " + ("IDENTICAL" if same else "DIFFERENT " + str({k: (r.get(k), m.get(k)) for k in KEYS})))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
