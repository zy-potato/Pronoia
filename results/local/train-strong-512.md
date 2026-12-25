# train-strong-512: STRONG scaling, DeepSeek-V3, 512 GPUs, 1 sequence per GPU, four algorithms; only for `table`. SEED 1 of DCQCN, HPCC and OSCAR: cloud results, which hold iteration time, peak queue and PFC only

Mean ± 95% interval over the runs, measured values. “–”: not reached in any run (convergence, recovery) or not measured.

## trm-strong512

| algorithm | runs | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | 5 | 14.2 ± 1.4 | 5.655e+05 ± 7.9e+04 | 345.3 ± 24 | 11.89 ± 0.29 | 1.219 ± 0.0053 | 25.43 ± 1.4 | 108.3 ± 3.6 | 122.4 ± 8.9 | 58.2 ± 10 | 7.332 ± 1.5 | 70.61 ± 2.1 | 43.52 ± 4 | 9.148 ± 0.59 |
| hpcc | 5 | 1.549 ± 0.39 | 0 ± 0 | 334.8 ± 36 | 9.397 ± 0.2 | 1.112 ± 0.013 | 22.37 ± 1.5 | 89.48 ± 15 | 99.03 ± 11 | 67.81 ± 16 | 9.514 ± 1.3 | 55.38 ± 3.4 | 39.39 ± 3.7 | 8.842 ± 0.48 |
| oscar | 5 | 1.211 ± 0.32 | 0 ± 0 | 310.5 ± 34 | 9.048 ± 0.35 | 1.052 ± 0.0065 | 20.88 ± 0.48 | 88.43 ± 14 | 138.4 ± 39 | 60.73 ± 8.8 | 10.85 ± 1.8 | 49.62 ± 1.2 | 33.8 ± 2 | 9.535 ± 0.37 |
| pronoia | 5 | 0.8908 ± 0.16 | 0 ± 0 | 310.8 ± 35 | 8.547 ± 0.2 | 1.043 ± 0.016 | 20.13 ± 1.4 | 81.13 ± 11 | 91.99 ± 8.3 | 60.33 ± 15 | 8.644 ± 1.1 | 50.26 ± 2.4 | 35.17 ± 3.9 | 7.938 ± 0.52 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | +13.31 ± 1.3 | +5.655e+05 ± 7.9e+04 | +34.48 ± 17 | +3.34 ± 0.41 | +0.1745 ± 0.024 | +5.005 ± 0.27 | +25.17 ± 11 | +28.89 ± 8.6 | -5.766 ± 8.2 | -1.46 ± 2.5 | +19.98 ± 1.4 | +7.211 ± 1.1 | +1.249 ± 0.19 |
| hpcc | +0.6579 ± 0.48 | +0 ± 0 | +23.97 ± 3.1 | +0.8491 ± 0.19 | +0.06814 ± 0.011 | +1.948 ± 0.22 | +6.306 ± 2.5 | +5.516 ± 0.55 | +3.844 ± 3 | +0.7227 ± 2.3 | +4.752 ± 0.53 | +3.081 ± 0.65 | +0.9432 ± 0.38 |
| oscar | +0.3201 ± 0.42 | +0 ± 0 | -0.2614 ± 21 | +0.5004 ± 0.61 | +0.007577 ± 0.029 | +0.4627 ± 1.7 | +5.255 ± 8.6 | +44.93 ± 35 | -3.23 ± 17 | +2.062 ± 2 | -1.004 ± 3.7 | -2.501 ± 3.7 | +1.636 ± 0.85 |

## trm-strong512: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)

| algorithm | <1 MiB | 1-4 MiB | 4-16 MiB | 16-64 MiB | >=64 MiB | all |
|---|---|---|---|---|---|---|
| dcqcn | 0.8794 (32.7) | 1.606 (36.2) | 4.918 (15.8) | 13.89 (17.2) | 51.39 (28.7) | 11.87 (29.7) |
| hpcc | 1.136 (42.3) | 1.665 (37.6) | 4.087 (13.1) | 12.24 (16.1) | 36.21 (20.2) | 9.409 (31.7) |
| oscar | 1.183 (44.0) | 1.837 (41.0) | 3.702 (11.9) | 12.16 (17.7) | 34.78 (19.4) | 9.033 (33.5) |
| pronoia | 0.9625 (35.8) | 1.595 (36.1) | 3.7 (11.9) | 10.8 (14.5) | 31.9 (17.8) | 8.542 (29.5) |

## trm-strong512: queue length of all switch ports, weighted by time, KB

| algorithm | empty | P50 | P90 | P99 | P99.9 | P99.99 |
|---|---|---|---|---|---|---|
| dcqcn | 91.5% | 0 | 0 | 1972 | 5623 | 8318 |
| hpcc | 92.7% | 0 | 0 | 8.414 | 63.1 | 331.1 |
| oscar | 89.8% | 0 | 0.1202 | 188.4 | 226.5 | 421.7 |
| pronoia | 88.9% | 0 | 0.1202 | 136.5 | 204.2 | 312.6 |

