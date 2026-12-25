# train-strong-256-ablation: STRONG scaling, DeepSeek-V3 on 256 GPUs, ablation variants

Mean ± 95% interval over the runs, measured values. “–”: not reached in any run (convergence, recovery) or not measured.

## trm-strong256

| algorithm | runs | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pronoia | 5 | 0.6674 ± 0.11 | 0 ± 0 | 333.1 ± 18 | 14.9 ± 0.36 | 2.806 ± 0.024 | 24.46 ± 1.1 | 67.93 ± 8.8 | 76.16 ± 7.7 | 53.77 ± 8.9 | 8.485 ± 1 | 39.25 ± 1.8 | 26.88 ± 3.1 | 15.02 ± 0.86 |
| pronoia_onceperloop | 5 | 0.953 ± 0.07 | 0 ± 0 | 334.7 ± 17 | 15.03 ± 0.39 | 2.812 ± 0.024 | 24.55 ± 0.94 | 68.46 ± 8.8 | 75.94 ± 8 | 54.12 ± 8.4 | 8.848 ± 1.1 | 39.5 ± 1.4 | 26.86 ± 2.8 | 15.06 ± 0.9 |
| pronoia_sametarget | 5 | 0.5584 ± 0.038 | 0 ± 0 | 391.1 ± 21 | 19.53 ± 0.63 | 2.939 ± 0.022 | 29.06 ± 1.9 | 90.27 ± 17 | 113.2 ± 33 | 73.33 ± 7.8 | 9.011 ± 0.92 | 48.75 ± 3.5 | 15.75 ± 0.41 | 24.36 ± 3.1 |
| pronoia_start1bdp | 5 | 1.044 ± 0.088 | 0 ± 0 | 332.7 ± 18 | 14.88 ± 0.37 | 2.803 ± 0.024 | 24.45 ± 1.1 | 68.45 ± 8.5 | 76.55 ± 8.4 | 53.71 ± 8.7 | 8.537 ± 0.99 | 39.25 ± 1.7 | 26.81 ± 3 | 15.03 ± 0.87 |
| pronoia_twoloops | 5 | 0.7665 ± 0.17 | 0 ± 0 | 332.9 ± 18 | 14.89 ± 0.38 | 2.808 ± 0.025 | 24.42 ± 1.1 | 68.05 ± 8.7 | 76.38 ± 7.6 | 53.7 ± 9 | 8.406 ± 0.85 | 39.26 ± 1.6 | 26.73 ± 3 | 15.03 ± 0.91 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pronoia_onceperloop | +0.2856 ± 0.17 | +0 ± 0 | +1.561 ± 1.6 | +0.1242 ± 0.2 | +0.005668 ± 0.0026 | +0.08981 ± 0.3 | +0.526 ± 1.3 | -0.2133 ± 2.4 | +0.3502 ± 1.5 | +0.3628 ± 0.42 | +0.2484 ± 0.56 | -0.02224 ± 0.51 | +0.0332 ± 0.14 |
| pronoia_sametarget | -0.109 ± 0.14 | +0 ± 0 | +58 ± 8.1 | +4.634 ± 0.8 | +0.1324 ± 0.036 | +4.599 ± 0.93 | +22.33 ± 13 | +37.03 ± 30 | +19.55 ± 2.4 | +0.5263 ± 1.1 | +9.496 ± 2.1 | -11.13 ± 3.2 | +9.336 ± 2.8 |
| pronoia_start1bdp | +0.3769 ± 0.12 | +0 ± 0 | -0.3584 ± 1.2 | -0.01716 ± 0.061 | -0.003308 ± 0.0017 | -0.01353 ± 0.12 | +0.5155 ± 1 | +0.3982 ± 1.4 | -0.06406 ± 0.31 | +0.05203 ± 0.31 | -0.002039 ± 0.29 | -0.06991 ± 0.18 | +0.007977 ± 0.05 |
| pronoia_twoloops | +0.09906 ± 0.26 | +0 ± 0 | -0.1416 ± 0.69 | -0.0146 ± 0.06 | +0.001938 ± 0.0024 | -0.03781 ± 0.13 | +0.1129 ± 0.51 | +0.2195 ± 0.62 | -0.06941 ± 0.16 | -0.07877 ± 0.39 | +0.005617 ± 0.23 | -0.1542 ± 0.26 | +0.003195 ± 0.07 |

## trm-strong256: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)

| algorithm | 1-4 MiB | 16-64 MiB | >=64 MiB | all |
|---|---|---|---|---|
| pronoia | 2.547 (38.3) | 13.93 (12.1) | 29.72 (13.7) | 14.86 (28.8) |
| pronoia_onceperloop | 2.557 (38.9) | 14.03 (12.1) | 29.39 (13.6) | 14.97 (29.8) |
| pronoia_sametarget | 3.001 (45.9) | 39.91 (33.7) | 39.18 (11.4) | 19.52 (39.3) |
| pronoia_start1bdp | 2.566 (39.5) | 13.95 (12.1) | 29.88 (13.8) | 14.85 (29.6) |
| pronoia_twoloops | 2.593 (39.0) | 13.95 (12.1) | 29.94 (13.7) | 14.86 (29.3) |

## trm-strong256: queue length of all switch ports, weighted by time, KB

| algorithm | empty | P50 | P90 | P99 | P99.9 | P99.99 |
|---|---|---|---|---|---|---|
| pronoia | 84.4% | 0 | 4.217 | 156.7 | 201.8 | 275.4 |
| pronoia_onceperloop | 84.4% | 0 | 4.217 | 188.4 | 350.8 | 446.7 |
| pronoia_sametarget | 87.1% | 0 | 4.169 | 63.1 | 80.35 | 142.9 |
| pronoia_start1bdp | 84.4% | 0 | 4.217 | 156.7 | 206.5 | 426.6 |
| pronoia_twoloops | 84.4% | 0 | 4.217 | 158.5 | 204.2 | 288.4 |

