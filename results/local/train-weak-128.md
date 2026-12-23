# train-weak-128: WEAK scaling, DeepSeek-V3 and Llama 3 on 128 GPUs, 1 sequence per GPU, Pronoia

Mean ± 95% interval over the runs, measured values. “–”: not reached in any run (convergence, recovery) or not measured.

## trd

| algorithm | runs | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct TP AllGather mean_ms | cct TP ReduceScatter mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn (cloud) | 5 | 3.816 ± 0.14 | 9.4 ± 26 | 179.8 ± 9.9 | 0.831 ± 0.22 | 0.09358 ± 0.0024 | 2.58 ± 0.17 | 20.95 ± 1.7 | 22.36 ± 1.2 | – | – | – | – |
| hpcc (cloud) | 5 | 0.7467 ± 0.21 | 0 ± 0 | 181.4 ± 27 | 0.6913 ± 0.23 | 0.09106 ± 0.0018 | 2.358 ± 0.26 | 21.7 ± 4.2 | 22.82 ± 4.7 | – | – | – | – |
| oscar (cloud) | 5 | 0.7593 ± 0.23 | 0 ± 0 | 184.2 ± 23 | 0.5573 ± 0.13 | 0.08825 ± 0.0047 | 2.305 ± 0.35 | 25.61 ± 4.3 | 40.84 ± 14 | – | – | – | – |
| pronoia | 5 | 0.6656 ± 0.23 | 0 ± 0 | 169.3 ± 27 | 0.6254 ± 0.22 | 0.08771 ± 0.0015 | 2.17 ± 0.27 | 19.77 ± 4 | 20.5 ± 4.6 | 10.93 ± 1.3 | 7.928 ± 1.4 | 0.3558 ± 0 | 0.3548 ± 0 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct TP AllGather mean_ms | cct TP ReduceScatter mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn (cloud) | +3.151 ± 0.24 | +9.4 ± 26 | +10.54 ± 17 | +0.2056 ± 0.15 | +0.005871 ± 0.0012 | +0.4093 ± 0.16 | +1.179 ± 2.4 | +1.863 ± 3.6 | – | – | – | – |
| hpcc (cloud) | +0.08109 ± 0.23 | +0 ± 0 | +12.16 ± 2.3 | +0.06585 ± 0.041 | +0.003347 ± 0.00054 | +0.1876 ± 0.023 | +1.926 ± 0.23 | +2.326 ± 0.4 | – | – | – | – |
| oscar (cloud) | +0.09376 ± 0.23 | +0 ± 0 | +14.91 ± 15 | -0.0681 ± 0.21 | +0.0005432 ± 0.0037 | +0.1351 ± 0.23 | +5.838 ± 2.7 | +20.34 ± 12 | – | – | – | – |

## trm

| algorithm | runs | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn (cloud) | 5 | 13.08 ± 1 | 2.403e+05 ± 2.4e+04 | 230.7 ± 8.5 | 18.52 ± 1.1 | 2.64 ± 0.015 | 17.79 ± 0.64 | 76.84 ± 3.3 | 83.07 ± 7.4 | – | – | – | – | – |
| hpcc (cloud) | 5 | 1.124 ± 0.23 | 0 ± 0 | 203.3 ± 11 | 15.55 ± 0.76 | 2.46 ± 0.026 | 14.45 ± 0.65 | 48.68 ± 4.1 | 56.39 ± 11 | – | – | – | – | – |
| oscar (cloud) | 5 | 0.8275 ± 0.12 | 0 ± 0 | 196.7 ± 14 | 14.38 ± 0.53 | 2.366 ± 0.042 | 13.49 ± 0.67 | 51.57 ± 4.7 | 71.35 ± 3.1 | 36.39 ± 2.6 | 7.913 ± 1.3 | 21.4 ± 1.4 | 7.871 ± 0.44 | 9.047 ± 0.56 |
| pronoia | 5 | 0.6445 ± 0.074 | 0 ± 0 | 189.2 ± 13 | 14.11 ± 0.75 | 2.32 ± 0.01 | 13.02 ± 0.61 | 43.57 ± 4 | 51.08 ± 7.8 | 35.33 ± 4.1 | 5.772 ± 0.87 | 20.25 ± 1.2 | 9.558 ± 0.34 | 7.37 ± 0.34 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dcqcn (cloud) | +12.44 ± 0.98 | +2.403e+05 ± 2.4e+04 | +41.51 ± 8.4 | +4.407 ± 1.4 | +0.3191 ± 0.018 | +4.772 ± 0.8 | +33.27 ± 4 | +31.99 ± 12 | – | – | – | – | – |
| hpcc (cloud) | +0.4791 ± 0.29 | +0 ± 0 | +14.07 ± 3.6 | +1.443 ± 0.51 | +0.1397 ± 0.025 | +1.434 ± 0.24 | +5.104 ± 1.6 | +5.312 ± 3.6 | – | – | – | – | – |
| oscar (cloud) | +0.183 ± 0.19 | +0 ± 0 | +7.482 ± 2.9 | +0.2674 ± 0.98 | +0.04523 ± 0.037 | +0.4739 ± 0.63 | +7.994 ± 3.4 | +20.27 ± 8.8 | +1.067 ± 2.6 | +2.141 ± 1.5 | +1.15 ± 1.6 | -1.687 ± 0.45 | +1.677 ± 0.3 |

