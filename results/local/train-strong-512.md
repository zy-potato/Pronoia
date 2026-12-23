# train-strong-512: STRONG scaling, DeepSeek-V3, 512 GPUs, 1 sequence per GPU, 4 threads a run (use --seeds 1-3)

Mean ± 95% interval over the runs, measured values. “–”: not reached in any run (convergence, recovery) or not measured.

## trm-strong512

| algorithm | runs | peak_MB | pfc | iteration_ms | fct_p99_ms | fct_mean_ms | cct_mean_ms | cct_p99_ms | cct_max_ms | cct DP AllGather mean_ms | cct DP ReduceScatter mean_ms | cct DP_EP AllGather mean_ms | cct DP_EP ReduceScatter mean_ms | cct EP AllToAll mean_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pronoia | 1 | 0.7787 (1 run) | 0 (1 run) | 277.9 (1 run) | 8.547 (1 run) | 1.038 (1 run) | 18.96 (1 run) | 72.95 (1 run) | 85.91 (1 run) | 45.81 (1 run) | 8.055 (1 run) | 48.78 (1 run) | 30.63 (1 run) | 8.094 (1 run) |

## trm-strong512: P99 completion time by flow size, ms, all runs together (in brackets: P99 slowdown)

| algorithm | <1 MiB | 1-4 MiB | 4-16 MiB | 16-64 MiB | >=64 MiB | all |
|---|---|---|---|---|---|---|
| pronoia | 0.9964 (37.1) | 1.503 (33.7) | 3.719 (11.9) | 10.25 (14.9) | 27.74 (15.5) | 8.547 (29.3) |

## trm-strong512: queue length of all switch ports, weighted by time, KB

| algorithm | empty | P50 | P90 | P99 | P99.9 | P99.99 |
|---|---|---|---|---|---|---|
| pronoia | 87.4% | 0 | 0.182 | 139.6 | 206.5 | 312.6 |

