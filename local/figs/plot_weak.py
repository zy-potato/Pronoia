#!/usr/bin/env python3
"""Weak-scaling training figures of the paper from results/local/train-weak-<gpus>*.csv.

    python3 local/figs/plot_weak.py [128 256] [--check]     writes results/local/figs/weak-<gpus>-{fig4,fig5,tradeoff}.{pdf,png}

fig4      (a) iteration time (b) P99 CCT (c) P99 FCT of the largest flow class (d) share of port time above a queue length
fig5      DeepSeek-V3: (a) P99 FCT slowdown by flow size (b) queue and (c) throughput of one port, the same for all algorithms
tradeoff  iteration time against peak queue, every seed
Bars and large markers: mean of SEED 1-5; whiskers: 95 % confidence interval (t). P99 FCT: flows of the five runs together.
A model whose runs are not all in the csv is left out of the figure.
"""
import csv, sys
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FixedLocator, FuncFormatter, MultipleLocator, NullLocator

RES = Path(__file__).resolve().parents[2] / "results/local"
ALGOS = ["pronoia", "oscar", "hpcc", "dcqcn"]
NAME = dict(pronoia="Pronoia", oscar="OSCAR", hpcc="HPCC", dcqcn="DCQCN")
LINE = dict(pronoia="#1B5FAA", oscar="#D9731A", hpcc="#4FAA70", dcqcn="#5C5C5C")
FILL = dict(pronoia="#1B5FAA", oscar="#F8CFA0", hpcc="#BFE0C6", dcqcn="#E2E2E2")
HATCH = dict(pronoia="", oscar="....", hpcc="\\\\\\\\", dcqcn="////")
DASH = dict(pronoia="-", oscar=(0, (1.2, 1)), hpcc=(0, (5, 1.2, 1.2, 1.2)), dcqcn=(0, (3.5, 1.4)))
MARK = dict(pronoia="o", oscar="^", hpcc="D", dcqcn="s")
MODEL = {"trm": "DeepSeek-V3", "trd": "Llama 3"}
W = 7.16
WINDOW = {"128": (10, 21), "256": (9.5, 20)}       # ms: one communication phase of the port, from before its first to after its last flow
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Liberation Serif", "Nimbus Roman", "Times New Roman"], "mathtext.fontset": "stix",
    "font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 8,
    "axes.linewidth": .6, "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#E3E3E3", "grid.linewidth": .5,
    "xtick.major.width": .6, "ytick.major.width": .6, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
    "hatch.linewidth": .45, "pdf.fonttype": 42, "lines.linewidth": 1.2, "axes.labelpad": 2.5})


def rows(name):
    p = RES / name
    out = list(csv.DictReader(open(p))) if p.is_file() else []
    for r in out:
        r["algorithm"] = r["algorithm"].split()[0]        # "dcqcn (cloud)": the runs of the other branch, same simulator
    return out


class Data:
    def __init__(s, g):
        s.g, sfx = g, "" if g == "128" else g
        s.stat, s.size, s.cdf, s.port, s.seeds = {}, {}, defaultdict(list), defaultdict(list), defaultdict(dict)
        for r in rows(f"train-weak-{g}.csv"):
            if r["mean"]:
                s.stat[r["scenario"], r["algorithm"], r["metric"]] = float(r["mean"]), float(r["ci95"] or 0), int(r["runs"])
        for r in rows(f"train-weak-{g}-by-size.csv"):
            s.size[r["case"], r["algorithm"], r["flow_size"]] = float(r["fct_p99_ms"]), float(r["slowdown_p99"])
        for r in rows(f"train-weak-{g}-queue-cdf.csv"):
            s.cdf[r["case"], r["algorithm"]].append((float(r["queue_KB"]), float(r["share_of_port_time"])))
        for r in rows(f"train-weak-{g}-one-port.csv"):
            s.port[r["algorithm"]].append((float(r["time_ms"]), float(r["queue_KB"]), float(r["gbps"])))
        base = RES.parents[1] / "local/ref/train-baselines.csv"
        for r in rows(f"train-weak-{g}-runs.csv") + ([dict(r, algorithm=r["algo"]) for r in csv.DictReader(open(base))] if g == "128" else []):
            s.seeds[r["case"], r["algorithm"], r["metric"]][int(r["seed"])] = float(r["value"])
        s.cases = [c + sfx for c in MODEL if all(s.stat.get((c + sfx, a, "iteration_ms"), (0, 0, 0))[2] == 5 for a in ALGOS)]
        s.model = lambda c: MODEL[c[:3]]
        s.trm = "trm" + sfx


def letter(ax, i, text="", y=-.30):
    ax.text(.5, y, f"({'abcd'[i]}) {text}".strip(), transform=ax.transAxes, ha="center", va="top", fontsize=8)


