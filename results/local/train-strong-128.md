# train-strong-128: STRONG scaling, 128 GPUs, 4 sequences per GPU

Mean ± 95% interval over the runs, measured values. “–”: not reached in any run (convergence, recovery) or not measured.

## trd-strong128

| algorithm | runs | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct TP AllGather mean_ms | cct TP ReduceScatter mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | 5 | 4.114 ± 0.1 | 33.2 ± 92 | 293.1 ± 5.6 | 0.8897 ± 0.23 | 0.2174 ± 0.0029 | 3.17 ± 0.28 | 19.93 ± 3.5 | 21.34 ± 1.3 | 12.02 ± 1.4 | 8.888 ± 1.5 | 1.349 ± 0 | 1.349 ± 0 |
| hpcc | 5 | 0.7698 ± 0.24 | 0 ± 0 | 295.1 ± 7 | 0.7718 ± 0.25 | 0.2194 ± 0.002 | 3.124 ± 0.25 | 20.61 ± 3.9 | 21.36 ± 4.4 | 11.77 ± 1.3 | 8.487 ± 1.3 | 1.373 ± 0 | 1.373 ± 0 |
| oscar | 5 | 0.7618 ± 0.23 | 0 ± 0 | 294.6 ± 6.1 | 0.5954 ± 0.16 | 0.216 ± 0.0039 | 3.057 ± 0.3 | 25.43 ± 4.4 | 29.18 ± 6.7 | 11.67 ± 1.5 | 8.029 ± 1.5 | 1.359 ± 0 | 1.359 ± 0 |
| pronoia | 5 | 0.7447 ± 0.3 | 0 ± 0 | 291.5 ± 6.7 | 0.6897 ± 0.24 | 0.2144 ± 0.0017 | 2.94 ± 0.26 | 18.92 ± 3.7 | 19.12 ± 3.8 | 10.79 ± 1.3 | 7.727 ± 1.3 | 1.36 ± 0 | 1.36 ± 0 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct TP AllGather mean_ms | cct TP ReduceScatter mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | +3.369 ± 0.35 | +33.2 ± 92 | +1.607 ± 1.1 | +0.2 ± 0.05 | +0.003022 ± 0.0013 | +0.2304 ± 0.093 | +1.015 ± 0.29 | +2.225 ± 2.6 | +1.227 ± 0.44 | +1.161 ± 0.5 | -0.01073 ± 0 | -0.01046 ± 0 |
| hpcc | +0.02516 ± 0.25 | +0 ± 0 | +3.552 ± 0.55 | +0.08212 ± 0.043 | +0.005051 ± 0.00053 | +0.1843 ± 0.027 | +1.692 ± 0.25 | +2.24 ± 0.61 | +0.9784 ± 0.13 | +0.7608 ± 0.14 | +0.01283 ± 0 | +0.0131 ± 0 |
| oscar | +0.0171 ± 0.25 | +0 ± 0 | +3.046 ± 2.8 | -0.09428 ± 0.15 | +0.001638 ± 0.0026 | +0.1174 ± 0.17 | +6.513 ± 1.8 | +10.07 ± 5 | +0.8761 ± 0.9 | +0.3025 ± 0.8 | -0.0007614 ± 0 | -0.0004326 ± 0 |

## trm-strong128

