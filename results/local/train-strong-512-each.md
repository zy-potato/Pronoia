# train-strong-512: 逐条 CCT 和 FCT

由 `local/export_each.py strong-512` 从已有的原始结果导出，没有重跑仿真。

- `train-strong-512-cct-each.csv.gz`（0.2 MB）：每个集合通信一行，组内第一条流开始到最后一条流结束（`simai/analysis/collectives.py`）。Llama 3 不含 TP 类。`start_ms` 从仿真开始算。
- `train-strong-512-fct-each.csv.gz`（5.3 MB，3440640 行）：每条跨服务器的流一行。全部大小都在。
- 类别：DeepSeek-V3 的 `EP AllToAll` 是 All-to-All，`DP_EP` 是专家参数同步，`DP` 是其余参数同步；Llama 3 的 `DP` 是参数同步。

## 缺的运行

没有缺，DeepSeek-V3、四种算法、SEED 1–5 共 20 次都在。

## 自检

**全部通过。**

- DeepSeek-V3：每次 800 个集合通信；流数 0.87 MiB 64512，1.75 MiB 64512，14.27 MiB 7168，27.68 MiB 21504，42.00 MiB 7168，84.00 MiB 7168
- “与表比较”：由逐条数据重算的平均值，与 `train-strong-512-runs.csv` 同一次运行的值比较：各类别的平均 CCT，以及这次运行全部集合通信、全部流的总平均。Llama 3 的总平均按表的口径含 TP 和机内流，只用来核对，不在导出的文件里。表里没有的项不比。

| 模型 | 算法 | SEED | 集合通信 | 流 | 与表比较的项数 | 最大相对差 | 自检 | 运行目录 |
|---|---|---|---|---|---|---|---|---|
| DeepSeek-V3 | dcqcn | 1 | 800 | 172032 | 7 | 3.8e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong512-dcqcn/s1` |
| DeepSeek-V3 | dcqcn | 2 | 800 | 172032 | 7 | 3.3e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong512-dcqcn/s2` |
| DeepSeek-V3 | dcqcn | 3 | 800 | 172032 | 7 | 3.2e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong512-dcqcn/s3` |
| DeepSeek-V3 | dcqcn | 4 | 800 | 172032 | 7 | 2.7e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong512-dcqcn/s4` |
| DeepSeek-V3 | dcqcn | 5 | 800 | 172032 | 7 | 4.4e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong512-dcqcn/s5` |
| DeepSeek-V3 | hpcc | 1 | 800 | 172032 | 7 | 1.0e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong512-hpcc/s1` |
| DeepSeek-V3 | hpcc | 2 | 800 | 172032 | 7 | 9.9e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong512-hpcc/s2` |
| DeepSeek-V3 | hpcc | 3 | 800 | 172032 | 7 | 1.2e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong512-hpcc/s3` |
| DeepSeek-V3 | hpcc | 4 | 800 | 172032 | 7 | 8.8e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong512-hpcc/s4` |
| DeepSeek-V3 | hpcc | 5 | 800 | 172032 | 7 | 9.2e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-base/trm-strong512-hpcc/s5` |
| DeepSeek-V3 | oscar | 1 | 800 | 172032 | 7 | 5.5e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-oscar/trm-strong512-oscar/s1` |
| DeepSeek-V3 | oscar | 2 | 800 | 172032 | 7 | 5.5e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-oscar/trm-strong512-oscar/s2` |
| DeepSeek-V3 | oscar | 3 | 800 | 172032 | 7 | 4.9e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-oscar/trm-strong512-oscar/s3` |
| DeepSeek-V3 | oscar | 4 | 800 | 172032 | 7 | 5.7e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-oscar/trm-strong512-oscar/s4` |
| DeepSeek-V3 | oscar | 5 | 800 | 172032 | 7 | 5.6e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-oscar/trm-strong512-oscar/s5` |
| DeepSeek-V3 | pronoia | 1 | 800 | 172032 | 7 | 6.0e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-pronoia/trm-strong512-pronoia/s1` |
| DeepSeek-V3 | pronoia | 2 | 800 | 172032 | 7 | 5.1e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-pronoia/trm-strong512-pronoia/s2` |
| DeepSeek-V3 | pronoia | 3 | 800 | 172032 | 7 | 4.5e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-pronoia/trm-strong512-pronoia/s3` |
| DeepSeek-V3 | pronoia | 4 | 800 | 172032 | 7 | 6.8e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-pronoia/trm-strong512-pronoia/s4` |
| DeepSeek-V3 | pronoia | 5 | 800 | 172032 | 7 | 6.0e-13 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-strong-pronoia/trm-strong512-pronoia/s5` |
