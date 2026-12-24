# train-strong-256: 逐条 CCT 和 FCT

由 `local/export_each.py strong-256` 从已有的原始结果导出，没有重跑仿真。

- `train-strong-256-cct-each.csv.gz`（0.2 MB）：每个集合通信一行，组内第一条流开始到最后一条流结束（`simai/analysis/collectives.py`）。Llama 3 不含 TP 类。`start_ms` 从仿真开始算。
- `train-strong-256-fct-each.csv.gz`（5.2 MB，3522560 行）：每条跨服务器的流一行，不含 Llama 3 的 4 MiB 机内流。全部大小都在。
- 类别：DeepSeek-V3 的 `EP AllToAll` 是 All-to-All，`DP_EP` 是专家参数同步，`DP` 是其余参数同步；Llama 3 的 `DP` 是参数同步。

## 缺的运行

没有缺，两个模型、四种算法、SEED 1–5 共 40 次都在。

## 自检

**全部通过。**

- DeepSeek-V3：每次 544 个集合通信；流数 1.77 MiB 15872，3.54 MiB 15872，28.55 MiB 3584，55.37 MiB 10752，84.00 MiB 1536，168.00 MiB 1536
- Llama 3：每次 128 个集合通信；流数 1.12 MiB 31744，2.25 MiB 31744，5.25 MiB 31744，10.50 MiB 31744
- “与表比较”：由逐条数据重算的平均值，与 `train-strong-256-runs.csv` 同一次运行的值比较：各类别的平均 CCT，以及这次运行全部集合通信、全部流的总平均。Llama 3 的总平均按表的口径含 TP 和机内流，只用来核对，不在导出的文件里。表里没有的项不比。