def bars(ax, groups, value, fmt, top=1.13, fs=6.2):
    """value(group, algo) -> (mean, ci)"""
    w, hi = .222, 0
    for j, a in enumerate(ALGOS):
        for i, c in enumerate(groups):
            v, ci = value(c, a)
            x = i + (j - 1.5) * w
            ax.bar(x, v, w * .92, color=FILL[a], edgecolor="black" if a != "pronoia" else "#0E3A6B", linewidth=.5, hatch=HATCH[a], zorder=2)
            if ci:
                ax.errorbar(x, v, ci, fmt="none", ecolor="black", elinewidth=.6, capsize=1.6, capthick=.6, zorder=3)
            ax.annotate(fmt(v), (x, v + ci), (0, 1.2), textcoords="offset points", ha="center", va="bottom", fontsize=fs, zorder=4,
                        color=LINE["pronoia"] if a == "pronoia" else "#222222", fontweight="bold" if a == "pronoia" else "normal")
            hi = max(hi, v + ci)
    ax.set_ylim(0, hi * top)
    ax.set_xlim(-.5, len(groups) - .5)
    ax.set_xticks(range(len(groups)))
    ax.tick_params(axis="x", length=0)


def legend(fig, kind, y=1.0):
    if kind == "bar":
        h = [Patch(facecolor=FILL[a], edgecolor="black", hatch=HATCH[a], linewidth=.5, label=NAME[a]) for a in ALGOS]
    else:
        h = [Line2D([], [], color=LINE[a], ls=DASH[a], lw=1.4, label=NAME[a]) for a in ALGOS]
    fig.legend(handles=h, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(.5, y), handlelength=2.2, columnspacing=2.2, borderaxespad=0)


def save(fig, name):
    (RES / "figs").mkdir(exist_ok=True)
    if "--check" in sys.argv:                                  # layout check of the figure skill
        sys.path.insert(0, str(Path.home() / ".claude/skills/scipilot-figure-skill/scripts"))
        from visual_qa import audit_layout
        print(name, audit_layout(fig))
    for e in ("pdf", "png"):
        fig.savefig(RES / "figs" / f"{name}.{e}", dpi=300)
    plt.close(fig)
    print(name)


def fig4(d):
    fig, ax = plt.subplots(1, 4, figsize=(W, 2.05), gridspec_kw=dict(width_ratios=[1.12, 1.1, 1.08, 1]))
    fig.subplots_adjust(left=.062, right=.982, top=.87, bottom=.265, wspace=.34)
    whole = lambda v: f"{v:.0f}" if v >= 10 else f"{v:.1f}"
    big = lambda c, a: next(d.size[c, a, k][0] for k in (">=64 MiB", "16-64 MiB", "4-16 MiB") if (c, a, k) in d.size)
    for i, (lab, f) in enumerate([("Iteration time (ms)", lambda c, a: d.stat[c, a, "iteration_ms"][:2]),
                                  ("P99 CCT (ms)", lambda c, a: d.stat[c, a, "cct_p99_ms"][:2]),
                                  ("P99 FCT (ms)", lambda c, a: (big(c, a), 0))]):
        bars(ax[i], d.cases, f, whole)
        ax[i].set_xticklabels([d.model(c) for c in d.cases])
        ax[i].set_ylabel(lab)
        letter(ax[i], i, y=-.29)
    ccdf(ax[3], d, d.trm)
    letter(ax[3], 3, y=-.29)
    legend(fig, "bar", .995)
    save(fig, f"weak-{d.g}-fig4")


def ccdf(ax, d, case):
    for a in reversed(ALGOS):
        p = [(x, 100 * (1 - y)) for x, y in d.cdf[case, a] if x >= 5]
        p = [(x, y) for x, y in p if y > 1e-5]
        ax.plot(*zip(*p), color=LINE[a], ls=DASH[a], lw=1.7 if a == "pronoia" else 1.2, drawstyle="steps-post", zorder=5 if a == "pronoia" else 3)
    ax.set(xscale="log", yscale="log", xlim=(10, 2e4), ylim=(1e-4, 20), xlabel="Queue length $x$", ylabel="Time with queue > $x$ (%)")
    ax.xaxis.set_major_locator(FixedLocator([10, 100, 1000, 10000]))
    ax.set_xticklabels(["10 KB", "100 KB", "1 MB", "10 MB"])
    ax.yaxis.set_major_locator(FixedLocator([1e-4, 1e-3, 1e-2, .1, 1, 10]))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}" if v >= .01 else f"$10^{{{round(__import__('math').log10(v))}}}$"))
    ax.yaxis.set_minor_locator(NullLocator())


