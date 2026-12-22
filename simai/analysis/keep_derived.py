#!/usr/bin/env python3
"""Keeps, beside each finished run's summary.json, the small part of raw/ that the paper figures need, so that the
figures survive a loss of raw/ (raw/ is not committed: up to ~380 MB a run). Writes <run>/derived.json:
  training (ncclFlowModel_EndToEnd.csv present): "cct" = t5_train.metrics(run)["cct"] (ms per collective, by type; rank 0's view only,
                                                 to be recomputed: see t5_train.py)
                                                 "fct_hist" = per size bin of e2_figs.SIZE_BINS, counts of FCT slowdown
                                                 (FCT / standalone FCT, fct.txt col 7 / col 8) in 2000 log bins on [1, 1e4)
                                                 plus "under" (< 1) and "over" (>= 1e4); quantiles from it are within 0.5%
  inference (flow file under in-mb*):            "ttft_ms", "tpot_ms" lists (e2_figs.infer_lists, SimAI-E2E definitions)
  incast (flow file under incast-*):             "fct" = the fct.txt lines (n <= 64)
Version 3 (2026-12-22, "v": 3; version 2 lacked the series of "top5") adds, from the same raw/ (runs whose raw/ is gone keep version 1):
  training: "fct_ms" exact FCT quantiles in ms (p50, p90, p99, p999, mean, n; fct.txt col 7) for all flows and per size bin;
            "fct_ms_hist" per size bin, counts of FCT in ms in 1400 log bins on [1e-4, 1e3) ms;
            "qlen_cdf" time-weighted queue length of every switch egress port (ports.csv kinds switch-switch and
            switch-host, split as ToR up / spine down / host down; NIC and NVSwitch ports left out) over
            [first flow start, train_end_ns]: per kind, port count, ns at zero, and ns per 1200 log bins of bytes on
            [1e2, 1e8) ("small" = 1..99 B); qlen.csv rows are changes that hold until the next row (1 us sampling);
            "mon" the monitor window and whether it covers [0, end_ns];
            "hot" the busiest switch port (largest queue-byte-time over the window) and the top 5 ports, each with its series in
            100 us bins: time-weighted mean and max queue (bytes) and throughput (Gb/s, bw.csv of that port)
  incast (flow under incast-*) and shared-bottleneck runs (rc1-conv, rc1-mjob flows): "hot" as above in 10 us bins;
  shared-bottleneck runs also "rates": per flow (fct.txt order) the sender's throughput in Gb/s per bw.csv bin
            (bw_interval_ns) and the CC rate from rate.csv (Gb/s, by src/dst/sport)
    python3 simai/analysis/keep_derived.py <batch dir> [...]   (skips runs whose derived.json is already version 3)"""
import bisect, collections, csv, gzip, json, math, sys
from pathlib import Path
sys.argv, args = sys.argv[:1], sys.argv[1:]
import e2_figs as F   # noqa: E402  (its argparse is only in main)

NB, LO, HI = 2000, 0.0, 4.0   # log10 range


def hist(runs_fct):
    h = {i: {"counts": [0] * NB, "under": 0, "over": 0} for i in range(len(F.SIZE_BINS))}
    for line in op(runs_fct):
        x = line.split()
        size, dur, alone = int(x[4]) / 2 ** 20, int(x[6]), int(x[7])
        if alone <= 0:
            continue
        b = next(i for i, (lo, hi) in enumerate(F.SIZE_BINS) if lo <= size < hi)
        s = dur / alone
        if s < 1:
            h[b]["under"] += 1
        elif s >= 10 ** HI:
            h[b]["over"] += 1
        else:
            h[b]["counts"][min(NB - 1, int((math.log10(s) - LO) / (HI - LO) * NB))] += 1
    return h


QB = (2.0, 8.0, 1200)        # log10 bytes for qlen_cdf
MB = (-4.0, 3.0, 1400)       # log10 ms for fct_ms_hist


def op(p):
    for q in (p, Path(str(p) + ".gz")):
        if q.is_file():
            return gzip.open(q, "rt") if q.suffix == ".gz" else open(q)
    return None


def has(p):
    return p.is_file() or Path(str(p) + ".gz").is_file()


def meta(run):
    return {r[0]: r[1] for r in csv.reader(op(run / "raw/monitor/meta.csv")) if len(r) == 2}


def port_kinds(run):
    rows = list(csv.DictReader(op(run / "raw/monitor/ports.csv")))
    gpu_sw = {int(r["node"]) for r in rows if r["kind"] == "switch-host"}
    k = {}
    for r in rows:
        n, p = int(r["node"]), int(r["port"])
        if r["kind"] == "switch-host":
            k[(n, p)] = "host down"
        elif r["kind"] == "switch-switch":
            k[(n, p)] = "ToR up" if n in gpu_sw else "spine down"
    return k


