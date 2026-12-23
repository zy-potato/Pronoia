# train-strong-256: STRONG scaling, 256 GPUs, 2 sequences per GPU, 4 threads a run

Mean ± 95% interval over the runs, measured values. “–”: not reached in any run (convergence, recovery) or not measured.

## trd-strong256

| algorithm | runs | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct TP AllGather mean_ms | cct TP ReduceScatter mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | 1 | 3.816 (1 run) | 0 (1 run) | 234.1 (1 run) | 0.7747 (1 run) | 0.1285 (1 run) | 2.079 (1 run) | 23.56 (1 run) | 27.03 (1 run) | 15.17 (1 run) | 11.24 (1 run) | 0.6889 (1 run) | 0.6887 (1 run) |
| hpcc | 1 | 0.8432 (1 run) | 0 (1 run) | 233.2 (1 run) | 0.7147 (1 run) | 0.1261 (1 run) | 1.949 (1 run) | 24.07 (1 run) | 26.72 (1 run) | 13.96 (1 run) | 10.08 (1 run) | 0.6907 (1 run) | 0.6906 (1 run) |
| oscar | 1 | 0.8439 (1 run) | 0 (1 run) | 240.8 (1 run) | 0.4344 (1 run) | 0.1229 (1 run) | 1.936 (1 run) | 22.12 (1 run) | 46.47 (1 run) | 13.7 (1 run) | 10.14 (1 run) | 0.6889 (1 run) | 0.6887 (1 run) |
| pronoia | 1 | 0.5308 (1 run) | 0 (1 run) | 215.3 (1 run) | 0.6684 (1 run) | 0.1225 (1 run) | 1.756 (1 run) | 21.33 (1 run) | 21.81 (1 run) | 12.03 (1 run) | 8.555 (1 run) | 0.6889 (1 run) | 0.6887 (1 run) |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct TP AllGather mean_ms | cct TP ReduceScatter mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | +3.285 (1 run) | +0 (1 run) | +18.77 (1 run) | +0.1062 (1 run) | +0.005986 (1 run) | +0.3235 (1 run) | +2.23 (1 run) | +5.215 (1 run) | +3.135 (1 run) | +2.688 (1 run) | +0 (1 run) | +0 (1 run) |
| hpcc | +0.3123 (1 run) | +0 (1 run) | +17.83 (1 run) | +0.04623 (1 run) | +0.003553 (1 run) | +0.1935 (1 run) | +2.737 (1 run) | +4.906 (1 run) | +1.925 (1 run) | +1.529 (1 run) | +0.001769 (1 run) | +0.001859 (1 run) |
| oscar | +0.3131 (1 run) | +0 (1 run) | +25.48 (1 run) | -0.234 (1 run) | +0.0004281 (1 run) | +0.1805 (1 run) | +0.7875 (1 run) | +24.66 (1 run) | +1.667 (1 run) | +1.583 (1 run) | +0 (1 run) | +0 (1 run) |

## trm-strong256

