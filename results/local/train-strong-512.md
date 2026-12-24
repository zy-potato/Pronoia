# train-strong-512: STRONG scaling, DeepSeek-V3, 512 GPUs, 1 sequence per GPU, four algorithms; only for `table`. SEED 1 of DCQCN, HPCC and OSCAR: cloud results, which hold iteration time, peak queue and PFC only

Mean ± 95% interval over the runs, measured values. “–”: not reached in any run (convergence, recovery) or not measured.

## trm-strong512

| algorithm | runs | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | 1 | 13.47 (1 run) | 5.411e+05 (1 run) | 315.9 (1 run) | – | – | – | – | – | – | – | – | – | – |
| hpcc | 1 | 2 (1 run) | 0 (1 run) | 298 (1 run) | – | – | – | – | – | – | – | – | – | – |
| oscar | 1 | 1.63 (1 run) | 0 (1 run) | 266.7 (1 run) | – | – | – | – | – | – | – | – | – | – |
| pronoia | 1 | 0.7787 (1 run) | 0 (1 run) | 277.9 (1 run) | 8.547 (1 run) | 1.038 (1 run) | 18.96 (1 run) | 72.95 (1 run) | 85.91 (1 run) | 45.81 (1 run) | 8.055 (1 run) | 48.78 (1 run) | 30.63 (1 run) | 8.094 (1 run) |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | +12.69 (1 run) | +5.411e+05 (1 run) | +38 (1 run) | – | – | – | – | – | – | – | – | – | – |
| hpcc | +1.221 (1 run) | +0 (1 run) | +20.1 (1 run) | – | – | – | – | – | – | – | – | – | – |
| oscar | +0.8513 (1 run) | +0 (1 run) | -11.2 (1 run) | – | – | – | – | – | – | – | – | – | – |

## trm-strong512: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)

| algorithm | <1 MiB | 1-4 MiB | 4-16 MiB | 16-64 MiB | >=64 MiB | all |
|---|---|---|---|---|---|---|
| pronoia | 0.9964 (37.1) | 1.503 (33.7) | 3.719 (11.9) | 10.25 (14.9) | 27.74 (15.5) | 8.547 (29.3) |

## trm-strong512: queue length of all switch ports, weighted by time, KB

| algorithm | empty | P50 | P90 | P99 | P99.9 | P99.99 |
|---|---|---|---|---|---|---|
| pronoia | 87.4% | 0 | 0.182 | 139.6 | 206.5 | 312.6 |