def qrows(run):
    rd = csv.reader(op(run / "raw/monitor/qlen.csv")); next(rd)
    for t, nd, pt, _, _, pb in rd:
        yield int(t), (int(nd), int(pt)), int(pb)


def pct(v, q):
    return v[min(len(v) - 1, max(0, math.ceil(q * len(v)) - 1))] if v else None


def qstats(v):
    v = sorted(v)
    return {"p50": pct(v, .5), "p90": pct(v, .9), "p99": pct(v, .99), "p999": pct(v, .999),
            "mean": sum(v) / len(v) if v else None, "n": len(v)}


def window(run, summ):
    st = min(int(l.split()[5]) for l in op(run / "raw/fct.txt"))
    return st, int(summ.get("train_end_ns") or summ.get("end_ns") or meta(run)["end_ns"])


def scan(run, t0, t1, want_cdf):
    """one pass over qlen.csv: per port queue-byte-time over [t0, t1); per kind the time-weighted histogram"""
    K = port_kinds(run)
    last, integ = {}, collections.Counter()
    h = {k: {"ports": 0, "zero_ns": 0, "small_ns": 0, "ns": [0] * QB[2]} for k in ("ToR up", "spine down", "host down")}
    for key, kind in K.items():
        h[kind]["ports"] += 1
    def add(key, v, a, b):
        a, b = max(a, t0), min(b, t1)
        if b <= a or v <= 0:
            return
        integ[key] += v * (b - a)
        if want_cdf:
            hk = h[K[key]]
            if v < 10 ** QB[0]:
                hk["small_ns"] += b - a
            else:
                hk["ns"][min(QB[2] - 1, int((math.log10(v) - QB[0]) / (QB[1] - QB[0]) * QB[2]))] += b - a
    for t, key, v in qrows(run):
        if key not in K:
            continue
        if key in last:
            add(key, last[key][1], last[key][0], t)
        last[key] = (t, v)
    for key, (ta, v) in last.items():
        add(key, v, ta, t1)
    if want_cdf:
        for kind, hk in h.items():
            hk["zero_ns"] = hk["ports"] * (t1 - t0) - hk["small_ns"] - sum(hk["ns"])
    return K, integ, h