| algorithm | runs | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | 1 | 13.41 (1 run) | 6.238e+05 (1 run) | 394.8 (1 run) | 20.55 (1 run) | 3.178 (1 run) | 32.77 (1 run) | 92.45 (1 run) | 104.5 (1 run) | 60.99 (1 run) | 6.467 (1 run) | 50.73 (1 run) | 43.27 (1 run) | 18.43 (1 run) |
| hpcc | 1 | 1.49 (1 run) | 0 (1 run) | 363.6 (1 run) | 16.77 (1 run) | 2.952 (1 run) | 27.01 (1 run) | 75.61 (1 run) | 83.04 (1 run) | 60.46 (1 run) | 9.685 (1 run) | 41.93 (1 run) | 29.37 (1 run) | 17.37 (1 run) |
| oscar | 1 | 1.108 (1 run) | 0 (1 run) | 346.6 (1 run) | 16.43 (1 run) | 2.841 (1 run) | 25.72 (1 run) | 76.19 (1 run) | 89.23 (1 run) | 59.26 (1 run) | 10.86 (1 run) | 42.33 (1 run) | 24.07 (1 run) | 17.07 (1 run) |
| pronoia | 1 | 0.7949 (1 run) | 0 (1 run) | 339.8 (1 run) | 14.85 (1 run) | 2.803 (1 run) | 24.06 (1 run) | 69.89 (1 run) | 79.27 (1 run) | 55.7 (1 run) | 9.491 (1 run) | 37.89 (1 run) | 25.75 (1 run) | 15.24 (1 run) |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | +12.61 (1 run) | +6.238e+05 (1 run) | +55.05 (1 run) | +5.698 (1 run) | +0.3751 (1 run) | +8.71 (1 run) | +22.56 (1 run) | +25.26 (1 run) | +5.293 (1 run) | -3.024 (1 run) | +12.85 (1 run) | +17.52 (1 run) | +3.184 (1 run) |
| hpcc | +0.6952 (1 run) | +0 (1 run) | +23.83 (1 run) | +1.919 (1 run) | +0.149 (1 run) | +2.949 (1 run) | +5.717 (1 run) | +3.765 (1 run) | +4.758 (1 run) | +0.1943 (1 run) | +4.04 (1 run) | +3.623 (1 run) | +2.125 (1 run) |
| oscar | +0.3136 (1 run) | +0 (1 run) | +6.847 (1 run) | +1.579 (1 run) | +0.03817 (1 run) | +1.655 (1 run) | +6.295 (1 run) | +9.951 (1 run) | +3.555 (1 run) | +1.367 (1 run) | +4.443 (1 run) | -1.678 (1 run) | +1.826 (1 run) |

## trd-strong256: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)

| algorithm | 1-4 MiB | 4-16 MiB | all |
|---|---|---|---|
| dcqcn | 1.636 (37.7) | 0.6324 (8.0) | 0.7747 (8.0) |
| hpcc | 1.349 (31.8) | 0.5097 (8.2) | 0.7147 (8.2) |
| oscar | 1.395 (32.4) | 0.352 (8.0) | 0.4344 (8.0) |
| pronoia | 1.006 (22.8) | 0.5639 (8.0) | 0.6684 (8.0) |

## trd-strong256: queue length of all switch ports, weighted by time, KB

| algorithm | empty | P50 | P90 | P99 | P99.9 | P99.99 |
|---|---|---|---|---|---|---|
| dcqcn | 95.8% | 0 | 0 | 67.61 | 1862 | 2570 |
| hpcc | 98.2% | 0 | 0 | 0.1841 | 8.414 | 319.9 |
| oscar | 96.6% | 0 | 0 | 8.511 | 216.3 | 421.7 |
| pronoia | 94.6% | 0 | 0 | 59.57 | 105.9 | 302 |

## trm-strong256: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)

| algorithm | 1-4 MiB | 16-64 MiB | >=64 MiB | all |
|---|---|---|---|---|
| dcqcn | 1.926 (31.5) | 17.8 (15.6) | 46.05 (23.4) | 20.55 (24.3) |
| hpcc | 2.634 (45.4) | 16.37 (14.0) | 33.15 (15.3) | 16.77 (31.6) |
| oscar | 3.298 (48.8) | 16.7 (14.2) | 35.61 (11.3) | 16.43 (38.0) |
| pronoia | 2.808 (43.7) | 14.17 (12.3) | 30.13 (13.4) | 14.85 (32.7) |

## trm-strong256: queue length of all switch ports, weighted by time, KB

| algorithm | empty | P50 | P90 | P99 | P99.9 | P99.99 |
|---|---|---|---|---|---|---|
| dcqcn | 88.1% | 0 | 0.1202 | 2541 | 5623 | 8318 |
| hpcc | 88.7% | 0 | 0.1841 | 8.61 | 34.67 | 281.8 |
| oscar | 85.6% | 0 | 4.169 | 192.8 | 221.3 | 363.1 |
| pronoia | 84.7% | 0 | 4.217 | 156.7 | 201.8 | 278.6 |

