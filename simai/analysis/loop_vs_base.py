#!/usr/bin/env python3
"""Closed loop only (PRONOIA_PRIOR 0) against OSCAR, Swift (25 / 6.25 us), HPCC, DCQCN and full Pronoia, from finished
batches only (no new runs). Writes a markdown table to stdout.

    python3 simai/analysis/loop_vs_base.py

TR-mu (12 cases x 2 ECN), per case and algorithm, over SEED 1-5:
  peak MB    mean of peak_qlen_bytes
  PFC        sum over the 5 SEEDs
  slow/ideal mean of makespan / ideal, ideal = N S (4096 + 52) / 4096 x 8 / 400 Gb/s (one denominator for every algorithm)
  fast/slow  mean of (fastest flow's FCT / slowest flow's FCT) from fct.txt (raw or derived.json); "-" where only
             summaries exist (SimAI-E2E p0-s5-incast, 1218-rc1-pronoia-base05)
Training: TR-M x T-ToR (SEED 1-5) and TR-M x T-RO51 (SEED 1): train_end_ns (ms) and peak MB.
Sources: runs/202612/1220-rc1-t5-ablate (closed loop), 1220-rc1-t5-fix-s1-5 / -ro51-s1 (Pronoia), review branch
1221-rc1-oscar-swift-{incast,trm-tor} (OSCAR, Swift), SimAI-E2E 1213-p0-s5-incast and this repo's 1218-rc1-pronoia-base05
(HPCC, DCQCN incast), 1220-rc1-t5-base-paper, 1221-rc1-t5-base-e05, 1221-rc1-t5-base-ro51-s1 (HPCC, DCQCN training).
"""
import gzip, json, os, statistics as st
from pathlib import Path
R = Path("/home/claude/pronoia/runs/202612"); O = Path("/home/claude/pronoia-osc/runs/202612")
P0 = Path("/home/claude/work/network-sim/SimAI-runs/202612/1213-p0-s5-incast")
INC = [("ro51", 4), ("ro51", 8), ("ro51", 15), ("tor", 16), ("tor", 32), ("tor", 64)]
ALGS = ["closed loop", "OSCAR", "Swift 25", "Swift 6.25", "HPCC", "DCQCN", "Pronoia"]


def incast_dir(alg, topo, n, size, ecn):
    e = "-e05" if ecn else ""
    name = f"inc{n}x{size}m-{topo}"
    return {"closed loop": R / "1220-rc1-t5-ablate" / f"{name}-pronoia_pr0{e}",
            "OSCAR": O / "1221-rc1-oscar-swift-incast" / f"{name}-oscar{e}",
            "Swift 25": O / "1221-rc1-oscar-swift-incast" / f"{name}-swift25{e}",
            "Swift 6.25": O / "1221-rc1-oscar-swift-incast" / f"{name}-swift6{e}",
            "Pronoia": R / "1220-rc1-t5-fix-s1-5" / f"{name}-pronoia{e}",
            "HPCC": (R / "1218-rc1-pronoia-base05" / f"{topo}-n{n}-{size}m-hpcc-e05") if ecn else P0 / f"{topo}-n{n}-{size}m-hpcc",
            "DCQCN": (R / "1218-rc1-pronoia-base05" / f"{topo}-n{n}-{size}m-dcqcn-e05") if ecn else P0 / f"{topo}-n{n}-{size}m-dcqcn"}[alg]


def fct_lines(run):
    for f in ("raw/fct.txt", "raw/fct.txt.gz"):
        p = run / f
        if p.is_file():
            return (gzip.open(p, "rt") if f.endswith("gz") else open(p)).read().split("\n")
    d = run / "derived.json"
    if d.is_file():
        return json.loads(d.read_text()).get("fct") or []
    return None