def series(run, keys, t0, t1, b):
    """per port in keys (one pass): time-weighted mean and max of its queue (bytes) in bins of b ns over [t0, t1) and its
    throughput (Gb/s, bw.csv rows, a row at t covering [t - bw_interval, t)) in bins of max(b, bw_interval)"""
    n = (t1 - t0 + b - 1) // b
    area = {k: [0.0] * n for k in keys}; mx = {k: [0] * n for k in keys}
    def add(k, v, a, c):
        a, c = max(a, t0), min(c, t1)
        while a < c:
            i = (a - t0) // b; e = min(c, t0 + (i + 1) * b)
            area[k][i] += v * (e - a); mx[k][i] = max(mx[k][i], v); a = e
    prev = {}
    for t, k, v in qrows(run):
        if k not in area:
            continue
        if k in prev:
            add(k, prev[k][1], prev[k][0], t)
        prev[k] = (t, v)
        if t0 <= t < t1:
            i = (t - t0) // b; mx[k][i] = max(mx[k][i], v)
    for k, (ta, v) in prev.items():
        add(k, v, ta, t1)
    bint = int(meta(run).get("bw_interval_ns", b))
    bb = max(b, bint); nbw = (t1 - t0 + bb - 1) // bb; kk = bb // bint
    bw = {k: [0.0] * nbw for k in keys}
    rd = csv.reader(op(run / "raw/monitor/bw.csv")); next(rd)
    for t, nd, pt, g in rd:
        k = (int(nd), int(pt))
        if k in bw:
            t = int(t)
            if t0 < t <= t1 + bint:
                bw[k][min(nbw - 1, (t - 1 - t0) // bb)] += float(g)
    return {k: {"t0_ns": t0, "bin_ns": b, "q_mean": [round(a / b) for a in area[k]], "q_max": mx[k], "gbps_bin_ns": bb,
                "gbps": [round(x / kk, 3) for x in bw[k]]} for k in keys}


def hot(run, K, integ, t0, t1, b):
    """the busiest port's series at top level; "top5" lists the five busiest with their series too (the busiest port
    differs between algorithms, the top five usually share ports, so a figure can pick one port for all algorithms)"""
    top = integ.most_common(5)
    if not top:
        return None
    S = series(run, [k for k, _ in top], t0, t1, b)
    key = top[0][0]
    return {"node": key[0], "port": key[1], "kind": K[key],
            "top5": [{"node": k[0], "port": k[1], "kind": K[k], "qbyte_ms": round(v / 1e6), **S[k]} for k, v in top], **S[key]}


def v2_train(run, summ):
    out = {}
    per = collections.defaultdict(list); allv = []
    for line in op(run / "raw/fct.txt"):
        x = line.split(); ms = int(x[6]) / 1e6; size = int(x[4]) / 2 ** 20
        b = next(i for i, (lo, hi) in enumerate(F.SIZE_BINS) if lo <= size < hi)
        per[b].append(ms); allv.append(ms)
    out["fct_ms"] = {"all": qstats(allv), **{str(b): qstats(v) for b, v in sorted(per.items())}}
    hh = {}
    for b, v in per.items():
        c = [0] * MB[2]
        for ms in v:
            c[min(MB[2] - 1, max(0, int((math.log10(max(ms, 1e-9)) - MB[0]) / (MB[1] - MB[0]) * MB[2])))] += 1
        hh[str(b)] = c
    out["fct_ms_hist"] = {"bins_log10_ms": list(MB), "counts": hh}
    t0, t1 = window(run, summ)
    m = meta(run)
    out["mon"] = {"start_ns": int(m["mon_start_ns"]), "end_ns": int(m["mon_end_ns"]), "qlen_interval_ns": int(m["qlen_interval_ns"]),
                  "covers_run": int(m["mon_start_ns"]) <= 0 and int(m["mon_end_ns"]) >= int(m["end_ns"])}
    K, integ, h = scan(run, t0, t1, True)
    out["qlen_cdf"] = {"window_ns": [t0, t1], "bins_log10_bytes": list(QB), "kinds": h}
    out["hot"] = hot(run, K, integ, t0, t1, 100_000)
    return out


def v2_short(run, summ, rates):
    out = {}
    t0, t1 = 0, int(summ.get("end_ns") or meta(run)["end_ns"])
    K, integ, _ = scan(run, t0, t1, False)
    out["hot"] = hot(run, K, integ, t0, t1, 10_000)
    if rates:
        fl = [l.split() for l in op(run / "raw/fct.txt")]
        node = lambda h: int(h, 16) >> 8 & 0xffff
        src = sorted({node(x[0]) for x in fl})
        bint = int(meta(run).get("bw_interval_ns", 10_000))
        thr = {n: collections.defaultdict(float) for n in src}
        rd = csv.reader(op(run / "raw/monitor/bw.csv")); next(rd)
        for t, nd, _, g in rd:
            if int(nd) in thr:
                thr[int(nd)][int(t)] += float(g)
        cc = collections.defaultdict(dict)
        f = op(run / "raw/monitor/rate.csv")
        if f is not None:
            for r in csv.DictReader(f):
                cc[(int(r["src"]), int(r["dst"]), int(r["sport"]))][int(r["time_ns"])] = round(int(r["rate_bps"]) / 1e9, 3)
        nb = t1 // bint + 1
        out["rates"] = {"bin_ns": bint, "flows": [
            {"src": node(x[0]), "dst": node(x[1]), "sport": int(x[2]), "start_ns": int(x[5]), "fct_ns": int(x[6]),
             "thr_gbps": [round(thr[node(x[0])].get((i + 1) * bint, 0.0), 3) for i in range(nb)],
             "cc_gbps": sorted(cc.get((node(x[0]), node(x[1]), int(x[2])), {}).items())} for x in fl]}
    return out


for batch in args:
    for run in sorted(Path(batch).glob("*/s*")):
        if not run.is_dir() or not (run / "summary.json").is_file():
            continue
        dj = run / "derived.json"
        old = json.loads(dj.read_text()) if dj.is_file() else None
        if old is not None and old.get("v", 1) >= 3:
            continue
        summ = json.loads((run / "summary.json").read_text())
        if summ.get("status") != "finished" or not has(run / "raw" / "fct.txt"):
            continue
        man = json.loads((run / "manifest.json").read_text())
        flow = str(man.get("flow_file") or "")
        d = old or {"bins_log10": [LO, HI, NB], "size_bins_mib": F.SIZE_BINS}
        try:
            if has(run / "raw" / "ncclFlowModel_EndToEnd.csv") and not flow:
                if "cct" not in d:
                    d["cct"] = F.t5_train.metrics(run)["cct"]
                    d["fct_hist"] = hist(run / "raw" / "fct.txt")
                d.update(v2_train(run, summ))
            elif "/in-mb" in flow:
                if old is None:
                    t, p = F.infer_lists([run])
                    d["ttft_ms"], d["tpot_ms"] = t, p
            elif "incast" in flow:
                if old is None:
                    d["fct"] = op(run / "raw" / "fct.txt").read().splitlines()
                d.update(v2_short(run, summ, rates=False))
            elif "/rc1-conv/" in flow or "/rc1-mjob/" in flow:
                d["fct"] = d.get("fct") or op(run / "raw" / "fct.txt").read().splitlines()
                d.update(v2_short(run, summ, rates=True))
            else:
                continue
        except Exception as e:   # a damaged raw/ file: keep what there is, say so
            print("v2 failed", run, repr(e)); continue
        d["v"] = 3
        dj.write_text(json.dumps(d, separators=(",", ":")))
        print("kept", run)
