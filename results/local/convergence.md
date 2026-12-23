# convergence: four flows joining, four flows with two RTTs, a burst into a long flow

Mean ± 95% interval over the runs, measured values. “–”: not reached in any run (convergence, recovery) or not measured.

## burst

| algorithm | runs | peak_MB | pfc | burst_done_ms | recover_ms |
|---|---|---|---|---|---|
| dcqcn | 15 | 14.62 ± 0.25 | 4.333 ± 1 | 0.3767 ± 0.0017 | 1.112 ± 0.0097 |
| hpcc | 15 | 5.851 ± 0.12 | 0 ± 0 | 0.4701 ± 0.011 | 0.02857 ± 0.0069 |
| oscar | 15 | 6.707 ± 0.00059 | 0 ± 0 | 0.3851 ± 0.0039 | 0.3042 ± 0.0069 |
| pronoia | 15 | 1.222 ± 0.15 | 0 ± 0 | 0.4172 ± 0.0033 | 0.05012 ± 0.0059 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | burst_done_ms | recover_ms |
|---|---|---|---|---|
| dcqcn | +13.4 ± 0.29 | +4.333 ± 1 | -0.0405 ± 0.0037 | +1.062 ± 0.011 |
| hpcc | +4.629 ± 0.19 | +0 ± 0 | +0.05289 ± 0.012 | -0.02155 ± 0.0078 |
| oscar | +5.485 ± 0.15 | +0 ± 0 | -0.03205 ± 0.005 | +0.254 ± 0.0068 |

## join4

| algorithm | runs | peak_MB | pfc | converge_ms | fastest_gbps | slowest_gbps | queue_mean_KB |
|---|---|---|---|---|---|---|---|
| dcqcn | 15 | 4.147 ± 0.21 | 0 ± 0 | – | 120.1 ± 4.8 | 82.18 ± 2.2 | 819.8 ± 31 |
| hpcc | 15 | 0.4215 ± 0.0024 | 0 ± 0 | – | 143.6 ± 2.8 | 71.35 ± 1.1 | 2.585 ± 0.043 |
| oscar | 15 | 0.6263 ± 0.0068 | 0 ± 0 | – | 123.4 ± 7.5 | 73.53 ± 10 | 217.4 ± 1.4 |
| pronoia | 15 | 0.3313 ± 0.0092 | 0 ± 0 | 0.2233 ± 0.027 | 100 ± 0.0022 | 100 ± 0.00035 | 118.7 ± 0.016 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | converge_ms | fastest_gbps | slowest_gbps | queue_mean_KB |
|---|---|---|---|---|---|---|
| dcqcn | +3.816 ± 0.21 | +0 ± 0 | – | +20.08 ± 4.8 | -17.82 ± 2.2 | +701.1 ± 31 |
| hpcc | +0.09023 ± 0.01 | +0 ± 0 | – | +43.6 ± 2.8 | -28.65 ± 1.1 | -116.1 ± 0.046 |
| oscar | +0.2951 ± 0.012 | +0 ± 0 | – | +23.45 ± 7.5 | -26.47 ± 10 | +98.76 ± 1.4 |

## rtt4

| algorithm | runs | peak_MB | pfc | converge_ms | fastest_gbps | slowest_gbps | queue_mean_KB |
|---|---|---|---|---|---|---|---|
| dcqcn | 15 | 4.688 ± 0.025 | 0 ± 0 | 10.58 ± 0.16 (9 of 15) | 102.3 ± 1.1 | 94.83 ± 1.3 | 767.7 ± 18 |
| hpcc | 15 | 1.19 ± 0.0047 | 0 ± 0 | – | 106.4 ± 1.2 | 84.38 ± 1.4 | 2.475 ± 0.035 |
| oscar | 15 | 0.9842 ± 0.0039 | 0 ± 0 | – | 123.6 ± 5.6 | 79.3 ± 5.3 | 216.4 ± 1.2 |
| pronoia | 15 | 0.9463 ± 0.087 | 0 ± 0 | 0.21 ± 0.032 | 100 ± 0.00027 | 100 ± 0.0016 | 118.7 ± 0.015 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | converge_ms | fastest_gbps | slowest_gbps | queue_mean_KB |
|---|---|---|---|---|---|---|
| dcqcn | +3.741 ± 0.08 | +0 ± 0 | +10.38 ± 0.15 | +2.262 ± 1.1 | -5.167 ± 1.3 | +649 ± 18 |
| hpcc | +0.2437 ± 0.09 | +0 ± 0 | – | +6.356 ± 1.2 | -15.62 ± 1.4 | -116.2 ± 0.039 |
| oscar | +0.03789 ± 0.09 | +0 ± 0 | – | +23.56 ± 5.6 | -20.7 ± 5.3 | +97.71 ± 1.2 |

