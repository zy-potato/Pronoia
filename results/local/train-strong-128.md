# train-strong-128: STRONG scaling, 128 GPUs, 4 sequences per GPU

Mean ± 95% interval over the runs, measured values. “–”: not reached in any run (convergence, recovery) or not measured.

## trd-strong128

| algorithm | runs | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct TP AllGather mean_ms | cct TP ReduceScatter mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | 1 | 4.154 (1 run) | 0 (1 run) | 295.7 (1 run) | 1.018 (1 run) | 0.2195 (1 run) | 3.303 (1 run) | 21.24 (1 run) | 21.59 (1 run) | 12.73 (1 run) | 9.503 (1 run) | 1.349 (1 run) | 1.349 (1 run) |
| hpcc | 1 | 0.8601 (1 run) | 0 (1 run) | 298.2 (1 run) | 0.9267 (1 run) | 0.2214 (1 run) | 3.289 (1 run) | 22.33 (1 run) | 22.65 (1 run) | 12.64 (1 run) | 9.269 (1 run) | 1.373 (1 run) | 1.373 (1 run) |
| oscar | 1 | 0.8462 (1 run) | 0 (1 run) | 298.1 (1 run) | 0.7675 (1 run) | 0.2212 (1 run) | 3.38 (1 run) | 27.15 (1 run) | 27.9 (1 run) | 13.46 (1 run) | 9.473 (1 run) | 1.359 (1 run) | 1.359 (1 run) |
| pronoia | 1 | 0.6152 (1 run) | 0 (1 run) | 294.1 (1 run) | 0.7914 (1 run) | 0.216 (1 run) | 3.083 (1 run) | 20.41 (1 run) | 20.41 (1 run) | 11.57 (1 run) | 8.392 (1 run) | 1.36 (1 run) | 1.36 (1 run) |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct TP AllGather mean_ms | cct TP ReduceScatter mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | +3.539 (1 run) | +0 (1 run) | +1.522 (1 run) | +0.2269 (1 run) | +0.003516 (1 run) | +0.2191 (1 run) | +0.838 (1 run) | +1.179 (1 run) | +1.164 (1 run) | +1.112 (1 run) | -0.01073 (1 run) | -0.01046 (1 run) |
| hpcc | +0.2449 (1 run) | +0 (1 run) | +4.023 (1 run) | +0.1353 (1 run) | +0.005454 (1 run) | +0.2057 (1 run) | +1.926 (1 run) | +2.24 (1 run) | +1.076 (1 run) | +0.8771 (1 run) | +0.01283 (1 run) | +0.0131 (1 run) |
| oscar | +0.231 (1 run) | +0 (1 run) | +3.999 (1 run) | -0.02392 (1 run) | +0.005239 (1 run) | +0.2966 (1 run) | +6.74 (1 run) | +7.489 (1 run) | +1.89 (1 run) | +1.081 (1 run) | -0.0007614 (1 run) | -0.0004326 (1 run) |

## trm-strong128

