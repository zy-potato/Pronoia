#!/usr/bin/env python3
"""Is a training scenario congested? Measured values from finished batches (no new runs).

    python3 simai/analysis/congestion.py

Per scenario and algorithm, HPCC-paper ECN (K_min 1.6 MB at 400 Gb/s), over the SEEDs in the batch (summary.json):
  iteration time (train_end_ns, ms), peak queue (MB), PFC pause frames (mean per run and sum), CNPs (mean per run).
From SEED 1's raw/monitor/qlen.csv(.gz) and ports.csv: total time with at least one switch port above K_min (ms), and
where the queue is, as the share of the queue-byte-time integral by port kind:
  ToR up      leaf (a switch with GPUs) -> spine (several flows hashed to one uplink)
  spine down  spine -> leaf
  host down   leaf -> GPU (the receiver's downlink: many-to-one)
and the peak per kind. pfc.csv: which kind of port sent the pauses.
"""
import csv, gzip, json, statistics as st, collections
from pathlib import Path
R = Path("/home/claude/pronoia/runs/202612")
KMIN = 1_600_000
SCEN = {"TR-M × T-ToR": ("trm-tor", R / "1220-rc1-t5-base-paper", R / "1220-rc1-t5-fix-s1-5", "T-ToR_128g", 5),
        "TR-D × T-ToR": ("trd-tor", R / "1220-rc1-t5-base-paper", R / "1220-rc1-t5-fix-s1-5", "T-ToR_128g", 5),
        "TR-M × T-RO51": ("trm-ro51", R / "1221-rc1-t5-base-ro51-s1", R / "1220-rc1-t5-fix-ro51-s1", "T-RO51_128g", 1)}


def op(p):
    for q in (p, Path(str(p) + ".gz")):
        if q.is_file():
            return gzip.open(q, "rt") if q.suffix == ".gz" else open(q)
    return None


def kinds(run):
    k = {}
    f = op(run / "raw/monitor/ports.csv")
    if f is None:
        return None
    rows = list(csv.DictReader(f))
    has_gpu = {int(r["node"]) for r in rows if r["kind"] == "switch-host"} | {int(r["peer"]) for r in rows if r["kind"] == "host-switch"}
    for r in rows:
        n, p, peer = int(r["node"]), int(r["port"]), int(r["peer"])
        if r["kind"] in ("switch-host",):
            k[(n, p)] = "host down"
        elif r["kind"] == "switch-switch":
            k[(n, p)] = "ToR up" if n in has_gpu else "spine down"
    return k


def raw_stats(run, end_ns):
    K = kinds(run)
    f = op(run / "raw/monitor/qlen.csv")
    if f is None or K is None:
        return None
    rd = csv.reader(f); next(rd)
    last = {}; integ = collections.Counter(); peak = collections.Counter()
    over = []  # (t, +1/-1) events of a port crossing K_min
    for t, nd, pt, _, _, pb in rd:
        t, key, v = int(t), (int(nd), int(pt)), int(pb)
        kind = K.get(key)
        if kind is None:
            continue
        if key in last:
            t0, v0 = last[key]; integ[kind] += v0 * (t - t0)
            if (v0 > KMIN) != (v > KMIN):
                over.append((t, 1 if v > KMIN else -1))
        elif v > KMIN:
            over.append((t, 1))
        last[key] = (t, v); peak[kind] = max(peak[kind], v)
    for key, (t0, v0) in last.items():
        integ[K[key]] += v0 * max(0, end_ns - t0)
        if v0 > KMIN:
            over.append((end_ns, -1))
    over.sort(); n = 0; tot = 0; since = None
    for t, d in over:
        if n == 0 and d > 0: since = t
        n += d
        if n == 0 and since is not None: tot += t - since; since = None
    s = sum(integ.values()) or 1
    share = {k: integ[k] / s for k in ("ToR up", "spine down", "host down")}
    pf = collections.Counter()
    fp = op(run / "raw/monitor/pfc.csv")
    if fp is not None:
        for r in csv.DictReader(fp):
            if r.get("type") == "1":
                pf[K.get((int(r["node"]), int(r["port"])), "host/NIC")] += 1
    return dict(over_ms=tot / 1e6, share=share, peak={k: peak[k] / 1e6 for k in share}, pfc_by=dict(pf))


def main():
    for label, (load, bdir, pdir, topo, ns) in SCEN.items():
        print(f"\n## {label}（HPCC 论文 ECN，K_min 1.6 MB；{ns} 个 SEED）")
        for alg, d in (("DCQCN", bdir / f"{load}-dcqcn"), ("HPCC", bdir / f"{load}-hpcc"), ("Pronoia", pdir / f"{load}-pronoia_cp2")):
            S = [json.loads((d / f"s{k}" / "summary.json").read_text()) for k in range(1, ns + 1) if (d / f"s{k}" / "summary.json").is_file()]
            if not S:
                print(f"- {alg}: 没跑"); continue
            line = (f"- {alg}: 迭代 {st.fmean(s['train_end_ns'] for s in S)/1e6:.1f} ms，峰值 {st.fmean(s['peak_qlen_bytes'] for s in S)/1e6:.2f} MB，"
                    f"PFC 每次均值 {st.fmean(s['pfc_pauses'] for s in S):.0f}（{len(S)} 次合计 {sum(s['pfc_pauses'] for s in S)}），CNP 每次均值 {st.fmean(s['cnps'] for s in S):.0f}")
            r = raw_stats(d / "s1", S[0]["end_ns"])
            if r:
                line += (f"；SEED 1：超过 K_min 的时长 {r['over_ms']:.2f} ms，排队量占比 ToR 上行 {r['share']['ToR up']:.0%} / 核心下行 {r['share']['spine down']:.0%} / 接收端下行 {r['share']['host down']:.0%}，"
                         f"各类峰值 {r['peak']['ToR up']:.2f} / {r['peak']['spine down']:.2f} / {r['peak']['host down']:.2f} MB，PFC 发出方 {r['pfc_by'] or '无'}")
            else:
                line += "；SEED 1 没有原始数据"
            print(line)


if __name__ == "__main__":
    main()
