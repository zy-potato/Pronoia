#!/usr/bin/env python3
"""Every collective and every network flow of the training runs, for the CDFs of CCT and FCT. Reads raw results only.

    nice -n 19 python3 local/export_each.py weak-256|weak-128|strong-256|strong-128|strong-512

writes results/local/train-<group>-{cct,fct}-each.csv.gz and train-<group>-each.md (sources, missing runs, self-check).

CCT: simai/analysis/collectives.py, from the start of the group's first flow to the end of its last one; without the TP collectives of
Llama 3, which stay inside a server. FCT: flows between servers only, that is without the NVLink flows of those collectives.
Four algorithms, SEED 1-5, both models (strong-512: DeepSeek-V3 only); a run without raw data is listed as missing and nothing replaces it. The strong groups are written only
once all their runs have finished.
"""
import csv, gzip, io, json, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "simai/analysis"))
import bench
import collectives as C

MODELS = {"trm": "DeepSeek-V3", "trd": "Llama 3"}
CASE = {"weak-128": "", "weak-256": "256", "strong-128": "-strong128", "strong-256": "-strong256", "strong-512": "-strong512"}
# DCQCN and HPCC of weak 128: the raw data in the main environment; every mean, P99 and maximum equals local/ref/train-baselines.csv
MAIN = Path.home() / "research/projects/network-sim/SimAI-runs/202612/1212-p0-s5-train"
SERVER = 8                       # GPUs of one server
EXPECT = {("weak-256", "trm"): (544, {1857536: 15872, 3714048: 15872, 14967808: 3584, 29028352: 10752, 88080384: 1536, 176160768: 1536})}
BIG = 40e6                       # bytes: above this only these sizes of DeepSeek-V3 stay in the FCT file
KEEP = {14967808, 29028352, 88080384, 176160768}


def source(group, model, algo, seed):
    """the run directory, or the reason why there is none"""
    if group == "weak-128" and algo in ("dcqcn", "hpcc"):
        r = MAIN / f"{model}-tor-ecmp-{algo}/s{seed}"
    else:
        b = bench.batch("rc1-local-strong" if group.startswith("strong") else "rc1-local-train", bench.SITE[algo])
        r = b / bench.case_name(model + CASE[group], algo, "") / f"s{seed}"
        if (s := bench.state(b, r.parent.name, seed)) != "finished":
            return f"no local run ({s})" if s else "no local run"
        built = json.loads((r / "manifest.json").read_text())["spec"]["env"]["PN_BUILD"]
        if algo == "pronoia" and built != (bench.ROOT / "bin/pronoia/VERSION").read_text().strip():
            return f"not the final version: {built}"
    return r if (r / "raw/fct.txt").is_file() and (r / "raw/ncclFlowModel_detailed_flows.csv").is_file() else "raw data gone"