def fig5(d, t0, t1):
    fig = plt.figure(figsize=(W, 2.1))
    g = fig.add_gridspec(1, 3, left=.055, right=.985, top=.875, bottom=.275, wspace=.34, width_ratios=[1.12, 1, 1])
    ax = fig.add_subplot(g[0])
    names = ["1-4 MiB", "4-16 MiB", "16-64 MiB", ">=64 MiB"]
    bars(ax, names, lambda s, a: (d.size[d.trm, a, s][1], 0), lambda v: f"{v:.0f}", fs=6)
    ax.set_xticklabels(["1–4", "4–16", "16–64", "≥64"])
    ax.set(xlabel="Flow size (MiB)", ylabel="P99 FCT slowdown")
    letter(ax, 0, y=-.30)
    # (b): DCQCN needs MB, the others KB
    h = g[1].subgridspec(2, 1, height_ratios=[1, 1.5], hspace=.14)
    up, lo = fig.add_subplot(h[0]), fig.add_subplot(h[1])
    tp = fig.add_subplot(g[2])
    for a in ("dcqcn", "hpcc", "oscar", "pronoia"):
        p = [r for r in d.port[a] if t0 <= r[0] <= t1]
        t = [r[0] for r in p]
        k = dict(color=LINE[a], ls=DASH[a], lw=1.4 if a == "pronoia" else 1.0, zorder=5 if a == "pronoia" else 3)
        if a == "dcqcn":
            up.plot(t, [r[1] / 1000 for r in p], **k)
        else:
            lo.plot(t, [r[1] for r in p], **k)
        tp.plot(t, [r[2] for r in p], **k)
    for x in (up, lo, tp):
        x.set_xlim(t0, t1); x.xaxis.set_major_locator(MultipleLocator(2))
    up.set_ylim(0, 9); up.set_yticks([0, 4, 8], ["0", "4 MB", "8 MB"]); up.tick_params(labelbottom=False)
    lo.set_ylim(0, 250); lo.set_yticks([0, 100, 200], ["0", "100 KB", "200 KB"])
    lo.set_xlabel("Time (ms)"); tp.set_xlabel("Time (ms)")
    b = g[1].get_position(fig)
    fig.text(b.x0 - .067, (b.y0 + b.y1) / 2, "Queue length", rotation=90, ha="center", va="center", fontsize=8)
    tp.set_ylim(0, 420); tp.set_yticks([0, 100, 200, 300, 400]); tp.set_ylabel("Throughput (Gb/s)")
    letter(tp, 2, y=-.30)
    lo.text(.5, -.30 * (b.y1 - b.y0) / lo.get_position().height, "(b)", transform=lo.transAxes, ha="center", va="top", fontsize=8)
    legend(fig, "line", .995)
    save(fig, f"weak-{d.g}-fig5")


def tradeoff(d):
    n = len(d.cases)
    fig, ax = plt.subplots(1, n, figsize=(3.5, 1.95), squeeze=False, sharey=True)
    fig.subplots_adjust(left=.125, right=.98, top=.80, bottom=.215, wspace=.1)
    for x, c in zip(ax[0], d.cases):
        for a in ALGOS:
            t, q = d.seeds[c, a, "iteration_ms"], d.seeds[c, a, "peak_MB"]
            assert sorted(t) == sorted(q) == [1, 2, 3, 4, 5], (c, a, sorted(t))
            x.scatter([t[s] for s in t], [q[s] for s in t], s=9, marker=MARK[a], color=LINE[a], alpha=.35, linewidths=0, zorder=3)
            x.scatter(d.stat[c, a, "iteration_ms"][0], d.stat[c, a, "peak_MB"][0], s=42, marker=MARK[a], color=LINE[a],
                      edgecolors="black", linewidths=.6, zorder=6 if a == "pronoia" else 5)
        x.margins(x=.1)
        x.set(yscale="log", ylim=(.3, 25), xlabel="Iteration time (ms)")
        x.set_title(d.model(c), fontsize=8, pad=3)
        x.grid(True, axis="both")
        x.yaxis.set_major_locator(FixedLocator([.5, 1, 2, 5, 10, 20])); x.yaxis.set_minor_locator(NullLocator())
        x.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    x = ax[0][0]
    x.set_ylabel("Peak queue (MB)")
    x.annotate("better", (.36, .46), (.52, .62), xycoords="axes fraction", textcoords="axes fraction", fontsize=7, color="#555555", style="italic",
               ha="center", va="center", arrowprops=dict(arrowstyle="-|>", color="#777777", lw=.8))
    fig.legend(handles=[Line2D([], [], ls="", marker=MARK[a], color=LINE[a], markeredgecolor="black", markeredgewidth=.5, ms=5, label=NAME[a])
                        for a in ALGOS], loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(.53, .995), handletextpad=.2, columnspacing=1.2, borderaxespad=0)
    save(fig, f"weak-{d.g}-tradeoff")


if __name__ == "__main__":
    for g in [x for x in sys.argv[1:] if x.isdigit()] or ("128", "256"):
        d = Data(g)
        print(g, "models:", d.cases)
        fig4(d); fig5(d, *WINDOW[g]); tradeoff(d)
