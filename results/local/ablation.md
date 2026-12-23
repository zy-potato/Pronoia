# ablation: one design point removed at a time, small scenarios

Mean ± 95% interval over the runs, measured values. “–”: not reached in any run (convergence, recovery) or not measured.

## burst

| algorithm | runs | peak_MB | pfc | burst_done_ms | recover_ms |
|---|---|---|---|---|---|
| pronoia | 15 | 1.222 ± 0.15 | 0 ± 0 | 0.4172 ± 0.0033 | 0.05012 ± 0.0059 |
| pronoia_onceperloop | 15 | 1.636 ± 0.21 | 0 ± 0 | 0.4573 ± 0.0088 | 0.03669 ± 0.012 |
| pronoia_sametarget | 15 | 0.9571 ± 0.12 | 0 ± 0 | 0.589 ± 0.022 | 0.003595 ± 0.0015 |
| pronoia_start1bdp | 15 | 6.704 ± 0.077 | 0 ± 0 | 0.3845 ± 0.0018 | 0.08281 ± 0.0038 |
| pronoia_twoloops | 15 | 1.568 ± 0.19 | 0 ± 0 | 0.4426 ± 0.0041 | 0.08268 ± 0.0061 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | burst_done_ms | recover_ms |
|---|---|---|---|---|
| pronoia_onceperloop | +0.414 ± 0.064 | +0 ± 0 | +0.0401 ± 0.0095 | -0.01343 ± 0.013 |
| pronoia_sametarget | -0.2652 ± 0.034 | +0 ± 0 | +0.1719 ± 0.021 | -0.04653 ± 0.0059 |
| pronoia_start1bdp | +5.482 ± 0.13 | +0 ± 0 | -0.03269 ± 0.0034 | +0.03269 ± 0.0061 |
| pronoia_twoloops | +0.3462 ± 0.038 | +0 ± 0 | +0.02544 ± 0.0037 | +0.03256 ± 0.0071 |

## inc16x4m

| algorithm | runs | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|---|
| pronoia | 15 | 0.6565 ± 0.11 | 0 ± 0 | 1.38 ± 0.0025 | 1.231 ± 0.029 | 1.38 ± 0.0025 |
| pronoia_onceperloop | 15 | 0.7925 ± 0.18 | 0 ± 0 | 1.385 ± 0.0036 | 1.149 ± 0.051 | 1.386 ± 0.0037 |
| pronoia_sametarget | 15 | 0.4922 ± 0.051 | 0 ± 0 | 1.481 ± 0.019 | 0.7633 ± 0.072 | 1.481 ± 0.019 |
| pronoia_start1bdp | 15 | 6.22 ± 0.074 | 0 ± 0 | 1.38 ± 0.0023 | 1.281 ± 0.022 | 1.381 ± 0.0023 |
| pronoia_twoloops | 15 | 0.7505 ± 0.15 | 0 ± 0 | 1.38 ± 0.0025 | 1.19 ± 0.046 | 1.38 ± 0.0025 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|
| pronoia_onceperloop | +0.1361 ± 0.067 | +0 ± 0 | +0.005774 ± 0.0035 | -0.08191 ± 0.035 | +0.005791 ± 0.0035 |
| pronoia_sametarget | -0.1643 ± 0.069 | +0 ± 0 | +0.1011 ± 0.018 | -0.4681 ± 0.048 | +0.1011 ± 0.018 |
| pronoia_start1bdp | +5.564 ± 0.11 | +0 ± 0 | +0.0006994 ± 0.0038 | +0.04998 ± 0.022 | +0.0008072 ± 0.0038 |
| pronoia_twoloops | +0.09402 ± 0.036 | +0 ± 0 | +0.0004691 ± 0.002 | -0.04177 ± 0.024 | +0.00048 ± 0.002 |

## inc32x4m

