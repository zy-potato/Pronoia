#!/usr/bin/env python3
"""Keeps, beside each finished run's summary.json, the small part of raw/ that the paper figures need, so that the
figures survive a loss of raw/ (raw/ is not committed: up to ~380 MB a run). Writes <run>/derived.json:
  training (ncclFlowModel_EndToEnd.csv present): "cct" = t5_train.metrics(run)["cct"] (ms per collective, by type)
                                                 "fct_hist" = per size bin of e2_figs.SIZE_BINS, counts of FCT slowdown
                                                 (FCT / standalone FCT, fct.txt col 7 / col 8) in 2000 log bins on [1, 1e4)
                                                 plus "under" (< 1) and "over" (>= 1e4); quantiles from it are within 0.5%
  inference (flow file under in-mb*):            "ttft_ms", "tpot_ms" lists (e2_figs.infer_lists, SimAI-E2E definitions)
  incast (flow file under incast-*):             "fct" = the fct.txt lines (n <= 64)
    python3 simai/analysis/keep_derived.py <batch dir> [...]   (skips runs that already have derived.json)"""
import json, math, sys
from pathlib import Path
sys.argv, args = sys.argv[:1], sys.argv[1:]
import e2_figs as F   # noqa: E402  (its argparse is only in main)

NB, LO, HI = 2000, 0.0, 4.0   # log10 range


def hist(runs_fct):
    h = {i: {"counts": [0] * NB, "under": 0, "over": 0} for i in range(len(F.SIZE_BINS))}
    for line in open(runs_fct):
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


for batch in args:
    for run in sorted(Path(batch).glob("*/s*")):
        if not run.is_dir() or (run / "derived.json").is_file() or not (run / "summary.json").is_file():
            continue
        if json.loads((run / "summary.json").read_text()).get("status") != "finished" or not (run / "raw" / "fct.txt").is_file():
            continue
        man = json.loads((run / "manifest.json").read_text())
        flow = str(man.get("flow_file") or "")
        d = {"bins_log10": [LO, HI, NB], "size_bins_mib": F.SIZE_BINS}
        if (run / "raw" / "ncclFlowModel_EndToEnd.csv").is_file() and not flow:
            d["cct"] = F.t5_train.metrics(run)["cct"]
            d["fct_hist"] = hist(run / "raw" / "fct.txt")
        elif "/in-mb" in flow:
            t, p = F.infer_lists([run])
            d["ttft_ms"], d["tpot_ms"] = t, p
        elif "incast" in flow:
            d["fct"] = open(run / "raw" / "fct.txt").read().splitlines()
        else:
            continue
        (run / "derived.json").write_text(json.dumps(d, separators=(",", ":")))
        print("kept", run)