| 模型 | 算法 | SEED | 集合通信 | 流 | 与表比较的项数 | 最大相对差 | 自检 | 运行目录 |
|---|---|---|---|---|---|---|---|---|
| DeepSeek-V3 | dcqcn | 1 | 544 | 49152 | 7 | 8.9e-16 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong256-dcqcn/s1` |
| DeepSeek-V3 | dcqcn | 2 | 544 | 49152 | 7 | 5.6e-15 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong256-dcqcn/s2` |
| DeepSeek-V3 | dcqcn | 3 | 544 | 49152 | 7 | 8.7e-15 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong256-dcqcn/s3` |
| DeepSeek-V3 | dcqcn | 4 | 544 | 49152 | 7 | 2.1e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong256-dcqcn/s4` |
| DeepSeek-V3 | dcqcn | 5 | 544 | 49152 | 7 | 5.8e-15 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong256-dcqcn/s5` |
| DeepSeek-V3 | hpcc | 1 | 544 | 49152 | 7 | 1.6e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong256-hpcc/s1` |
| DeepSeek-V3 | hpcc | 2 | 544 | 49152 | 7 | 1.7e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong256-hpcc/s2` |
| DeepSeek-V3 | hpcc | 3 | 544 | 49152 | 7 | 2.0e-15 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong256-hpcc/s3` |
| DeepSeek-V3 | hpcc | 4 | 544 | 49152 | 7 | 1.9e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong256-hpcc/s4` |
| DeepSeek-V3 | hpcc | 5 | 544 | 49152 | 7 | 2.7e-15 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong256-hpcc/s5` |
| DeepSeek-V3 | oscar | 1 | 544 | 49152 | 7 | 3.5e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-oscar/trm-strong256-oscar/s1` |
| DeepSeek-V3 | oscar | 2 | 544 | 49152 | 7 | 4.1e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-oscar/trm-strong256-oscar/s2` |
| DeepSeek-V3 | oscar | 3 | 544 | 49152 | 7 | 2.5e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-oscar/trm-strong256-oscar/s3` |
| DeepSeek-V3 | oscar | 4 | 544 | 49152 | 7 | 4.3e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-oscar/trm-strong256-oscar/s4` |
| DeepSeek-V3 | oscar | 5 | 544 | 49152 | 7 | 7.3e-15 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-oscar/trm-strong256-oscar/s5` |
| DeepSeek-V3 | pronoia | 1 | 544 | 49152 | 7 | 2.1e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-pronoia/trm-strong256-pronoia/s1` |
| DeepSeek-V3 | pronoia | 2 | 544 | 49152 | 7 | 2.2e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-pronoia/trm-strong256-pronoia/s2` |
| DeepSeek-V3 | pronoia | 3 | 544 | 49152 | 7 | 1.4e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-pronoia/trm-strong256-pronoia/s3` |
| DeepSeek-V3 | pronoia | 4 | 544 | 49152 | 7 | 2.1e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-pronoia/trm-strong256-pronoia/s4` |
| DeepSeek-V3 | pronoia | 5 | 544 | 49152 | 7 | 1.9e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-pronoia/trm-strong256-pronoia/s5` |
| Llama 3 | dcqcn | 1 | 128 | 126976 | 4 | 1.7e-12 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trd-strong256-dcqcn/s1` |
| Llama 3 | dcqcn | 2 | 128 | 126976 | 4 | 1.8e-12 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trd-strong256-dcqcn/s2` |
| Llama 3 | dcqcn | 3 | 128 | 126976 | 4 | 1.5e-12 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trd-strong256-dcqcn/s3` |
| Llama 3 | dcqcn | 4 | 128 | 126976 | 4 | 1.8e-12 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trd-strong256-dcqcn/s4` |
| Llama 3 | dcqcn | 5 | 128 | 126976 | 4 | 1.6e-12 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trd-strong256-dcqcn/s5` |
| Llama 3 | hpcc | 1 | 128 | 126976 | 4 | 5.4e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trd-strong256-hpcc/s1` |
| Llama 3 | hpcc | 2 | 128 | 126976 | 4 | 5.0e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trd-strong256-hpcc/s2` |
| Llama 3 | hpcc | 3 | 128 | 126976 | 4 | 4.9e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trd-strong256-hpcc/s3` |
| Llama 3 | hpcc | 4 | 128 | 126976 | 4 | 5.4e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trd-strong256-hpcc/s4` |
| Llama 3 | hpcc | 5 | 128 | 126976 | 4 | 4.9e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trd-strong256-hpcc/s5` |
| Llama 3 | oscar | 1 | 128 | 126976 | 4 | 2.4e-12 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-oscar/trd-strong256-oscar/s1` |
| Llama 3 | oscar | 2 | 128 | 126976 | 4 | 2.2e-12 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-oscar/trd-strong256-oscar/s2` |
| Llama 3 | oscar | 3 | 128 | 126976 | 4 | 2.4e-12 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-oscar/trd-strong256-oscar/s3` |
| Llama 3 | oscar | 4 | 128 | 126976 | 4 | 2.4e-12 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-oscar/trd-strong256-oscar/s4` |
| Llama 3 | oscar | 5 | 128 | 126976 | 4 | 2.3e-12 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-oscar/trd-strong256-oscar/s5` |
| Llama 3 | pronoia | 1 | 128 | 126976 | 4 | 2.9e-12 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-pronoia/trd-strong256-pronoia/s1` |
| Llama 3 | pronoia | 2 | 128 | 126976 | 4 | 3.0e-12 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-pronoia/trd-strong256-pronoia/s2` |
| Llama 3 | pronoia | 3 | 128 | 126976 | 4 | 2.6e-12 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-pronoia/trd-strong256-pronoia/s3` |
| Llama 3 | pronoia | 4 | 128 | 126976 | 4 | 2.9e-12 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-pronoia/trd-strong256-pronoia/s4` |
| Llama 3 | pronoia | 5 | 128 | 126976 | 4 | 2.7e-12 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-pronoia/trd-strong256-pronoia/s5` |
