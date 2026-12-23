#!/usr/bin/env python3
"""Figures of the small scenarios (no training load; T-ToR_128g) from results/local/{incast,convergence,ablation}.csv and *-series.csv.

    python3 local/figs/plot_small.py [--check]     writes results/local/figs/small-{fig6,fig7,incast-start,burst,ablation}.{pdf,png}

Bars: mean of 15 runs, whiskers: 95 % confidence interval (t). Curves: one run (first set of starts, SEED 1).
Style, colours and the layout check are those of plot_weak.py.
"""
import csv, sys
from collections import defaultdict
from plot_weak import ALGOS, DASH, FILL, HATCH, LINE, NAME, RES, W, bars, legend, letter, plt, save
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, MaxNLocator, NullLocator

FLOWS = [("8", "#1F4E8C", "-"), ("16", "#E08A2B", (0, (4, 1.2))), ("9", "#4FAA70", (0, (5, 1, 1, 1))), ("32", "#B0418A", (0, (1.4, .9)))]
STAT, SER = {}, defaultdict(list)
for g in ("incast", "convergence", "ablation"):
    for r in csv.DictReader(open(RES / f"{g}.csv")):
        if r["mean"]:
            STAT[r["scenario"], r["algorithm"], r["metric"]] = float(r["mean"]), float(r["ci95"] or 0), int(r["runs"]), int(r["runs_without_value"])
for g in ("incast", "join4", "burst"):
    for r in csv.DictReader(open(RES / f"{g}-series.csv")):
        SER[r["scenario"], r["algorithm"], r["metric"]].append((int(r["time_us"]), float(r["value"])))


def fig6():
    """four flows join 0.3 ms apart; every algorithm has its own panel"""
    fig, ax = plt.subplots(1, 4, figsize=(W, 2.05), sharey=True)
    fig.subplots_adjust(left=.055, right=.985, top=.81, bottom=.30, wspace=.1)
    fair = [(0, 400), (.3, 200), (.6, 400 / 3), (.9, 100), (3, 100)]
    for i, (x, a) in enumerate(zip(ax, ALGOS)):
        x.step(*zip(*fair), where="post", color="#9A9A9A", lw=2.6, alpha=.45, zorder=1)
        for n, c, d in FLOWS:
            x.plot(*zip(*[(t / 1000, v) for t, v in SER["join4-j0", a, f"gbps_{n}"] if t <= 3000]), color=c, ls=d, lw=1.1, zorder=3)
        x.set(xlim=(0, 3), ylim=(0, 420), xlabel="Time (ms)")
        x.set_xticks([0, 1, 2, 3])
        x.set_title(NAME[a], fontsize=8, pad=3, color=LINE[a], fontweight="bold")
        letter(x, i, y=-.38)
    ax[0].set_ylabel("Throughput (Gb/s)")
    h = [Line2D([], [], color=c, ls=d, lw=1.3, label=f"Flow {k + 1}") for k, (n, c, d) in enumerate(FLOWS)]
    fig.legend(handles=h + [Line2D([], [], color="#9A9A9A", lw=2.6, alpha=.45, label="Fair share")], loc="upper center", ncol=5, frameon=False,
               bbox_to_anchor=(.5, .995), handlelength=2.4, columnspacing=2, borderaxespad=0)
    save(fig, "small-fig6")


def fig7():
    fig, ax = plt.subplots(1, 3, figsize=(W, 2.05), gridspec_kw=dict(width_ratios=[1.2, 1.2, 1]))
    fig.subplots_adjust(left=.055, right=.985, top=.87, bottom=.265, wspace=.29)
    sc = ["inc8tor16m", "inc16x16m", "inc32x16m"]
    bars(ax[0], sc, lambda s, a: STAT[s, a, "all_done_ms"][:2], lambda v: f"{v:.1f}", fs=5.9)
    bars(ax[1], sc, lambda s, a: STAT[s, a, "peak_MB"][:2], lambda v: f"{v:.1f}", fs=5.9)
    for x, l in zip(ax, ("Completion time (ms)", "Peak queue (MB)")):
        x.set_xticklabels(["8", "16", "32"]); x.set(xlabel="Senders", ylabel=l)
    for a in reversed(ALGOS):
        p = [(t / 1000, max(v, 1)) for t, v in SER["inc32x16m-j0", a, "queue_KB"] if t >= 3]
        ax[2].plot(*zip(*p), color=LINE[a], ls=DASH[a], lw=1.5 if a == "pronoia" else 1.0, zorder=5 if a == "pronoia" else 3)
    ax[2].set(xscale="log", yscale="log", xlim=(.003, 15), ylim=(1.5, 5e4), xlabel="Time since the start (ms)", ylabel="Queue length")
    ax[2].xaxis.set_major_locator(FixedLocator([.01, .1, 1, 10])); ax[2].set_xticklabels(["0.01", "0.1", "1", "10"])
    ax[2].yaxis.set_major_locator(FixedLocator([10, 100, 1000, 1e4])); ax[2].set_yticklabels(["10 KB", "100 KB", "1 MB", "10 MB"])
    ax[2].yaxis.set_minor_locator(NullLocator())
    for i in range(3):
        letter(ax[i], i, y=-.29)
    legend(fig, "bar", .995)
    save(fig, "small-fig7")


