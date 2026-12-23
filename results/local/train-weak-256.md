# train-weak-256: DeepSeek-V3 and Llama 3 on 256 GPUs, 4 threads a run

Mean ± 95% interval over the runs, measured values. “–”: not reached in any run (convergence, recovery) or not measured.

## trm256

| algorithm | runs | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | 5 | 13.66 ± 0.53 | 3.504e+05 ± 4.2e+04 | 289.7 ± 11 | 16.69 ± 0.96 | 1.934 ± 0.034 | 26.61 ± 1.4 | 93.75 ± 2.5 | 103.3 ± 5.2 | 47.5 ± 3.5 | 6.434 ± 0.58 | 54.83 ± 2.7 | 33.47 ± 2.6 | 9.016 ± 0.4 |
| hpcc | 5 | 1.514 ± 0.24 | 0 ± 0 | 267.1 ± 22 | 13.39 ± 0.6 | 1.775 ± 0.024 | 22.47 ± 0.89 | 67.36 ± 6.1 | 73.69 ± 7.8 | 49.23 ± 7.6 | 7.3 ± 1.7 | 41.93 ± 1.6 | 28.85 ± 1.9 | 8.834 ± 0.34 |
| oscar | 5 | 1.127 ± 0.26 | 0 ± 0 | 254.5 ± 14 | 12.23 ± 0.56 | 1.696 ± 0.019 | 21.07 ± 1.1 | 68.14 ± 3.7 | 83.66 ± 7.5 | 49.11 ± 5.7 | 10.09 ± 1.2 | 39.05 ± 2.3 | 24.12 ± 2.4 | 9.482 ± 0.57 |
| pronoia | 5 | 0.7171 ± 0.18 | 0 ± 0 | 250 ± 22 | 12.08 ± 0.59 | 1.668 ± 0.02 | 20.25 ± 1.1 | 63.02 ± 5.4 | 70.42 ± 7.5 | 45.82 ± 8.9 | 6.851 ± 1.4 | 37.45 ± 1.6 | 26.51 ± 2 | 7.757 ± 0.43 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | +12.95 ± 0.61 | +3.504e+05 ± 4.2e+04 | +39.75 ± 13 | +4.603 ± 0.52 | +0.2659 ± 0.018 | +6.359 ± 0.81 | +30.73 ± 4.5 | +32.89 ± 4.3 | +1.682 ± 5.4 | -0.4177 ± 1.2 | +17.39 ± 1.8 | +6.962 ± 2.1 | +1.259 ± 0.16 |
| hpcc | +0.7971 ± 0.27 | +0 ± 0 | +17.15 ± 6.9 | +1.311 ± 0.3 | +0.1069 ± 0.0086 | +2.226 ± 0.31 | +4.344 ± 1.6 | +3.263 ± 4.1 | +3.413 ± 2.4 | +0.4487 ± 1.3 | +4.484 ± 0.67 | +2.337 ± 0.61 | +1.077 ± 0.16 |
| oscar | +0.4098 ± 0.23 | +0 ± 0 | +4.492 ± 12 | +0.1469 ± 0.68 | +0.02867 ± 0.021 | +0.8197 ± 0.79 | +5.119 ± 3.6 | +13.24 ± 9.5 | +3.289 ± 5.8 | +3.238 ± 1.9 | +1.606 ± 2 | -2.388 ± 2.4 | +1.725 ± 0.27 |

## trm256: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)

| algorithm | 1-4 MiB | 4-16 MiB | 16-64 MiB | >=64 MiB | all |
|---|---|---|---|---|---|
| dcqcn | 1.857 (29.1) | 4.884 (15.7) | 8.917 (15.0) | 53.8 (15.5) | 16.67 (22.3) |
| hpcc | 1.822 (28.1) | 4.088 (13.1) | 8.494 (14.2) | 35.88 (11.9) | 13.32 (20.6) |
| oscar | 2.52 (39.0) | 3.685 (11.8) | 10.2 (17.1) | 35.34 (11.5) | 12.21 (28.7) |
| pronoia | 1.9 (29.1) | 3.678 (11.8) | 7.406 (12.4) | 31.48 (11.1) | 12.07 (21.1) |

## trm256: queue length of all switch ports, weighted by time, KB

| algorithm | empty | P50 | P90 | P99 | P99.9 | P99.99 |
|---|---|---|---|---|---|---|
| dcqcn | 89.9% | 0 | 0.1202 | 2188 | 5623 | 8610 |
| hpcc | 90.7% | 0 | 0 | 8.511 | 50.7 | 312.6 |
| oscar | 87.4% | 0 | 0.1202 | 197.2 | 221.3 | 407.4 |
| pronoia | 86.5% | 0 | 4.169 | 142.9 | 199.5 | 295.1 |

