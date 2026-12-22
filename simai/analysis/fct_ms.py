#!/usr/bin/env python3
"""P99 FCT in ms (measured, not divided by the ideal) for the training figures, from derived.json version 2
(simai/analysis/keep_derived.py). HPCC-paper ECN, T-ToR, 5 SEEDs.

    python3 simai/analysis/fct_ms.py > results/simai/2026-12-22-fct-ms/table.md

pooled  the five runs' flows in one set, P99 from the 1400-bin log histogram (within 0.6 %)
mean    mean over SEEDs of each run's exact P99
Also, as a check of the slowdown figure: pooled P99 FCT slowdown (FCT / standalone FCT) from version 1's fct_hist.
"""
import json, math
from pathlib import Path
R = Path("/home/claude/pronoia/runs/202612"); O = Path("/home/claude/pronoia-osc/runs/202612")
BINS = ["<1 MiB", "1–4 MiB", "4–16 MiB", "16–64 MiB", "≥64 MiB"]
ALGS = {"trm-tor": [("DCQCN", R / "1220-rc1-t5-base-paper/trm-tor-dcqcn"), ("HPCC", R / "1220-rc1-t5-base-paper/trm-tor-hpcc"),
                    ("OSCAR", O / "1221-rc1-oscar-swift-trm-tor/trm-tor-oscar"),
                    ("只闭环", R / "1220-rc1-t5-ablate/trm-tor-pronoia_cp2_pr0"), ("完整 Pronoia", R / "1220-rc1-t5-fix-s1-5/trm-tor-pronoia_cp2")],
        "trd-tor": [("DCQCN", R / "1220-rc1-t5-base-paper/trd-tor-dcqcn"), ("HPCC", R / "1220-rc1-t5-base-paper/trd-tor-hpcc"),
                    ("OSCAR", O / "1222-rc1-oscar-swift-trd-tor/trd-tor-oscar"), ("只闭环", None), ("完整 Pronoia", R / "1220-rc1-t5-fix-s1-5/trd-tor-pronoia_cp2")]}
NAME = {"trm-tor": "TR-M（DeepSeek-V3）× T-ToR", "trd-tor": "TR-D（Llama 3 70B）× T-ToR"}


def hq(counts, lo, hi, q):
    n = sum(counts)
    if not n:
        return None
    k = math.ceil(q * n); c = 0
    for i, x in enumerate(counts):
        c += x
        if c >= k:
            return 10 ** (lo + (i + 0.5) * (hi - lo) / len(counts))


def load(d):
    out, miss = [], []
    for s in range(1, 6):
        p = d / f"s{s}" / "derived.json"
        j = json.loads(p.read_text()) if p.is_file() else {}
        (out if j.get("v", 1) >= 2 else miss).append((s, j))
    return out, miss


def main():
    print(__doc__.split("\n\n")[0].replace("\n", " ") + "\n")
    for scen, algs in ALGS.items():
        print(f"## {NAME[scen]}\n")
        print("| 算法 | 次数 | 全部流 P99 FCT（ms），合并 / 各次均值 | " + " | ".join(BINS) + " | 全部流 P99 slowdown（合并） |")
        print("|---|---|---|" + "---|" * len(BINS) + "---|")
        for alg, d in algs:
            if d is None:
                why = "TR-D 的 OSCAR 正在跑" if alg == "OSCAR" else "TR-D 只闭环在压后的 22 次里，没跑"
                print(f"| {alg} | 0 | {why} |" + " |" * len(BINS) + " |"); continue
            ok, miss = load(d)
            if not ok:
                print(f"| {alg} | 0 | 原始数据不在 |" + " |" * len(BINS) + " |"); continue
            lo, hi, nb = ok[0][1]["fct_ms_hist"]["bins_log10_ms"]
            pooled = {}
            for b in range(len(BINS)):
                c = [0] * nb
                for _, j in ok:
                    for i, x in enumerate(j["fct_ms_hist"]["counts"].get(str(b), [0] * nb)):
                        c[i] += x
                pooled[b] = c
            allc = [sum(pooled[b][i] for b in pooled) for i in range(nb)]
            mean = sum(j["fct_ms"]["all"]["p99"] for _, j in ok) / len(ok)
            cells = []
            for b in range(len(BINS)):
                v = hq(pooled[b], lo, hi, .99); cells.append(f"{v:.2f}" if v else "–")
            sl = None
            L0, L1, N = ok[0][1]["bins_log10"]
            sc = [0] * N; under = over = 0
            for _, j in ok:
                for b, h in j["fct_hist"].items():
                    under += h["under"]; over += h["over"]
                    for i, x in enumerate(h["counts"]):
                        sc[i] += x
            n = sum(sc) + under + over; k = math.ceil(.99 * n) - under; c = 0
            for i, x in enumerate(sc):
                c += x
                if c >= k:
                    sl = 10 ** (L0 + (i + .5) * (L1 - L0) / N); break
            note = f"（缺 SEED {','.join(str(s) for s, _ in miss)}）" if miss else ""
            print(f"| {alg} | {len(ok)}{note} | {hq(allc, lo, hi, .99):.2f} / {mean:.2f} | " + " | ".join(cells) + f" | {sl:.1f} |")
        print()
    print("流大小分档的列为五次合并的 P99。slowdown 为 FCT 除以同一条流单独跑的 FCT（fct.txt 第 8 列）。")


if __name__ == "__main__":
    main()
