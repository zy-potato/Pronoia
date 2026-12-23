# train-weak-256: WEAK scaling, DeepSeek-V3 and Llama 3 on 256 GPUs, 1 sequence per GPU, 4 threads a run

Mean ± 95% interval over the runs, measured values. “–”: not reached in any run (convergence, recovery) or not measured.

## trd256

| algorithm | runs | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct TP AllGather mean_ms | cct TP ReduceScatter mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | 5 | 3.984 ± 0.4 | 0 ± 0 | 198.1 ± 20 | 0.7953 ± 0.096 | 0.09029 ± 0.0024 | 1.783 ± 0.16 | 22.97 ± 2.7 | 25.6 ± 6.3 | 15.2 ± 1.5 | 11.22 ± 1.3 | 0.3556 ± 0 | 0.3535 ± 0 |
| hpcc | 5 | 0.8143 ± 0.016 | 0 ± 0 | 201 ± 5.1 | 0.7152 ± 0.12 | 0.08846 ± 0.003 | 1.711 ± 0.2 | 23.53 ± 0.6 | 26.64 ± 1.6 | 14.52 ± 1.9 | 10.61 ± 1.7 | 0.3544 ± 0 | 0.3535 ± 0 |
| oscar | 5 | 0.8432 ± 0.007 | 0 ± 0 | 208.2 ± 17 | 0.4926 ± 0.17 | 0.08536 ± 0.00025 | 1.677 ± 0.094 | 22.65 ± 1.3 | 70.91 ± 41 | 13.98 ± 0.76 | 10.54 ± 0.94 | 0.3536 ± 0 | 0.3538 ± 0 |
| pronoia | 5 | 0.7029 ± 0.2 | 0 ± 0 | 184 ± 0.37 | 0.628 ± 0.059 | 0.08464 ± 0.0031 | 1.56 ± 0.2 | 21.59 ± 0.25 | 22.58 ± 0.97 | 12.99 ± 2 | 9.407 ± 1.7 | 0.3558 ± 0 | 0.3548 ± 0 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct TP AllGather mean_ms | cct TP ReduceScatter mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | +3.281 ± 0.21 | +0 ± 0 | +14.17 ± 20 | +0.1672 ± 0.066 | +0.005644 ± 0.0011 | +0.2227 ± 0.1 | +1.374 ± 2.7 | +3.028 ± 6.6 | +2.208 ± 1 | +1.813 ± 0.85 | -0.0001181 ± 0 | -0.001384 ± 0 |
| hpcc | +0.1114 ± 0.21 | +0 ± 0 | +17.08 ± 5.1 | +0.08712 ± 0.074 | +0.003821 ± 0.00073 | +0.1507 ± 0.038 | +1.94 ± 0.45 | +4.065 ± 2 | +1.534 ± 0.33 | +1.201 ± 0.36 | -0.001413 ± 0 | -0.001362 ± 0 |
| oscar | +0.1402 ± 0.2 | +0 ± 0 | +24.26 ± 17 | -0.1355 ± 0.13 | +0.0007181 ± 0.0032 | +0.1166 ± 0.21 | +1.06 ± 1.3 | +48.33 ± 41 | +0.9948 ± 2 | +1.13 ± 1.8 | -0.002197 ± 0 | -0.001009 ± 0 |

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

## trd256: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)

| algorithm | 1-4 MiB | 4-16 MiB | all |
|---|---|---|---|
| dcqcn | 0.07457 (8.2) | 5.965 (34.4) | 0.7973 (10.1) |
| hpcc | 0.07211 (8.1) | 5.695 (32.3) | 0.7246 (8.6) |
| oscar | 0.06984 (8.5) | 5.065 (29.6) | 0.4891 (9.6) |
| pronoia | 0.07722 (8.3) | 5.18 (28.7) | 0.6481 (10.0) |

## trd256: queue length of all switch ports, weighted by time, KB

| algorithm | empty | P50 | P90 | P99 | P99.9 | P99.99 |
|---|---|---|---|---|---|---|
| dcqcn | 95.0% | 0 | 0 | 89.13 | 1972 | 2630 |
| hpcc | 98.0% | 0 | 0 | 0.1841 | 8.61 | 331.1 |
| oscar | 96.0% | 0 | 0 | 8.511 | 216.3 | 421.7 |
| pronoia | 93.8% | 0 | 0 | 67.61 | 105.9 | 309 |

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

