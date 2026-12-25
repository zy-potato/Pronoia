# train-strong-512: STRONG scaling, DeepSeek-V3, 512 GPUs, 1 sequence per GPU, four algorithms; only for `table`

Mean ± 95% interval over the runs, measured values. “–”: not reached in any run (convergence, recovery) or not measured.

## trm-strong512

| algorithm | runs | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | 5 | 14.2 ± 1.4 | 5.655e+05 ± 7.9e+04 | 345.3 ± 24 | 11.76 ± 0.4 | 1.214 ± 0.013 | 25.17 ± 1.2 | 107.2 ± 3.9 | 121.4 ± 6.6 | 55.61 ± 9.9 | 7.219 ± 1.1 | 70.04 ± 2.1 | 42.89 ± 3.2 | 9.129 ± 0.4 |
| hpcc | 5 | 1.548 ± 0.38 | 0 ± 0 | 334.8 ± 36 | 9.381 ± 0.14 | 1.11 ± 0.011 | 22.02 ± 1.4 | 86.89 ± 13 | 97.06 ± 9 | 64.21 ± 15 | 9.284 ± 1.1 | 54.72 ± 2.9 | 38.28 ± 3.9 | 8.853 ± 0.32 |
| oscar | 5 | 1.21 ± 0.31 | 0 ± 0 | 310.6 ± 34 | 9.122 ± 0.32 | 1.054 ± 0.0072 | 20.75 ± 0.49 | 86.5 ± 11 | 128.9 ± 37 | 57.04 ± 12 | 10.75 ± 1.3 | 49.8 ± 0.93 | 33.37 ± 1.8 | 9.514 ± 0.26 |
| pronoia | 5 | 0.8908 ± 0.16 | 0 ± 0 | 310.8 ± 35 | 8.547 ± 0.2 | 1.043 ± 0.016 | 20.13 ± 1.4 | 81.13 ± 11 | 91.99 ± 8.3 | 60.33 ± 15 | 8.644 ± 1.1 | 50.26 ± 2.4 | 35.17 ± 3.9 | 7.938 ± 0.52 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | +13.31 ± 1.3 | +5.655e+05 ± 7.9e+04 | +34.47 ± 17 | +3.214 ± 0.45 | +0.1713 ± 0.018 | +5.039 ± 0.2 | +26.09 ± 7.6 | +29.43 ± 6 | -4.723 ± 6.2 | -1.425 ± 1.7 | +19.78 ± 1.1 | +7.72 ± 1.6 | +1.19 ± 0.21 |
| hpcc | +0.6574 ± 0.48 | +0 ± 0 | +23.97 ± 3.1 | +0.8333 ± 0.14 | +0.0669 ± 0.0085 | +1.888 ± 0.22 | +5.761 ± 2.3 | +5.072 ± 1.3 | +3.881 ± 2.1 | +0.6394 ± 1.6 | +4.46 ± 0.89 | +3.114 ± 0.45 | +0.9147 ± 0.27 |
| oscar | +0.3197 ± 0.42 | +0 ± 0 | -0.2553 ± 21 | +0.575 ± 0.46 | +0.01085 ± 0.022 | +0.6225 ± 1.2 | +5.373 ± 5.8 | +36.96 ± 32 | -3.293 ± 11 | +2.107 ± 1.3 | -0.4626 ± 2.9 | -1.804 ± 3.2 | +1.576 ± 0.6 |

## trm-strong512: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)

| algorithm | <1 MiB | 1-4 MiB | 4-16 MiB | 16-64 MiB | >=64 MiB | all |
|---|---|---|---|---|---|---|
| dcqcn | 0.8607 (32.0) | 1.55 (34.9) | 4.901 (15.7) | 13.76 (16.9) | 51.39 (28.7) | 11.72 (28.9) |
| hpcc | 1.109 (41.2) | 1.641 (36.9) | 4.086 (13.1) | 12.06 (16.2) | 34.73 (19.4) | 9.389 (31.0) |
| oscar | 1.14 (42.4) | 1.806 (40.2) | 3.689 (11.8) | 12.17 (17.9) | 33.38 (18.6) | 9.111 (32.6) |
| pronoia | 0.9625 (35.8) | 1.595 (36.1) | 3.7 (11.9) | 10.8 (14.5) | 31.9 (17.8) | 8.542 (29.5) |

## trm-strong512: queue length of all switch ports, weighted by time, KB

| algorithm | empty | P50 | P90 | P99 | P99.9 | P99.99 |
|---|---|---|---|---|---|---|
| dcqcn | 91.3% | 0 | 0 | 1995 | 5623 | 8318 |
| hpcc | 92.5% | 0 | 0 | 8.414 | 67.61 | 335 |
| oscar | 89.4% | 0 | 0.1202 | 190.5 | 226.5 | 421.7 |
| pronoia | 88.9% | 0 | 0.1202 | 136.5 | 204.2 | 312.6 |