| algorithm | runs | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|---|
| pronoia | 15 | 1.103 ± 0.15 | 0 ± 0 | 2.752 ± 0.0028 | 2.426 ± 0.05 | 2.752 ± 0.0028 |
| pronoia_onceperloop | 15 | 1.182 ± 0.2 | 0 ± 0 | 2.766 ± 0.009 | 2.309 ± 0.077 | 2.766 ± 0.009 |
| pronoia_sametarget | 15 | 0.9267 ± 0.051 | 0 ± 0 | 3.055 ± 0.079 | 1.225 ± 0.11 | 3.055 ± 0.079 |
| pronoia_start1bdp | 15 | 12.66 ± 0.18 | 0 ± 0 | 2.747 ± 0.0043 | 2.539 ± 0.06 | 2.747 ± 0.0043 |
| pronoia_twoloops | 15 | 1.547 ± 0.31 | 0 ± 0 | 2.747 ± 0.0044 | 2.263 ± 0.14 | 2.747 ± 0.0044 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|
| pronoia_onceperloop | +0.07854 ± 0.054 | +0 ± 0 | +0.01414 ± 0.0089 | -0.1165 ± 0.046 | +0.01417 ± 0.0089 |
| pronoia_sametarget | -0.1764 ± 0.11 | +0 ± 0 | +0.3032 ± 0.079 | -1.201 ± 0.098 | +0.3033 ± 0.079 |
| pronoia_start1bdp | +11.56 ± 0.26 | +0 ± 0 | -0.004963 ± 0.0046 | +0.1128 ± 0.084 | -0.004749 ± 0.0046 |
| pronoia_twoloops | +0.4441 ± 0.17 | +0 ± 0 | -0.005064 ± 0.0044 | -0.1631 ± 0.11 | -0.005021 ± 0.0044 |

## inc8tor4m

| algorithm | runs | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|---|
| pronoia | 15 | 0.4328 ± 0.11 | 0 ± 0 | 0.7006 ± 0.0035 | 0.6305 ± 0.017 | 0.7009 ± 0.0035 |
| pronoia_onceperloop | 15 | 0.565 ± 0.16 | 0 ± 0 | 0.7066 ± 0.0042 | 0.605 ± 0.03 | 0.7069 ± 0.0042 |
| pronoia_sametarget | 15 | 0.3197 ± 0.086 | 0 ± 0 | 0.7499 ± 0.019 | 0.509 ± 0.047 | 0.7502 ± 0.019 |
| pronoia_start1bdp | 15 | 2.959 ± 0.056 | 0 ± 0 | 0.6955 ± 0.0017 | 0.6552 ± 0.01 | 0.6959 ± 0.0017 |
| pronoia_twoloops | 15 | 0.4173 ± 0.11 | 0 ± 0 | 0.7045 ± 0.0046 | 0.6107 ± 0.023 | 0.7048 ± 0.0046 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|
| pronoia_onceperloop | +0.1322 ± 0.052 | +0 ± 0 | +0.006006 ± 0.0047 | -0.02556 ± 0.017 | +0.005983 ± 0.0047 |
| pronoia_sametarget | -0.1131 ± 0.029 | +0 ± 0 | +0.04929 ± 0.016 | -0.1215 ± 0.031 | +0.0493 ± 0.016 |
| pronoia_start1bdp | +2.526 ± 0.098 | +0 ± 0 | -0.005121 ± 0.0045 | +0.02471 ± 0.019 | -0.005019 ± 0.0046 |
| pronoia_twoloops | -0.01549 ± 0.0074 | +0 ± 0 | +0.003887 ± 0.0022 | -0.01986 ± 0.0079 | +0.003881 ± 0.0022 |

## join4

