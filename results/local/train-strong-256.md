# train-strong-256: STRONG scaling, 256 GPUs, 2 sequences per GPU, 4 threads a run

Mean ± 95% interval over the runs, measured values. “–”: not reached in any run (convergence, recovery) or not measured.

## trd-strong256

| algorithm | runs | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct TP AllGather mean_ms | cct TP ReduceScatter mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | 5 | 4.108 ± 0.32 | 0 ± 0 | 229.6 ± 19 | 0.7926 ± 0.088 | 0.1285 ± 0.0027 | 2.088 ± 0.16 | 23.11 ± 2.7 | 25.91 ± 6 | 15.27 ± 1.5 | 11.29 ± 1.4 | 0.6889 ± 0 | 0.6887 ± 0 |
| hpcc | 5 | 0.8458 ± 0.0052 | 0 ± 0 | 232.2 ± 4 | 0.6956 ± 0.11 | 0.126 ± 0.0029 | 2.009 ± 0.19 | 23.58 ± 0.75 | 27.25 ± 2.5 | 14.53 ± 1.8 | 10.59 ± 1.6 | 0.6907 ± 0 | 0.6906 ± 0 |
| oscar | 5 | 0.8452 ± 0.0071 | 0 ± 0 | 238.7 ± 16 | 0.4904 ± 0.17 | 0.1233 ± 0.00065 | 1.967 ± 0.099 | 22.69 ± 2.1 | 67.49 ± 40 | 13.96 ± 0.79 | 10.43 ± 1 | 0.6889 ± 0 | 0.6887 ± 0 |
| pronoia | 5 | 0.5203 ± 0.0091 | 0 ± 0 | 215.5 ± 0.38 | 0.6291 ± 0.064 | 0.1227 ± 0.0031 | 1.856 ± 0.2 | 21.57 ± 0.25 | 22.57 ± 0.98 | 12.97 ± 2 | 9.405 ± 1.7 | 0.6889 ± 0 | 0.6887 ± 0 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct TP AllGather mean_ms | cct TP ReduceScatter mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | +3.587 ± 0.33 | +0 ± 0 | +14.03 ± 19 | +0.1636 ± 0.055 | +0.005837 ± 0.0012 | +0.2321 ± 0.11 | +1.544 ± 2.7 | +3.332 ± 6.4 | +2.295 ± 1 | +1.883 ± 0.99 | +0 ± 0 | +0 ± 0 |
| hpcc | +0.3255 ± 0.0094 | +0 ± 0 | +16.64 ± 4.1 | +0.06648 ± 0.059 | +0.003319 ± 0.00062 | +0.1539 ± 0.037 | +2.016 ± 0.73 | +4.679 ± 2.7 | +1.56 ± 0.35 | +1.181 ± 0.32 | +0.001769 ± 0 | +0.001859 ± 0 |
| oscar | +0.3248 ± 0.0086 | +0 ± 0 | +23.21 ± 16 | -0.1387 ± 0.13 | +0.000641 ± 0.0036 | +0.1117 ± 0.22 | +1.128 ± 2.1 | +44.92 ± 40 | +0.9812 ± 2 | +1.029 ± 1.9 | +0 ± 0 | +0 ± 0 |

## trm-strong256

