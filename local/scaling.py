#!/usr/bin/env python3
"""Strong scaling of DeepSeek-V3 on 128, 256 and 512 GPUs: one table for the figure, from the tables of the three groups.

    python3 local/scaling.py        writes results/local/train-strong-scaling.csv and .md

Input: results/local/train-strong-{128,256,512}-runs.csv (bench.py table strong128 strong256 strong512-all). One row per GPUs, metric and
algorithm: mean and 95% interval over the seeds, and the difference from Pronoia in the same seed (positive: Pronoia is lower) with its
interval, over the seeds that both have. In the .md, "~": the interval of the difference holds 0.
"""
import csv, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench

GPUS = (128, 256, 512)
ALGO = ("pronoia", "oscar", "hpcc", "dcqcn")
METRIC = {"iteration_ms": "iteration time, ms", "cct_mean_ms": "mean CCT, ms", "cct_p99_ms": "P99 CCT, ms", "cct EP AllToAll mean_ms": "mean CCT of AlltoAll, ms",
          "cct DP_EP AllGather mean_ms": "mean CCT of AllGather (experts), ms", "cct DP_EP ReduceScatter mean_ms": "mean CCT of ReduceScatter (experts), ms",
          "cct DP AllGather mean_ms": "mean CCT of AllGather (other parameters), ms", "cct DP ReduceScatter mean_ms": "mean CCT of ReduceScatter (other parameters), ms",
          "fct_mean_ms": "mean FCT, ms", "fct_p99_ms": "P99 FCT, ms", "peak_MB": "peak queue, MB", "pfc": "PFC pause frames"}


def main():
    v = defaultdict(dict)
    for g in GPUS:
        for r in csv.DictReader(open(bench.OUT / f"train-strong-{g}-runs.csv")):
            if r["case"] == f"trm-strong{g}" and r["metric"] in METRIC:
                assert int(r["seed"]) not in v[g, r["metric"], r["algorithm"]], r
                v[g, r["metric"], r["algorithm"]][int(r["seed"])] = float(r["value"])
    text = ["# train-strong-scaling: DeepSeek-V3, STRONG scaling, 512 sequences in total (4, 2, 1 per GPU)", "",
            "Mean ± 95% interval; in brackets the difference from Pronoia in the same seed (positive: Pronoia is lower), ~: its interval holds 0.", ""]
    with open(bench.OUT / "train-strong-scaling.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow("gpus metric algorithm mean ci95 seeds diff_mean diff_ci95 diff_seeds seeds_pronoia_lower".split())
        for k, name in METRIC.items():
            text += [f"## {name}", "", "| GPUs | " + " | ".join(ALGO) + " |", "|---" * 5 + "|"]
            for g in GPUS:
                p, cells = v[g, k, "pronoia"], []
                for a in ALGO:
                    x = v[g, k, a]; m, h = bench.mean_ci(list(x.values()))
                    d = [x[s] - p[s] for s in sorted(x) if s in p]; dm, dh = bench.mean_ci(d)
                    w.writerow([g, k, a, f"{m:.6g}", f"{h:.6g}", len(x), *(["", "", "", ""] if a == "pronoia" else [f"{dm:.6g}", f"{dh:.6g}", len(d), sum(i > 0 for i in d)])])
                    cells.append(f"{m:.4g} ± {h:.2g}" + (f" ({len(x)} seeds)" if len(x) != 5 else "") + ("" if a == "pronoia" else f" [{dm:+.3g} ± {dh:.2g}{' ~' if abs(dm) <= dh else ''}]"))
                text.append(f"| {g} | " + " | ".join(cells) + " |")
            text.append("")
    (bench.OUT / "train-strong-scaling.md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