| algorithm | runs | peak_MB | pfc | converge_ms | fastest_gbps | slowest_gbps | queue_mean_KB |
|---|---|---|---|---|---|---|---|
| pronoia | 15 | 0.3313 ± 0.0092 | 0 ± 0 | 0.2233 ± 0.027 | 100 ± 0.0022 | 100 ± 0.00035 | 118.7 ± 0.016 |
| pronoia_onceperloop | 15 | 0.4137 ± 0.041 | 0 ± 0 | – | 108.9 ± 0.72 | 89.74 ± 0.7 | 148.5 ± 1.3 |
| pronoia_sametarget | 15 | 0.2608 ± 0.0087 | 0 ± 0 | – | 201.6 ± 26 | 38.04 ± 6 | 61.31 ± 0.56 |
| pronoia_start1bdp | 15 | 0.5226 ± 0.0026 | 0 ± 0 | 0.2767 ± 0.023 | 100 ± 0.00046 | 100 ± 0.0025 | 118.7 ± 0.076 |
| pronoia_twoloops | 15 | 0.3556 ± 0.0083 | 0 ± 0 | 0.5667 ± 0.3 | 100.1 ± 0.12 | 99.97 ± 0.041 | 118.7 ± 0.06 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | converge_ms | fastest_gbps | slowest_gbps | queue_mean_KB |
|---|---|---|---|---|---|---|
| pronoia_onceperloop | +0.08241 ± 0.039 | +0 ± 0 | – | +8.857 ± 0.72 | -10.26 ± 0.7 | +29.81 ± 1.3 |
| pronoia_sametarget | -0.07052 ± 0.012 | +0 ± 0 | – | +101.6 ± 26 | -61.96 ± 6 | -57.37 ± 0.56 |
| pronoia_start1bdp | +0.1914 ± 0.01 | +0 ± 0 | +0.05333 ± 0.04 | +0.0008832 ± 0.0021 | -0.0006142 ± 0.0025 | +0.04821 ± 0.079 |
| pronoia_twoloops | +0.02433 ± 0.012 | +0 ± 0 | +0.3433 ± 0.31 | +0.08412 ± 0.12 | -0.0279 ± 0.041 | +0.0492 ± 0.061 |

## rtt4

| algorithm | runs | peak_MB | pfc | converge_ms | fastest_gbps | slowest_gbps | queue_mean_KB |
|---|---|---|---|---|---|---|---|
| pronoia | 15 | 0.9463 ± 0.087 | 0 ± 0 | 0.21 ± 0.032 | 100 ± 0.00027 | 100 ± 0.0016 | 118.7 ± 0.015 |
| pronoia_onceperloop | 15 | 1.121 ± 0.078 | 0 ± 0 | 9.9 ± 0.64 (2 of 15) | 108.9 ± 0.67 | 89.03 ± 0.89 | 148.7 ± 1.7 |
| pronoia_sametarget | 15 | 0.8636 ± 0.1 | 0 ± 0 | – | 195.3 ± 14 | 28.55 ± 3 | 61.48 ± 0.37 |
| pronoia_start1bdp | 15 | 1.067 ± 0.0058 | 0 ± 0 | 0.1367 ± 0.019 | 100 ± 0.00016 | 100 ± 0.0017 | 118.7 ± 0.0024 |
| pronoia_twoloops | 15 | 0.9048 ± 0.11 | 0 ± 0 | 0.4967 ± 0.096 | 100 ± 0.00067 | 100 ± 0.0012 | 118.7 ± 0.029 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | converge_ms | fastest_gbps | slowest_gbps | queue_mean_KB |
|---|---|---|---|---|---|---|
| pronoia_onceperloop | +0.175 ± 0.022 | +0 ± 0 | +9.7 ± 0 | +8.852 ± 0.67 | -10.97 ± 0.89 | +29.98 ± 1.7 |
| pronoia_sametarget | -0.08268 ± 0.017 | +0 ± 0 | – | +95.28 ± 14 | -71.45 ± 3 | -57.19 ± 0.37 |
| pronoia_start1bdp | +0.1206 ± 0.086 | +0 ± 0 | -0.07333 ± 0.031 | -0.0001112 ± 0.00029 | -0.000929 ± 0.0024 | -0.00605 ± 0.015 |
| pronoia_twoloops | -0.04148 ± 0.028 | +0 ± 0 | +0.2867 ± 0.081 | +0.001895 ± 0.00057 | -0.0005864 ± 0.0018 | +0.01579 ± 0.024 |