def incast_cell(d, n, size):
    runs = [d / f"s{k}" for k in range(1, 6) if (d / f"s{k}" / "summary.json").is_file()]
    if not runs:
        return None
    S = [json.loads((r / "summary.json").read_text()) for r in runs]
    ideal = n * size * 2 ** 20 * (4096 + 52) / 4096 * 8 / 400e9 * 1e9
    ratios = []
    for r in runs:
        L = fct_lines(r)
        if L:
            f = [int(x.split()[6]) for x in L if x.strip()]
            ratios.append(min(f) / max(f))
    return dict(peak=st.fmean(s["peak_qlen_bytes"] for s in S) / 1e6, pfc=sum(s["pfc_pauses"] for s in S),
                slow=st.fmean(s.get("makespan_ns", s["end_ns"]) for s in S) / ideal,
                fs=st.fmean(ratios) if len(ratios) == len(runs) else None, n=len(runs))


def train_cell(d, seeds):
    S = [json.loads((d / f"s{k}" / "summary.json").read_text()) for k in seeds if (d / f"s{k}" / "summary.json").is_file()]
    if not S:
        return None
    return dict(win=st.fmean(s.get("train_end_ns", s["end_ns"]) for s in S) / 1e6,
                peak=st.fmean(s["peak_qlen_bytes"] for s in S) / 1e6, pfc=sum(s["pfc_pauses"] for s in S), n=len(S))


def main():
    for ecn in (False, True):
        print(f"\n### TR-μ，{'K_min = 0.5 BDP' if ecn else 'HPCC 论文 ECN'}（每格：峰值 MB / PFC 5 次合计 / 最慢流完成÷理想 / 最快÷最慢 FCT）\n")
        print("| 场景 | " + " | ".join(ALGS) + " |"); print("|---" * (len(ALGS) + 1) + "|")
        for topo, n in INC:
            for size in (4, 16):
                cells = []
                for a in ALGS:
                    c = incast_cell(incast_dir(a, topo, n, size, ecn), n, size)
                    cells.append("没跑" if c is None else
                                 f"{c['peak']:.2f} / {c['pfc']} / {c['slow']:.3f} / {'-' if c['fs'] is None else format(c['fs'], '.2f')}"
                                 + ("" if c["n"] == 5 else f"（{c['n']} 次）"))
                print(f"| {topo.upper()} N={n} {size} MiB | " + " | ".join(cells) + " |")
    print("\n### 训练（每格：迭代时间 ms / 峰值 MB / PFC 合计；括号里是 SEED 数）\n")
    T = {"TR-M × T-ToR（SEED 1–5）": ("trm-tor", range(1, 6)), "TR-M × T-RO51（SEED 1）": ("trm-ro51", [1])}
    algs = ["closed loop", "Pronoia", "OSCAR", "Swift 25", "Swift 6.25", "HPCC", "DCQCN"]
    print("| 场景 | ECN | " + " | ".join(algs) + " |"); print("|---" * (len(algs) + 2) + "|")
    for label, (lt, seeds) in T.items():
        for ecn in ("", "-e05"):
            row = []
            for a in algs:
                if a == "closed loop":
                    d = R / ("1220-rc1-t5-ablate" if lt == "trm-tor" else "none") / f"{lt}-pronoia_cp2_pr0{ecn}"
                elif a == "Pronoia":
                    d = R / ("1220-rc1-t5-fix-s1-5" if lt == "trm-tor" else "1220-rc1-t5-fix-ro51-s1") / f"{lt}-pronoia_cp2{ecn}"
                elif a in ("OSCAR", "Swift 25", "Swift 6.25"):
                    v = {"OSCAR": "oscar", "Swift 25": "swift25", "Swift 6.25": "swift6"}[a]
                    d = O / f"1221-rc1-oscar-swift-{lt if lt == 'trm-tor' else 'trm-ro51-s1'}" / f"{lt}-{v}{ecn}"
                else:
                    cc = a.lower()
                    b = ("1220-rc1-t5-base-paper" if not ecn else "1221-rc1-t5-base-e05") if lt == "trm-tor" else "1221-rc1-t5-base-ro51-s1"
                    d = R / b / f"{lt}-{cc}{ecn}"
                c = train_cell(d, seeds) if d.is_dir() else None
                row.append("没跑" if c is None else f"{c['win']:.1f} / {c['peak']:.2f} / {c['pfc']}（{c['n']}）")
            print(f"| {label} | {'0.5 BDP' if ecn else '论文'} | " + " | ".join(row) + " |")


if __name__ == "__main__":
    main()
