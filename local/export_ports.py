#!/usr/bin/env python3
"""Throughput of every switch port of the strong-256 training runs. Reads raw results only; run it again when more seeds have finished.

    nice -n 19 python3 local/export_ports.py [strong-256]

writes results/local/train-<group>-port-throughput.csv.gz and -port-throughput.md. Source: raw/monitor/bw.csv, the mean sending rate of
every port in every interval of 0.1 ms (ports without a row in an interval sent nothing). One row for each switch port that sent anything:
  bytes       everything the port sent, headers and ACKs included
  send_ms     total length of the intervals in which it sent more than 1 Gb/s
  send_gbps   mean rate over those intervals (empty if there are none: ports that only carry a few ACKs)
kind: ToR up (to a spine), spine down (to a ToR), ToR down (to a GPU). NVSwitches and network cards are left out.
"""
import csv, gzip, io, sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "simai/analysis"))
import bench, train_detail
from export_each import MODELS, SERVER, source, C


def one(run):
    kind = {k: v.replace("host down", "ToR down") for k, v in train_detail.ports(run).items()}
    m = dict(r for r in csv.reader(open(run / "raw/monitor/meta.csv")) if len(r) == 2)
    step = int(m["bw_interval_ns"])
    assert step == 100_000 and int(m["mon_end_ns"]) >= int(m["end_ns"]), run
    total, busy, n = defaultdict(float), defaultdict(float), Counter()
    with open(run / "raw/monitor/bw.csv") as f:
        next(f)
        for l in f:
            _, a, b, g = l.split(",")
            k, g = (int(a), int(b)), float(g)
            if k in kind and g > 0:
                total[k] += g
                if g > 1:
                    busy[k] += g; n[k] += 1
    rows = [(*k, kind[k], round(total[k] * step / 8), n[k] * step / 1e6, busy[k] / n[k] if n[k] else None) for k in sorted(total)]
    by = Counter()
    for r in rows:
        by[r[2]] += r[3]
    data = sum(int(x[4]) for x in map(str.split, open(run / "raw/fct.txt")) if C.node(x[0]) // SERVER != C.node(x[1]) // SERVER)
    return rows, by, data, Counter(kind.values()), int(m["end_ns"]) - int(m["bw_last_tick_ns"])


def main(group):
    out = f"{bench.OUT}/train-{group}-port-throughput"
    src = {(m, a, s): source(group, m, a, s) for m in MODELS for a in ("dcqcn", "hpcc", "oscar", "pronoia") for s in range(1, 6)}
    have = {k: v for k, v in src.items() if not isinstance(v, str)}
    lines = []
    with io.TextIOWrapper(gzip.GzipFile(out + ".csv.gz", "wb", 9, mtime=0), newline="") as h, ProcessPoolExecutor(1) as ex:
        w = csv.writer(h, lineterminator="\n"); w.writerow("model algorithm seed node port kind bytes send_ms send_gbps".split())
        for (m, a, s), (rows, by, data, n, tail) in zip(have, ex.map(one, have.values())):
            w.writerows([MODELS[m], a, s, *r[:4], f"{r[4]:.1f}", "" if r[5] is None else f"{r[5]:.3f}"] for r in rows)
            c = Counter(r[2] for r in rows)
            lines.append(f"| {MODELS[m]} | {a} | {s} | " + " | ".join(f"{c[k]} / {n[k]}" for k in ("ToR up", "spine down", "ToR down")) +
                         " | " + " | ".join(f"{by[k] / 1e9:.2f}" for k in ("ToR up", "spine down", "ToR down")) + f" | {data / 1e9:.2f} | {by['ToR down'] / data:.4f} | {tail / 1e3:.0f} |")
            print(lines[-1], flush=True)
    Path(out + ".md").write_text("\n".join([f"# train-{group}: 全部交换机端口的吞吐", "", "由 `local/export_ports.py` 从已有原始结果导出，没有重跑。列的定义见脚本开头。", "",
        f"已导出 {len(have)} 次，共 40 次。还没有的：" + ("，".join("%s-%s/s%d" % k for k in src if k not in have) or "无") + "。", "",
        "核对：端口数写成“有流量的 / 全部”；上行总字节应等于下行总字节；ToR 下行与跨服务器流的载荷之比应略大于包头开销 4148/4096 = 1.0127（另含 ACK）。最后一个采样点之后的一小段没有速率记录，长度见末列。", "",
        "| 模型 | 算法 | SEED | ToR 上行端口 | spine 下行端口 | ToR 下行端口 | ToR 上行 GB | spine 下行 GB | ToR 下行 GB | 流的载荷 GB | ToR 下行 / 载荷 | 末尾未采样 µs |",
        "|" + "---|" * 12, *lines, ""]))
    print(f"{Path(out + '.csv.gz').stat().st_size / 1e6:.2f} MB; {len(have)} of {len(src)} runs")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "strong-256")