def flows(run):
    """[(collective, size, start, end, same server)], matched to the collectives as in collectives.load"""
    named, f = defaultdict(list), defaultdict(list)
    with open(run / "raw/ncclFlowModel_detailed_flows.csv") as h:
        for r in csv.DictReader(h):
            named[int(r["src"]), int(r["dest"]), int(r["flow_size"])].append(r["collective"])
    for l in open(run / "raw/fct.txt"):
        x = l.split()
        f[C.node(x[0]), C.node(x[1]), int(x[4])].append((int(x[5]), int(x[5]) + int(x[6])))
    return [(n, k[2], a, b, k[0] // SERVER == k[1] // SERVER) for k, v in f.items() for n, (a, b) in zip(named[k], sorted(v))]


def gz(path):
    return io.TextIOWrapper(gzip.GzipFile(path, "wb", 9, mtime=0), newline="", encoding="utf-8")


def write_fct(path, rows, keep):
    n = 0
    with gz(path) as h:
        w = csv.writer(h, lineterminator="\n"); w.writerow("model algorithm seed size_bytes collective fct_ms".split())
        for r in rows:
            if keep is None or r[0] != "DeepSeek-V3" or r[3] in keep:
                w.writerow([*r[:5], f"{r[5] / 1e6:.6f}"]); n += 1
    return n


def main(group):
    out = bench.OUT / f"train-{group}"
    want = [(m, a, s) for m in MODELS if (group, m) != ("strong-512", "trd") for a in ("dcqcn", "hpcc", "oscar", "pronoia") for s in range(1, 6)]
    src = {k: source(group, *k) for k in want}
    missing = {k: v for k, v in src.items() if isinstance(v, str)}
    if missing and group.startswith("strong"):
        sys.exit(f"not yet: {len(missing)} of {len(want)} runs are not there: " + ", ".join("%s-%s/s%d" % k for k in missing))
    table = defaultdict(dict)    # what the published tables hold: (case, algorithm, seed) -> metric -> value
    for r in csv.DictReader(open(f"{out}-runs.csv")):
        table[r["case"][:3], r["algorithm"].split()[0], int(r["seed"])][r["metric"]] = float(r["value"])
    if group == "weak-128":      # the stored results of its baselines, rounded to 6 digits
        for r in csv.DictReader(open(bench.HERE / "ref/train-baselines.csv")):
            table[r["case"], r["algo"], int(r["seed"])].setdefault(r["metric"], float(r["value"]))
    fct, count, bad, lines, tp = [], {}, [], [], set()
    with gz(f"{out}-cct-each.csv.gz") as h:
        w = csv.writer(h, lineterminator="\n"); w.writerow("model algorithm seed collective name start_ms cct_ms".split())
        for (m, a, s), run in src.items():
            if isinstance(run, str):
                continue
            c, fl = C.load(run), flows(run)
            kind = {n: k for k, n, *_ in c}
            span = {}
            for n, _, x, y, _ in fl:
                t = span.get(n, (x, y)); span[n] = min(t[0], x), max(t[1], y)
            err = [] if span == {n: (x, y) for _, n, _, x, y in c} else ["flows and collectives do not match"]
            inside = {(z, kind[n].startswith("TP")) for n, z, *_, same in fl if same}   # Llama 3: TP flows of one size; DeepSeek-V3: none
            tp.update(z for z, _ in inside)
            if [t for _, t in inside] != ([True] if m == "trd" else []):
                err.append("the flows inside a server are not the TP flows of one size")
            net = [(n, z, x, y) for n, z, x, y, same in fl if not same]
            if any(kind[n].startswith("TP") for n, *_ in net):
                err.append("a TP flow between servers")
            col = sorted((k, x, n, y) for k, n, _, x, y in c if m != "trd" or not k.startswith("TP"))
            w.writerows([MODELS[m], a, s, k, n, f"{x / 1e6:.6f}", f"{(y - x) / 1e6:.6f}"] for k, x, n, y in col)
            fct += sorted((MODELS[m], a, s, z, kind[n], y - x) for n, z, x, y in net)
            size = dict(sorted(Counter(z for _, z, *_ in net).items()))
            count.setdefault(m, (len(col), size))
            if count[m] != (len(col), size) or EXPECT.get((group, m), count[m]) != (len(col), size):
                err.append(f"{len(col)} collectives, flows {size}")
            # against the published table: by kind, and over everything the run holds (Llama 3: with TP, as in the table)
            t = table[m, a, s]; mean = defaultdict(list); far = 0; checked = 0
            for k, x, n, y in col:
                mean[f"cct {k} mean_ms"].append((y - x) / 1e6)
            mean["cct_mean_ms"] = [(y - x) / 1e6 for *_, x, y in c]
            mean["fct_mean_ms"] = [(y - x) / 1e6 for _, _, x, y, _ in fl]
            for k, v in mean.items():
                if k in t:
                    checked += 1; d = abs(sum(v) / len(v) / t[k] - 1); far = max(far, d)
            if not checked or far > 3e-5:              # the stored values are rounded
                err.append(f"{checked} means compared with the table, off by up to {far:.2g}")
            bad += [f"{m}-{a}/s{s}: {e}" for e in err]
            lines.append(f"| {MODELS[m]} | {a} | {s} | {len(col)} | {len(net)} | {checked} | {far:.1e} | {'; '.join(err) or 'ok'} | `{run.relative_to(Path.home() / 'research/projects')}` |")
            print(lines[-1], flush=True)
    path, keep = Path(f"{out}-fct-each.csv.gz"), None
    n = write_fct(path, fct, keep)
    if path.stat().st_size > BIG:
        keep = KEEP; n = write_fct(path, fct, keep)
    mb = lambda p: f"{Path(p).stat().st_size / 1e6:.1f} MB"
    md = [f"# train-{group}: 逐条 CCT 和 FCT", "", f"由 `local/export_each.py {group}` 从已有的原始结果导出，没有重跑仿真。", "",
          f"- `train-{group}-cct-each.csv.gz`（{mb(f'{out}-cct-each.csv.gz')}）：每个集合通信一行，组内第一条流开始到最后一条流结束（`simai/analysis/collectives.py`）。Llama 3 不含 TP 类。`start_ms` 从仿真开始算。",
          f"- `train-{group}-fct-each.csv.gz`（{mb(path)}，{n} 行）：每条跨服务器的流一行{'，不含 Llama 3 的 ' + '、'.join(f'{z / 2**20:g}' for z in sorted(tp)) + ' MiB 机内流' if tp else ''}。" + ("**DeepSeek-V3 只留 14.27、27.68、84、168 MiB 四种大小**，因为全部流超过 40 MB。" if keep else "全部大小都在。"),
          "- 类别：DeepSeek-V3 的 `EP AllToAll` 是 All-to-All，`DP_EP` 是专家参数同步，`DP` 是其余参数同步；Llama 3 的 `DP` 是参数同步。", "", "## 缺的运行", ""]
    md += [f"- {MODELS[k[0]]} {k[1]} SEED {k[2]}：{v}" for k, v in missing.items()] or [f"没有缺，{'两个模型' if len(want) == 40 else 'DeepSeek-V3'}、四种算法、SEED 1–5 共 {len(want)} 次都在。"]
    md += ["", "## 自检", "", "**全部通过。**" if not bad else "**没有通过：** " + "；".join(bad), ""]
    md += [f"- {MODELS[m]}：每次 {c} 个集合通信；流数 " + "，".join(f"{z / 2**20:.2f} MiB {k}" for z, k in v.items()) for m, (c, v) in count.items()]
    md += ["- “与表比较”：由逐条数据重算的平均值，与 `train-%s-runs.csv`%s 同一次运行的值比较：各类别的平均 CCT，以及这次运行全部集合通信、全部流的总平均。Llama 3 的总平均按表的口径含 TP 和机内流，只用来核对，不在导出的文件里。表里没有的项不比。" % (group, "（云端基线：`local/ref/train-baselines.csv`，只有总平均，存的是舍入后的值）" if group == "weak-128" else ""), "",
           "| 模型 | 算法 | SEED | 集合通信 | 流 | 与表比较的项数 | 最大相对差 | 自检 | 运行目录 |", "|---|---|---|---|---|---|---|---|---|", *lines, ""]
    Path(f"{out}-each.md").write_text("\n".join(md))
    print(f"\n{mb(f'{out}-cct-each.csv.gz')}, {mb(path)}, {n} flows{', only four sizes of DeepSeek-V3' if keep else ''}; missing {len(missing)}; self-check:", bad or "ok")
    sys.exit(bool(bad))


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in CASE:
        sys.exit(__doc__)
    main(sys.argv[1])