## trd: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)

| algorithm | 1-4 MiB | 4-16 MiB | 16-64 MiB | all |
|---|---|---|---|---|
| dcqcn (cloud) | 0.0579 (8.0) | 5.158 (27.0) | 8.175 (17.9) | 0.827 (9.1) |
| hpcc (cloud) | 0.062 (8.1) | 4.097 (23.3) | 7.456 (16.3) | 0.6569 (8.1) |
| oscar (cloud) | 0.0572 (8.2) | 4.097 (25.5) | 8.27 (18.2) | 0.5158 (8.9) |
| pronoia | 0.06462 (8.1) | 3.644 (20.9) | 6.666 (14.7) | 0.5939 (9.3) |

## trd: queue length of all switch ports, weighted by time, KB

| algorithm | empty | P50 | P90 | P99 | P99.9 | P99.99 |
|---|---|---|---|---|---|---|
| dcqcn (cloud) | 94.1% | 0 | 0 | 204.2 | 1995 | 2600 |
| hpcc (cloud) | 97.4% | 0 | 0 | 0.1841 | 4.315 | 278.6 |
| oscar (cloud) | 95.0% | 0 | 0 | 33.88 | 216.3 | 412.1 |
| pronoia | 92.8% | 0 | 0 | 83.18 | 104.7 | 285.1 |

## trm: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)

| algorithm | 1-4 MiB | 4-16 MiB | 16-64 MiB | >=64 MiB | all |
|---|---|---|---|---|---|
| dcqcn (cloud) | 1.83 (21.4) | 4.29 (15.2) | 8.76 (14.8) | 71.2 (10.6) | 18.51 (15.6) |
| hpcc (cloud) | 2.252 (26.4) | 3.737 (14.0) | 8.27 (13.8) | 41.45 (6.5) | 15.4 (15.9) |
| oscar (cloud) | 2.868 (33.5) | 3.569 (18.9) | 12.09 (20.3) | 44.93 (6.7) | 14.37 (22.6) |
| pronoia | 2.168 (25.3) | 3.515 (17.2) | 7.24 (12.1) | 37.52 (6.2) | 14.25 (15.8) |

## trm: queue length of all switch ports, weighted by time, KB

| algorithm | empty | P50 | P90 | P99 | P99.9 | P99.99 |
|---|---|---|---|---|---|---|
| dcqcn (cloud) | 88.4% | 0 | 0.1202 | 2344 | 6026 | 8610 |
| hpcc (cloud) | 87.9% | 0 | 0.1841 | 8.61 | 59.57 | 312.6 |
| oscar (cloud) | 85.0% | 0 | 4.169 | 199.5 | 221.3 | 335 |
| pronoia | 83.4% | 0 | 4.217 | 153.1 | 201.8 | 275.4 |