| algorithm | runs | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | 1 | 12.37 (1 run) | 7.085e+05 (1 run) | 576.5 (1 run) | 37.49 (1 run) | 8.74 (1 run) | 30.13 (1 run) | 60.3 (1 run) | 64.03 (1 run) | 24.06 (1 run) | 6.58 (1 run) | 48.49 (1 run) | 11.24 (1 run) | 34.38 (1 run) |
| hpcc | 1 | 1.395 (1 run) | 0 (1 run) | 580.9 (1 run) | 33.52 (1 run) | 8.417 (1 run) | 30.59 (1 run) | 67.17 (1 run) | 71.62 (1 run) | 40.72 (1 run) | 10.78 (1 run) | 49.68 (1 run) | 8.548 (1 run) | 34.76 (1 run) |
| oscar | 1 | 0.9455 (1 run) | 0 (1 run) | 570.6 (1 run) | 34.67 (1 run) | 8.115 (1 run) | 27.77 (1 run) | 63.81 (1 run) | 74.64 (1 run) | 48.51 (1 run) | 13.42 (1 run) | 43.84 (1 run) | 7.651 (1 run) | 31.03 (1 run) |
| pronoia | 1 | 0.5517 (1 run) | 0 (1 run) | 556.4 (1 run) | 31.04 (1 run) | 8.079 (1 run) | 28.22 (1 run) | 62.03 (1 run) | 71.23 (1 run) | 36.95 (1 run) | 9.733 (1 run) | 47.93 (1 run) | 7.832 (1 run) | 30.13 (1 run) |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | +11.82 (1 run) | +7.085e+05 (1 run) | +20.09 (1 run) | +6.443 (1 run) | +0.6605 (1 run) | +1.91 (1 run) | -1.731 (1 run) | -7.197 (1 run) | -12.89 (1 run) | -3.153 (1 run) | +0.5559 (1 run) | +3.408 (1 run) | +4.249 (1 run) |
| hpcc | +0.8435 (1 run) | +0 (1 run) | +24.47 (1 run) | +2.476 (1 run) | +0.3383 (1 run) | +2.367 (1 run) | +5.141 (1 run) | +0.3871 (1 run) | +3.775 (1 run) | +1.046 (1 run) | +1.743 (1 run) | +0.7156 (1 run) | +4.631 (1 run) |
| oscar | +0.3938 (1 run) | +0 (1 run) | +14.16 (1 run) | +3.628 (1 run) | +0.03626 (1 run) | -0.4532 (1 run) | +1.782 (1 run) | +3.408 (1 run) | +11.56 (1 run) | +3.684 (1 run) | -4.096 (1 run) | -0.1808 (1 run) | +0.8981 (1 run) |

## trd-strong128: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)

| algorithm | 1-4 MiB | 4-16 MiB | 16-64 MiB | all |
|---|---|---|---|---|
| dcqcn | 1.409 (25.1) | 0.239 (8.1) | 7.239 (15.9) | 1.018 (8.1) |
| hpcc | 1.408 (25.1) | 0.2606 (8.2) | 7.417 (16.3) | 0.9267 (8.2) |
| oscar | 1.029 (18.3) | 0.2358 (8.1) | 8.888 (19.6) | 0.7675 (8.3) |
| pronoia | 1.31 (23.3) | 0.2434 (8.3) | 6.648 (14.6) | 0.7914 (8.6) |

## trd-strong128: queue length of all switch ports, weighted by time, KB

| algorithm | empty | P50 | P90 | P99 | P99.9 | P99.99 |
|---|---|---|---|---|---|---|
| dcqcn | 96.2% | 0 | 0 | 124.5 | 1928 | 2661 |
| hpcc | 98.4% | 0 | 0 | 0.1841 | 4.315 | 147.9 |
| oscar | 96.9% | 0 | 0 | 8.511 | 213.8 | 338.8 |
| pronoia | 96.0% | 0 | 0 | 59.57 | 100 | 234.4 |

## trm-strong128: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)

| algorithm | 1-4 MiB | 4-16 MiB | 16-64 MiB | >=64 MiB | all |
|---|---|---|---|---|---|
| dcqcn | 3.177 (38.0) | 2.541 (15.6) | 18.31 (15.0) | 48.7 (14.3) | 37.49 (16.2) |
| hpcc | 4.005 (48.8) | 5.536 (34.8) | 17.38 (14.2) | 40.44 (13.8) | 33.52 (27.0) |
| oscar | 4.005 (46.7) | 7.958 (48.8) | 14.58 (11.9) | 41.35 (15.8) | 34.67 (33.4) |
| pronoia | 4.146 (50.8) | 4.313 (26.4) | 15.49 (12.7) | 37.69 (12.2) | 31.04 (25.4) |

## trm-strong128: queue length of all switch ports, weighted by time, KB

| algorithm | empty | P50 | P90 | P99 | P99.9 | P99.99 |
|---|---|---|---|---|---|---|
| dcqcn | 85.8% | 0 | 4.169 | 2570 | 5559 | 7762 |
| hpcc | 87.4% | 0 | 0.1841 | 8.61 | 16.98 | 190.5 |
| oscar | 84.6% | 0 | 4.217 | 173.8 | 223.9 | 269.2 |
| pronoia | 84.4% | 0 | 4.217 | 164.1 | 206.5 | 229.1 |