def curves(ax, sc, metric, t0, t1, scale=1.0, shift=0, step=False):
    for a in reversed(ALGOS):
        p = [(t - shift, v * scale) for t, v in SER[sc, a, metric] if t0 <= t <= t1]
        k = dict(color=LINE[a], ls=DASH[a], lw=1.6 if a == "pronoia" else 1.1, zorder=5 if a == "pronoia" else 3)
        ax.step(*zip(*p), where="pre", **k) if step else ax.plot(*zip(*p), **k)
    ax.set_xlim(t0 - shift, t1 - shift)


def start():
    """32 to 1: what the senders send and what waits at the receiver's port in the first 100 us"""
    fig, ax = plt.subplots(1, 2, figsize=(W * .72, 2.05))
    fig.subplots_adjust(left=.085, right=.98, top=.87, bottom=.265, wspace=.24)
    for a in ALGOS:
        SER["s", a, "send"] = [(0, SER["inc32x16m-j0", a, "send_gbps"][0][1])] + SER["inc32x16m-j0", a, "send_gbps"]
    curves(ax[0], "s", "send", 0, 100, 1e-3, step=True)
    ax[0].axhline(.4, color="#C03030", lw=.8, zorder=2)
    ax[0].annotate("bottleneck link: 0.4 Tb/s", (75, .4), (62, 3.6), fontsize=7, color="#C03030", ha="center", arrowprops=dict(arrowstyle="-|>", color="#C03030", lw=.6))
    ax[0].set(ylim=(0, 14), ylabel="Total sending rate (Tb/s)")
    curves(ax[1], "inc32x16m-j0", "queue_KB", 0, 100, 1e-3)
    ax[1].set(ylim=(0, 24), ylabel="Queue length (MB)")
    for i, x in enumerate(ax):
        x.set_xlabel("Time since the start (µs)"); letter(x, i, y=-.29)
    legend(fig, "line", .995)
    save(fig, "small-incast-start")


def burst():
    fig, ax = plt.subplots(1, 2, figsize=(W * .72, 2.05))
    fig.subplots_adjust(left=.085, right=.98, top=.87, bottom=.265, wspace=.24)
    for a in ALGOS:
        SER["burst-j0", a, "queue_KB"].sort()
    curves(ax[0], "burst-j0", "long_gbps", 900, 3000, shift=1000)
    ax[0].set(ylim=(0, 420), ylabel="Long flow (Gb/s)")
    curves(ax[1], "burst-j0", "queue_KB", 960, 1500, 1e-3, shift=1000)
    ax[1].set(ylim=(0, 16), ylabel="Queue length (MB)")
    for i, x in enumerate(ax):
        x.set_xlabel("Time since the burst (µs)"); letter(x, i, y=-.29)
    legend(fig, "line", .995)
    save(fig, "small-burst")


def ablation():
    v = [("pronoia", "Pronoia"), ("pronoia_start1bdp", "start at 1 BDP"), ("pronoia_onceperloop", "one update per RTT"),
         ("pronoia_sametarget", "same target queue"), ("pronoia_twoloops", "gap over two loops")]
    fill, hatch = [FILL["pronoia"], "#F8CFA0", "#BFE0C6", "#E2E2E2", "#D9CDEB"], ["", "....", "\\\\\\\\", "////", "xxxx"]
    fig, ax = plt.subplots(1, 3, figsize=(W, 1.9))
    fig.subplots_adjust(left=.055, right=.985, top=.84, bottom=.13, wspace=.24)
    for i, (x, (s, m, l, f)) in enumerate(zip(ax, [("inc32x4m", "peak_MB", "Peak queue (MB)", "{:.1f}"), ("join4", "converge_ms", "Convergence time (ms)", "{:.2f}"),
                                                     ("burst", "burst_done_ms", "Burst completion (ms)", "{:.2f}")])):
        top = max(STAT[s, a, m][0] + STAT[s, a, m][1] for a, _ in v if (s, a, m) in STAT)
        for j, (a, _) in enumerate(v):
            y = STAT.get((s, a, m))
            if y is None:
                x.text(j, top * .03, "not converged", ha="center", va="bottom", fontsize=7, color="#A02020", rotation=90)
                continue
            assert y[3] == 0, (s, a, m, y)
            x.bar(j, y[0], .72, color=fill[j], hatch=hatch[j], edgecolor="black", linewidth=.5, zorder=2)
            x.errorbar(j, y[0], y[1], fmt="none", ecolor="black", elinewidth=.6, capsize=2, capthick=.6, zorder=3)
            x.annotate(f.format(y[0]), (j, y[0] + y[1]), (0, 1.2), textcoords="offset points", ha="center", va="bottom", fontsize=6.5,
                       color=LINE["pronoia"] if j == 0 else "#222222", fontweight="bold" if j == 0 else "normal")
        x.set(ylim=(0, top * 1.14), xlim=(-.6, 4.6), ylabel=l); x.set_xticks([]); x.yaxis.set_major_locator(MaxNLocator(5, steps=[1, 2, 5, 10]))
        letter(x, i, y=-.05)
    h = [plt.Rectangle((0, 0), 1, 1, facecolor=fill[j], hatch=hatch[j], edgecolor="black", linewidth=.5, label=n) for j, (_, n) in enumerate(v)]
    fig.legend(handles=h, loc="upper center", ncol=5, frameon=False, bbox_to_anchor=(.5, .995), handlelength=2, columnspacing=1.5, borderaxespad=0)
    save(fig, "small-ablation")


if __name__ == "__main__":
    fig6(); fig7(); start(); burst(); ablation()
