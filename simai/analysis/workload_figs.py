#!/usr/bin/env python3
"""Figures of docs/workload.md from SimCCL's flow dump (raw/ncclFlowModel_detailed_flows.csv) of one TR-M and one
TR-D run: the server-to-server traffic matrix, the size distribution of cross-server messages, and the prior B of
each collective type (the same B as astra-sim Sys::pronoia_prior, via simai/tests/coll_prior_check.py). The dump
depends only on the workload and the rank placement, not on the CC or the topology.

    ~/venvs/analysis/bin/python simai/analysis/workload_figs.py <TR-M run dir> <TR-D run dir> [--out docs/figures]
"""
import argparse, sys
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "simai" / "tests"))
sys.path.insert(0, str(Path.home() / ".claude/skills/scipilot-figure-skill/scripts"))
from coll_prior_check import expected          # noqa: E402
from setup_style import setup_style            # noqa: E402
from visual_qa import audit_layout             # noqa: E402

GPN, SERVERS, MIB = 8, 16, 2 ** 20
OP = {"1": "ReduceScatter", "2": "AllGather", "4": "All-to-All"}
FILL = ["#a6cee3", "#fdbf6f", "#b2df8a", "#cab2d6"]     # pastel fills, told apart by hatches in grey too
HATCH = ["///", "\\\\\\", "xxx", "..."]


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(which="both", top=False, right=False)
    ax.set_axisbelow(True)


def save(fig, out, name):
    fig.canvas.draw()
    for p in audit_layout(fig) or []:
        print("layout:", p)
    for ext in ("pdf", "png"):
        fig.savefig(out / f"{name}.{ext}", dpi=300, bbox_inches="tight", facecolor="white")
    print("wrote", out / f"{name}.pdf", out / f"{name}.png")


def matrix(df):
    m = np.zeros((SERVERS, SERVERS))
    x = df[df.src // GPN != df.dest // GPN]
    np.add.at(m, (x.src // GPN, x.dest // GPN), x.flow_size / 1e9)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("trm")
    ap.add_argument("trd")
    ap.add_argument("--out", default=str(REPO / "docs" / "figures"))
    a = ap.parse_args()
    out = Path(a.out)
    setup_style(journal="general", lang="zh")
    # the skill's font probe can pick a font without CJK glyphs (Likhan on this machine): name the CJK font
    plt.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "Noto Sans CJK JP", "DejaVu Sans"]
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["axes.unicode_minus"] = False
    runs = {"TR-M": Path(a.trm), "TR-D": Path(a.trd)}
    dfs = {k: pd.read_csv(v / "raw" / "ncclFlowModel_detailed_flows.csv") for k, v in runs.items()}

    # 1. server-to-server bytes of one training window (cross-server flows only; NVLink traffic is not on the network)
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 3.2), constrained_layout=True)
    mats = {k: matrix(d) for k, d in dfs.items()}
    vmin = min(m[m > 0].min() for m in mats.values())
    vmax = max(m.max() for m in mats.values())
    for ax, (k, m) in zip(axs, mats.items()):
        im = ax.imshow(np.where(m > 0, m, np.nan), cmap="viridis", norm=LogNorm(vmin, vmax), origin="upper")
        ax.set_title(f"({'ab'[list(mats).index(k)]}) {k}：每个窗口 {m.sum():.0f} GB 跨服务器", fontsize=9)
        ax.set_xlabel("接收服务器")
        ax.set_ylabel("发送服务器")
        ax.set_xticks(range(0, SERVERS, 3))
        ax.set_yticks(range(0, SERVERS, 3))
        ax.tick_params(which="both", top=False, right=False)
        ax.minorticks_off()
    cb = fig.colorbar(im, ax=axs, shrink=0.85)
    ticks = [v for v in (0.5, 1, 2, 5, 10, 20, 50) if vmin <= v <= vmax]
    cb.set_ticks(ticks, labels=[f"{v:g}" for v in ticks])
    cb.ax.minorticks_off()
    cb.set_label("字节数（GB，对数刻度；空白 = 无流量）")
    save(fig, out, "workload-matrix")
    plt.close(fig)

    # 2. size of cross-server messages (ECDF by count and by bytes)
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.8), constrained_layout=True)
    for i, (k, d) in enumerate(dfs.items()):
        s = np.sort(d.loc[d.src // GPN != d.dest // GPN, "flow_size"].to_numpy() / MIB)
        axs[0].step(s, np.arange(1, len(s) + 1) / len(s), where="post", lw=1.6, ls=["-", "--"][i],
                    color=["#1f78b4", "#e66101"][i], label=f"{k}（{len(s)} 条）")
        axs[1].step(s, np.cumsum(s) / s.sum(), where="post", lw=1.6, ls=["-", "--"][i],
                    color=["#1f78b4", "#e66101"][i], label=k)
    for ax, t in zip(axs, ["(a) 按消息数", "(b) 按字节数"]):
        ax.set_xscale("log")
        ax.set_xlabel("跨服务器消息大小 S（MiB，对数刻度）")
        ax.set_ylabel("累积比例")
        ax.set_ylim(0, 1.02)
        ax.set_title(t, fontsize=9)
        ax.grid(axis="y", color="#dddddd", lw=0.6)
        style(ax)
    axs[0].legend(frameon=False, loc="lower right")
    save(fig, out, "workload-sizes")
    plt.close(fig)

    # 3. prior B against message size S per collective type
    rows = []
    for k, v in runs.items():
        _, summary = expected(v / "raw" / "ncclFlowModel_detailed_flows.csv", GPN)
        for (grp, op, _), c in summary.items():
            for (S, B, _), n in c.items():
                rows.append((k, f"{k} {grp} {OP[op]}", S / MIB, B / MIB, n))
    t = pd.DataFrame(rows, columns=["load", "type", "S", "B", "n"])
    t = t.groupby(["load", "type", "S", "B"], as_index=False).n.sum()
    t["label"] = t.apply(lambda r: f"{r.type}，S = {r.S:.1f} MiB", axis=1)
    t = t.sort_values(["load", "type", "S"], ascending=[False, True, True]).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(7.0, 0.34 * len(t) + 1.0), constrained_layout=True)
    y = np.arange(len(t))
    h = 0.38
    ax.barh(y - h / 2, t.S, h, color=FILL[0], hatch=HATCH[0], edgecolor="#333333", lw=0.5, label="消息大小 S")
    ax.barh(y + h / 2, t.B.where(t.B > 0, np.nan), h, color=FILL[1], hatch=HATCH[1], edgecolor="#333333", lw=0.5,
            label="先验 B（同一步、同一接收网卡、来自其他服务器的字节和）")
    for i, r in t.iterrows():
        ax.text(max(r.S, r.B) * 1.15, i, "NVLink，无先验" if r.B == 0 else f"B/S = {r.B / r.S:.0f}，{int(r.n)} 条",
                va="center", fontsize=7)
    ax.set_yticks(y, t.label, fontsize=7)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.set_xlim(1, 3e3)
    ax.set_xlabel("MiB（对数刻度）")
    ax.grid(axis="x", color="#dddddd", lw=0.6)
    style(ax)
    ax.legend(frameon=False, loc="lower right", fontsize=7)
    save(fig, out, "workload-prior")
    plt.close(fig)
    t.to_csv(out / "workload-prior.csv", index=False)


if __name__ == "__main__":
    main()
