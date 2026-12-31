#!/usr/bin/env python3
"""Staggering sync groups in training (branch group-stagger): DeepSeek-V3 on packets.

    python3 local/stagger_train.py run   --cases w128 [--place near,apart] [--var tally,ours,...] [--seeds 1-5] [--jobs N] [--threads N]
    python3 local/stagger_train.py table --cases w128 [...]

case: w128 (weak, 1 sequence per GPU), s128, s256 (strong scaling, simai/workloads/s3-train of branch e2-e3-specs).
place: near = the servers of an expert group (64 GPUs) side by side, apart = every rack holds servers of different groups (server L of the
job sits at (L mod 8) x groups + L / 8). In both every All-to-All waits first as DeepEP does (EP_BARRIER_NS); near0 / apart0: without that wait.
"""
import argparse, importlib.util, json, math, statistics as st, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench as b
import stagger as s

CASE = {"w128": ("trm", 128), "s128": ("trm-strong128", 128), "s256": ("trm-strong256", 256), "w256": ("trm256", 256)}
BARRIER = 5000
BG = 1 / 4                                     # weight of the gradient synchronisation in the variants with weights
VAR = {k: v for k, v in s.VAR.items() if k != "queue"}
for k in list(VAR):
    if isinstance(VAR[k], dict) and "GROUP_WEIGHT" in VAR[k]:
        VAR[k + "-sync"] = dict(VAR[k], GROUP_BG=BG)
b.STRONG = b.REPO / "simai/workloads/s3-train"


def topology(gpus, place):
    src = b.E2E / "SimAI-exp" / b.TOR.replace("128", str(gpus))
    if place.startswith("near"):
        return str(src)
    groups, n = gpus // 64, gpus // 8
    spec = importlib.util.spec_from_file_location("place", b.E2E / "SimAI-exp/tools/place_topology.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return s.write(s.GEN / f"T-ToR_{gpus}g-apart", m.place(src.read_text(), [(L % 8) * groups + L // 8 for L in range(n)])[0])


def spec(case, place, var, threads):
    v = VAR[var]
    algo, keys = (v, {}) if isinstance(v, str) else ("pronoia", dict(v))
    c = b.settings(CASE[case][0], algo, "", keys)
    c.update(name=f"{case}-{place}-{var}", topology=topology(CASE[case][1], place))
    if case.startswith("s"):
        c["workload"] = str(b.STRONG / f"tr-m-strong_{CASE[case][1]}g/workload.txt")
    if not place.endswith("0"):
        c["conf"]["EP_BARRIER_NS"] = BARRIER
    c["conf"]["BW_MON_INTERVAL"] = 1000
    if threads:
        c["threads"] = threads
    return c


def site(var):
    return SITE_OSCAR if var == "oscar" else "stagger5" if var.startswith("class7") else "stagger4" if var.startswith("wait") else SITE


def measure(a):
    case, place, var, seed = a
    bt = b.batch("rc1-staggertrain", site(var))
    n = f"{case}-{place}-{var}"
    if not bt or b.state(bt, n, seed) != "finished":
        return a, None
    return a, b.measure(bt / n / f"s{seed}", CASE[case][0])


def table(keys):
    with ProcessPoolExecutor(4) as p:
        data = {k: m for k, m in p.map(measure, keys) if m}
    print("| case | place | variant | seeds | iteration ms (all seeds) | against Tally, same seed | All-to-All mean ms | sync mean ms | peak queue MB | PFC |\n|" + "---|" * 10)
    for case, place, var in dict.fromkeys(k[:3] for k in keys):
        ms = [(k[3], data[k]) for k in keys if k[:3] == (case, place, var) and k in data]
        if not ms:
            continue
        d = [100 * (m["iteration_ms"] / data[case, place, "tally", k]["iteration_ms"] - 1) for k, m in ms if (case, place, "tally", k) in data]
        cct = [x for x in ms[0][1] if x.startswith("cct")]
        col = lambda w: next((f"{st.fmean(m[x] for _, m in ms):.2f}" for x in cct if w in x.lower() and "mean" in x), "–")
        print(f"| {case} | {place} | {var} | {len(ms)} | {', '.join('%.1f' % m['iteration_ms'] for _, m in ms)} | "
              f"{'%+.1f%% (%s)' % (st.fmean(d), ', '.join('%+.1f' % x for x in d)) if d else '–'} | {col('ep alltoall')} | {col('dp_ep reduce')} | "
              f"{max(m['peak_MB'] for _, m in ms):.1f} | {sum(m['pfc'] for _, m in ms)} |")
    if data:
        print("\nmetrics:", ", ".join(next(iter(data.values()))))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("run", "table"))
    ap.add_argument("--cases", default="w128")
    ap.add_argument("--place", default="near,apart")
    ap.add_argument("--var", default="tally,ours")
    ap.add_argument("--seeds", default="1-5")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--site", default="stagger3")
    ap.add_argument("--site-oscar", default="oscar-barrier")
    a = ap.parse_args()
    SITE, SITE_OSCAR = a.site, a.site_oscar
    keys = [(c, p, v, k) for c in a.cases.split(",") for p in a.place.split(",") for v in a.var.split(",") for k in b.seeds_of(a.seeds)]
    if a.what == "table":
        table(keys)
    else:
        for si in dict.fromkeys(site(k[2]) for k in keys):
            cs = [spec(*k, a.threads) for k in dict.fromkeys(k[:3] for k in keys) if site(k[2]) == si]
            b.runner("rc1-staggertrain", si, cs, b.seeds_of(a.seeds), a.jobs, False)
