# train-weak-128: 逐条 CCT 和 FCT

由 `local/export_each.py weak-128` 从已有的原始结果导出，没有重跑仿真。

- `train-weak-128-cct-each.csv.gz`（0.1 MB）：每个集合通信一行，组内第一条流开始到最后一条流结束（`simai/analysis/collectives.py`）。Llama 3 不含 TP 类。`start_ms` 从仿真开始算。
- `train-weak-128-fct-each.csv.gz`（1.7 MB，691200 行）：每条跨服务器的流一行，不含 Llama 3 的 2 MiB 机内流。全部大小都在。
- 类别：DeepSeek-V3 的 `EP AllToAll` 是 All-to-All，`DP_EP` 是专家参数同步，`DP` 是其余参数同步；Llama 3 的 `DP` 是参数同步。

## 缺的运行

- DeepSeek-V3 oscar SEED 1：no local run
- DeepSeek-V3 oscar SEED 2：no local run
- DeepSeek-V3 oscar SEED 3：no local run
- DeepSeek-V3 oscar SEED 4：no local run
- DeepSeek-V3 oscar SEED 5：no local run
- Llama 3 oscar SEED 1：no local run
- Llama 3 oscar SEED 2：no local run
- Llama 3 oscar SEED 3：no local run
- Llama 3 oscar SEED 4：no local run
- Llama 3 oscar SEED 5：no local run

## 自检

**全部通过。**

- DeepSeek-V3：每次 416 个集合通信；流数 3.65 MiB 3840，7.29 MiB 3840，14.27 MiB 1792，27.68 MiB 5376，168.00 MiB 256，336.00 MiB 256
- Llama 3：每次 128 个集合通信；流数 2.25 MiB 7680，4.50 MiB 7680，10.50 MiB 7680，21.00 MiB 7680
- “与表比较”：由逐条数据重算的平均值，与 `train-weak-128-runs.csv`（云端基线：`local/ref/train-baselines.csv`，只有总平均，存的是舍入后的值） 同一次运行的值比较：各类别的平均 CCT，以及这次运行全部集合通信、全部流的总平均。Llama 3 的总平均按表的口径含 TP 和机内流，只用来核对，不在导出的文件里。表里没有的项不比。

| 模型 | 算法 | SEED | 集合通信 | 流 | 与表比较的项数 | 最大相对差 | 自检 | 运行目录 |
|---|---|---|---|---|---|---|---|---|
| DeepSeek-V3 | dcqcn | 1 | 416 | 15360 | 2 | 1.8e-06 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trm-tor-ecmp-dcqcn/s1` |
| DeepSeek-V3 | dcqcn | 2 | 416 | 15360 | 2 | 2.4e-06 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trm-tor-ecmp-dcqcn/s2` |
| DeepSeek-V3 | dcqcn | 3 | 416 | 15360 | 2 | 1.7e-06 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trm-tor-ecmp-dcqcn/s3` |
| DeepSeek-V3 | dcqcn | 4 | 416 | 15360 | 2 | 1.1e-06 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trm-tor-ecmp-dcqcn/s4` |
| DeepSeek-V3 | dcqcn | 5 | 416 | 15360 | 2 | 2.2e-06 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trm-tor-ecmp-dcqcn/s5` |
| DeepSeek-V3 | hpcc | 1 | 416 | 15360 | 2 | 2.5e-06 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trm-tor-ecmp-hpcc/s1` |
| DeepSeek-V3 | hpcc | 2 | 416 | 15360 | 2 | 1.2e-06 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trm-tor-ecmp-hpcc/s2` |
| DeepSeek-V3 | hpcc | 3 | 416 | 15360 | 2 | 2.9e-06 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trm-tor-ecmp-hpcc/s3` |
| DeepSeek-V3 | hpcc | 4 | 416 | 15360 | 2 | 1.5e-06 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trm-tor-ecmp-hpcc/s4` |
| DeepSeek-V3 | hpcc | 5 | 416 | 15360 | 2 | 8.5e-07 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trm-tor-ecmp-hpcc/s5` |
| DeepSeek-V3 | pronoia | 1 | 416 | 15360 | 7 | 3.4e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-train-pronoia/trm-pronoia/s1` |
| DeepSeek-V3 | pronoia | 2 | 416 | 15360 | 7 | 3.1e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-train-pronoia/trm-pronoia/s2` |
| DeepSeek-V3 | pronoia | 3 | 416 | 15360 | 7 | 2.8e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-train-pronoia/trm-pronoia/s3` |
| DeepSeek-V3 | pronoia | 4 | 416 | 15360 | 7 | 3.4e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-train-pronoia/trm-pronoia/s4` |
| DeepSeek-V3 | pronoia | 5 | 416 | 15360 | 7 | 4.9e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-train-pronoia/trm-pronoia/s5` |
| Llama 3 | dcqcn | 1 | 128 | 30720 | 2 | 2.6e-06 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trd-tor-ecmp-dcqcn/s1` |
| Llama 3 | dcqcn | 2 | 128 | 30720 | 2 | 3.8e-06 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trd-tor-ecmp-dcqcn/s2` |
| Llama 3 | dcqcn | 3 | 128 | 30720 | 2 | 1.5e-05 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trd-tor-ecmp-dcqcn/s3` |
| Llama 3 | dcqcn | 4 | 128 | 30720 | 2 | 1.1e-05 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trd-tor-ecmp-dcqcn/s4` |
| Llama 3 | dcqcn | 5 | 128 | 30720 | 2 | 1.4e-05 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trd-tor-ecmp-dcqcn/s5` |
| Llama 3 | hpcc | 1 | 128 | 30720 | 2 | 1.6e-05 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trd-tor-ecmp-hpcc/s1` |
| Llama 3 | hpcc | 2 | 128 | 30720 | 2 | 1.1e-05 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trd-tor-ecmp-hpcc/s2` |
| Llama 3 | hpcc | 3 | 128 | 30720 | 2 | 1.2e-05 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trd-tor-ecmp-hpcc/s3` |
| Llama 3 | hpcc | 4 | 128 | 30720 | 2 | 6.8e-06 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trd-tor-ecmp-hpcc/s4` |
| Llama 3 | hpcc | 5 | 128 | 30720 | 2 | 1.0e-05 | ok | `network-sim/SimAI-runs/202612/1212-p0-s5-train/trd-tor-ecmp-hpcc/s5` |
| Llama 3 | pronoia | 1 | 128 | 30720 | 4 | 5.4e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-train-pronoia/trd-pronoia/s1` |
| Llama 3 | pronoia | 2 | 128 | 30720 | 4 | 3.7e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-train-pronoia/trd-pronoia/s2` |
| Llama 3 | pronoia | 3 | 128 | 30720 | 4 | 3.8e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-train-pronoia/trd-pronoia/s3` |
| Llama 3 | pronoia | 4 | 128 | 30720 | 4 | 4.4e-14 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-train-pronoia/trd-pronoia/s4` |
| Llama 3 | pronoia | 5 | 128 | 30720 | 4 | 4.7e-15 | ok | `SimAI-Pronoia/closed-loop/runs/202612/1223-rc1-local-train-pronoia/trd-pronoia/s5` |