| algorithm | runs | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | 5 | 14.01 ± 2.2 | 5.851e+05 ± 1.1e+05 | 380.1 ± 12 | 19.93 ± 1.6 | 3.179 ± 0.058 | 32.05 ± 1.5 | 95.81 ± 12 | 112.5 ± 17 | 60.01 ± 2 | 6.55 ± 0.43 | 50.36 ± 1.4 | 42.27 ± 2.7 | 17.64 ± 1.4 |
| hpcc | 5 | 1.513 ± 0.23 | 0 ± 0 | 352.8 ± 21 | 16.52 ± 0.49 | 2.952 ± 0.024 | 26.98 ± 1.3 | 74.47 ± 7.4 | 81.28 ± 8.2 | 57.91 ± 7.8 | 8.829 ± 1.8 | 42.59 ± 2.1 | 30.04 ± 2.9 | 16.84 ± 0.64 |
| oscar | 5 | 1.135 ± 0.28 | 0 ± 0 | 338 ± 11 | 16.7 ± 0.38 | 2.862 ± 0.017 | 25.83 ± 0.91 | 73.29 ± 3.5 | 94.6 ± 16 | 54.96 ± 5.5 | 10.3 ± 0.97 | 44.03 ± 1.4 | 23.55 ± 3.3 | 17.01 ± 0.96 |
| pronoia | 5 | 0.6674 ± 0.11 | 0 ± 0 | 333.1 ± 18 | 14.9 ± 0.36 | 2.806 ± 0.024 | 24.46 ± 1.1 | 67.93 ± 8.8 | 76.16 ± 7.7 | 53.77 ± 8.9 | 8.485 ± 1 | 39.25 ± 1.8 | 26.88 ± 3.1 | 15.02 ± 0.86 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | +13.34 ± 2.2 | +5.851e+05 ± 1.1e+05 | +47.02 ± 14 | +5.03 ± 1.3 | +0.373 ± 0.05 | +7.591 ± 0.89 | +27.88 ± 14 | +36.31 ± 19 | +6.235 ± 10 | -1.935 ± 1 | +11.11 ± 1.7 | +15.39 ± 2.1 | +2.613 ± 1.1 |
| hpcc | +0.8451 ± 0.2 | +0 ± 0 | +19.74 ± 7.4 | +1.616 ± 0.24 | +0.1455 ± 0.014 | +2.515 ± 0.43 | +6.541 ± 2.5 | +5.129 ± 2.6 | +4.133 ± 3.3 | +0.3442 ± 1.7 | +3.337 ± 1.3 | +3.159 ± 0.63 | +1.816 ± 0.47 |
| oscar | +0.4673 ± 0.25 | +0 ± 0 | +4.896 ± 13 | +1.8 ± 0.3 | +0.0556 ± 0.019 | +1.364 ± 0.56 | +5.361 ± 7.6 | +18.44 ± 15 | +1.187 ± 4.8 | +1.82 ± 0.91 | +4.779 ± 1.3 | -3.325 ± 2 | +1.983 ± 0.35 |

## trd-strong256: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)

| algorithm | 1-4 MiB | 4-16 MiB | all |
|---|---|---|---|
| dcqcn | 1.642 (40.6) | 0.6533 (8.0) | 0.7933 (8.0) |
| hpcc | 1.493 (35.7) | 0.5285 (8.2) | 0.7129 (8.2) |
| oscar | 1.265 (29.3) | 0.3955 (8.0) | 0.4878 (8.0) |
| pronoia | 1.267 (31.2) | 0.5282 (8.0) | 0.6486 (8.0) |

## trd-strong256: queue length of all switch ports, weighted by time, KB

| algorithm | empty | P50 | P90 | P99 | P99.9 | P99.99 |
|---|---|---|---|---|---|---|
| dcqcn | 95.7% | 0 | 0 | 71.61 | 1905 | 2570 |
| hpcc | 98.3% | 0 | 0 | 0.1841 | 8.414 | 323.6 |
| oscar | 96.5% | 0 | 0 | 8.511 | 216.3 | 421.7 |
| pronoia | 94.7% | 0 | 0 | 59.57 | 104.7 | 305.5 |

## trm-strong256: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)

| algorithm | 1-4 MiB | 16-64 MiB | >=64 MiB | all |
|---|---|---|---|---|
| dcqcn | 1.874 (29.8) | 17.55 (15.4) | 44.73 (21.8) | 19.98 (23.0) |
| hpcc | 2.451 (40.1) | 15.64 (13.5) | 32.41 (15.3) | 16.54 (28.6) |
| oscar | 2.955 (45.7) | 17.59 (14.9) | 36.52 (11.5) | 16.69 (35.1) |
| pronoia | 2.547 (38.3) | 13.93 (12.1) | 29.72 (13.7) | 14.86 (28.8) |

## trm-strong256: queue length of all switch ports, weighted by time, KB

| algorithm | empty | P50 | P90 | P99 | P99.9 | P99.99 |
|---|---|---|---|---|---|---|
| dcqcn | 87.6% | 0 | 0.1202 | 2570 | 5689 | 8318 |
| hpcc | 88.4% | 0 | 0.1841 | 8.61 | 38.9 | 281.8 |
| oscar | 85.0% | 0 | 4.169 | 192.8 | 221.3 | 346.7 |
| pronoia | 84.4% | 0 | 4.217 | 156.7 | 201.8 | 275.4 |