| algorithm | runs | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | 5 | 12.63 ± 1.5 | 7.464e+05 ± 1.2e+05 | 572 ± 7.8 | 38.08 ± 1.1 | 8.735 ± 0.069 | 29.99 ± 0.62 | 64.79 ± 4.2 | 72.82 ± 6.9 | 24.09 ± 4.3 | 5.437 ± 1.7 | 49.2 ± 0.76 | 11.32 ± 0.14 | 33.27 ± 1.5 |
| hpcc | 5 | 1.122 ± 0.23 | 0 ± 0 | 572 ± 9.8 | 34.31 ± 1.2 | 8.36 ± 0.076 | 28.37 ± 2.1 | 64.19 ± 7.9 | 70.65 ± 12 | 35.8 ± 7 | 7.395 ± 3.1 | 45.84 ± 3.3 | 8.718 ± 0.61 | 32.25 ± 2.4 |
| oscar | 5 | 0.7861 ± 0.13 | 0 ± 0 | 563.3 ± 7 | 32.93 ± 2.3 | 7.953 ± 0.12 | 26.17 ± 1.3 | 60.66 ± 2.2 | 67.3 ± 7.6 | 40 ± 6.6 | 8.291 ± 3.6 | 41.86 ± 1.9 | 7.256 ± 0.45 | 29.9 ± 1.4 |
| pronoia | 5 | 0.5226 ± 0.04 | 0 ± 0 | 550.8 ± 5.2 | 31.71 ± 0.95 | 7.972 ± 0.1 | 26.35 ± 1.6 | 58.98 ± 5.3 | 67.15 ± 6 | 31.47 ± 7 | 5.959 ± 3.6 | 43.66 ± 4 | 7.808 ± 0.56 | 29.48 ± 1.4 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn | +12.11 ± 1.5 | +7.464e+05 ± 1.2e+05 | +21.17 ± 4.9 | +6.366 ± 1.7 | +0.7634 ± 0.15 | +3.649 ± 1.4 | +5.805 ± 6.2 | +5.668 ± 10 | -7.379 ± 4.6 | -0.5218 ± 2.4 | +5.542 ± 4.3 | +3.512 ± 0.62 | +3.793 ± 1.6 |
| hpcc | +0.5996 ± 0.2 | +0 ± 0 | +21.12 ± 4.8 | +2.597 ± 0.56 | +0.3883 ± 0.076 | +2.024 ± 0.99 | +5.21 ± 8.3 | +3.499 ± 7.8 | +4.329 ± 4.2 | +1.436 ± 1.4 | +2.174 ± 2.5 | +0.9099 ± 0.14 | +2.775 ± 1.6 |
| oscar | +0.2634 ± 0.11 | +0 ± 0 | +12.48 ± 2.7 | +1.211 ± 2.6 | -0.01871 ± 0.099 | -0.1763 ± 0.64 | +1.676 ± 4.4 | +0.1546 ± 8.2 | +8.526 ± 5.3 | +2.332 ± 2.3 | -1.8 ± 2.3 | -0.5515 ± 0.36 | +0.4216 ± 0.41 |

## trd-strong128: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)

| algorithm | 1-4 MiB | 4-16 MiB | 16-64 MiB | all |
|---|---|---|---|---|
| dcqcn | 1.286 (22.9) | 0.2353 (8.1) | 6.974 (15.4) | 0.9284 (8.1) |
| hpcc | 1.099 (19.6) | 0.2609 (8.2) | 6.919 (15.2) | 0.7434 (8.2) |
| oscar | 0.8228 (14.7) | 0.2346 (8.1) | 8.841 (19.5) | 0.5681 (8.2) |
| pronoia | 1.037 (18.5) | 0.2427 (8.2) | 6.328 (13.9) | 0.6553 (8.5) |

## trd-strong128: queue length of all switch ports, weighted by time, KB

| algorithm | empty | P50 | P90 | P99 | P99.9 | P99.99 |
|---|---|---|---|---|---|---|
| dcqcn | 96.4% | 0 | 0 | 112.2 | 1884 | 2600 |
| hpcc | 98.4% | 0 | 0 | 0.1841 | 4.217 | 130.3 |
| oscar | 96.8% | 0 | 0 | 8.511 | 213.8 | 305.5 |
| pronoia | 95.9% | 0 | 0 | 59.57 | 100 | 179.9 |

## trm-strong128: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)

| algorithm | 1-4 MiB | 4-16 MiB | 16-64 MiB | >=64 MiB | all |
|---|---|---|---|---|---|
| dcqcn | 2.253 (26.5) | 2.289 (14.0) | 17.8 (14.6) | 49.27 (14.0) | 38.04 (15.1) |
| hpcc | 3.164 (37.4) | 3.978 (24.5) | 15.86 (13.0) | 41.73 (13.8) | 34.26 (18.5) |
| oscar | 3 (35.7) | 5.239 (32.4) | 14.1 (11.5) | 40.2 (14.8) | 33 (21.0) |
| pronoia | 2.979 (35.9) | 2.629 (16.1) | 14.3 (11.7) | 38.69 (12.3) | 31.66 (15.1) |

## trm-strong128: queue length of all switch ports, weighted by time, KB

| algorithm | empty | P50 | P90 | P99 | P99.9 | P99.99 |
|---|---|---|---|---|---|---|
| dcqcn | 85.6% | 0 | 4.169 | 2600 | 5623 | 7852 |
| hpcc | 86.7% | 0 | 0.1841 | 8.61 | 16.98 | 171.8 |
| oscar | 84.4% | 0 | 4.217 | 167.9 | 221.3 | 260 |
| pronoia | 83.8% | 0 | 4.217 | 162.2 | 201.8 | 223.9 |

