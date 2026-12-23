# incast: 8, 16, 32 to 1, 4 and 16 MiB

Mean ± 95% interval over the runs, measured values. “–”: not reached in any run (convergence, recovery) or not measured.

## inc16x16m

| algorithm | runs | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|---|
| dcqcn | 15 | 17.48 ± 0.42 | 381.6 ± 23 | 6.911 ± 0.09 | 5.713 ± 0.17 | 6.911 ± 0.09 |
| hpcc | 15 | 5.425 ± 0.12 | 0 ± 0 | 5.852 ± 0.0046 | 4.2 ± 0.14 | 5.852 ± 0.0046 |
| oscar | 15 | 6.288 ± 0.00059 | 0 ± 0 | 5.465 ± 0.0093 | 4.461 ± 0.14 | 5.465 ± 0.0093 |
| pronoia | 15 | 0.6703 ± 0.11 | 0 ± 0 | 5.457 ± 0.0032 | 5.307 ± 0.018 | 5.457 ± 0.0031 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|
| dcqcn | +16.81 ± 0.42 | +381.6 ± 23 | +1.454 ± 0.089 | +0.4058 ± 0.17 | +1.454 ± 0.089 |
| hpcc | +4.755 ± 0.16 | +0 ± 0 | +0.395 ± 0.0033 | -1.107 ± 0.14 | +0.3949 ± 0.0033 |
| oscar | +5.618 ± 0.11 | +0 ± 0 | +0.00809 ± 0.009 | -0.8464 ± 0.14 | +0.008086 ± 0.0089 |

## inc16x4m

| algorithm | runs | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|---|
| dcqcn | 15 | 17.2 ± 0.32 | 153.2 ± 9.6 | 1.772 ± 0.018 | 1.136 ± 0.053 | 1.772 ± 0.018 |
| hpcc | 15 | 5.427 ± 0.12 | 0 ± 0 | 1.527 ± 0.0055 | 0.9156 ± 0.042 | 1.527 ± 0.0055 |
| oscar | 15 | 6.288 ± 0 | 0 ± 0 | 1.383 ± 0.005 | 1.126 ± 0.042 | 1.383 ± 0.005 |
| pronoia | 15 | 0.6565 ± 0.11 | 0 ± 0 | 1.38 ± 0.0025 | 1.231 ± 0.029 | 1.38 ± 0.0025 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|
| dcqcn | +16.55 ± 0.35 | +153.2 ± 9.6 | +0.392 ± 0.018 | -0.09583 ± 0.06 | +0.3922 ± 0.018 |
| hpcc | +4.77 ± 0.19 | +0 ± 0 | +0.1472 ± 0.0046 | -0.3158 ± 0.054 | +0.1471 ± 0.0046 |
| oscar | +5.632 ± 0.11 | +0 ± 0 | +0.002923 ± 0.0053 | -0.1058 ± 0.041 | +0.002914 ± 0.0053 |

## inc32x16m

| algorithm | runs | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|---|
| dcqcn | 15 | 24.18 ± 0.58 | 1777 ± 1.2e+02 | 13.54 ± 0.39 | 8.079 ± 0.79 | 13.54 ± 0.39 |
| hpcc | 15 | 11.47 ± 0.29 | 0 ± 0 | 11.58 ± 0.0046 | 9.588 ± 0.26 | 11.58 ± 0.0045 |
| oscar | 15 | 12.99 ± 0.00081 | 0 ± 0 | 10.91 ± 0.012 | 7.08 ± 0.3 | 10.91 ± 0.012 |
| pronoia | 15 | 1.201 ± 0.17 | 0 ± 0 | 10.91 ± 0.003 | 10.54 ± 0.091 | 10.91 ± 0.0029 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|
| dcqcn | +22.98 ± 0.64 | +1777 ± 1.2e+02 | +2.63 ± 0.39 | -2.465 ± 0.77 | +2.631 ± 0.39 |
| hpcc | +10.27 ± 0.37 | +0 ± 0 | +0.6742 ± 0.0061 | -0.9565 ± 0.26 | +0.6743 ± 0.0061 |
| oscar | +11.79 ± 0.17 | +0 ± 0 | +0.004593 ± 0.012 | -3.464 ± 0.27 | +0.004734 ± 0.012 |

## inc32x4m

| algorithm | runs | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|---|
| dcqcn | 15 | 23.88 ± 0.58 | 639.3 ± 51 | 3.021 ± 0.034 | 1.921 ± 0.085 | 3.021 ± 0.034 |
| hpcc | 15 | 11.47 ± 0.29 | 0 ± 0 | 2.937 ± 0.0036 | 1.801 ± 0.089 | 2.937 ± 0.0035 |
| oscar | 15 | 12.99 ± 0.0014 | 0 ± 0 | 2.747 ± 0.0076 | 1.895 ± 0.072 | 2.748 ± 0.0076 |
| pronoia | 15 | 1.103 ± 0.15 | 0 ± 0 | 2.752 ± 0.0028 | 2.426 ± 0.05 | 2.752 ± 0.0028 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|
| dcqcn | +22.78 ± 0.65 | +639.3 ± 51 | +0.2694 ± 0.034 | -0.5053 ± 0.11 | +0.2696 ± 0.034 |
| hpcc | +10.37 ± 0.38 | +0 ± 0 | +0.1851 ± 0.0034 | -0.625 ± 0.097 | +0.1853 ± 0.0034 |
| oscar | +11.89 ± 0.15 | +0 ± 0 | -0.004367 ± 0.0081 | -0.5305 ± 0.086 | -0.004244 ± 0.0081 |

## inc8tor16m

| algorithm | runs | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|---|
| dcqcn | 15 | 9.362 ± 0.21 | 5.733 ± 6.8 | 3.773 ± 0.071 | 3.343 ± 0.065 | 3.773 ± 0.071 |
| hpcc | 15 | 2.57 ± 0.15 | 0 ± 0 | 2.963 ± 0.0059 | 2.208 ± 0.13 | 2.963 ± 0.0058 |
| oscar | 15 | 2.934 ± 0.0032 | 0 ± 0 | 2.758 ± 0.017 | 2.302 ± 0.1 | 2.758 ± 0.017 |
| pronoia | 15 | 0.5251 ± 0.14 | 0 ± 0 | 2.739 ± 0.0026 | 2.667 ± 0.026 | 2.739 ± 0.0026 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|
| dcqcn | +8.837 ± 0.26 | +5.733 ± 6.8 | +1.034 ± 0.072 | +0.6769 ± 0.063 | +1.034 ± 0.072 |
| hpcc | +2.044 ± 0.22 | +0 ± 0 | +0.224 ± 0.0053 | -0.4581 ± 0.13 | +0.2239 ± 0.0053 |
| oscar | +2.409 ± 0.14 | +0 ± 0 | +0.01926 ± 0.018 | -0.3647 ± 0.1 | +0.01928 ± 0.018 |

## inc8tor4m

| algorithm | runs | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|---|
| dcqcn | 15 | 9.048 ± 0.35 | 4.333 ± 5.4 | 1.187 ± 0.0053 | 0.9416 ± 0.097 | 1.187 ± 0.0052 |
| hpcc | 15 | 2.568 ± 0.15 | 0 ± 0 | 0.7849 ± 0.0071 | 0.5661 ± 0.035 | 0.785 ± 0.0071 |
| oscar | 15 | 2.934 ± 0.0034 | 0 ± 0 | 0.7069 ± 0.01 | 0.6008 ± 0.022 | 0.7072 ± 0.01 |
| pronoia | 15 | 0.4328 ± 0.11 | 0 ± 0 | 0.7006 ± 0.0035 | 0.6305 ± 0.017 | 0.7009 ± 0.0035 |

Difference from pronoia in the same case and seed (positive: pronoia is lower), mean ± 95% interval:

| algorithm | peak_MB | pfc | fct_slowest_ms | fct_fastest_ms | all_done_ms |
|---|---|---|---|---|---|
| dcqcn | +8.615 ± 0.36 | +4.333 ± 5.4 | +0.4859 ± 0.0056 | +0.3111 ± 0.097 | +0.486 ± 0.0056 |
| hpcc | +2.136 ± 0.19 | +0 ± 0 | +0.08426 ± 0.0074 | -0.06443 ± 0.039 | +0.0841 ± 0.0073 |
| oscar | +2.501 ± 0.11 | +0 ± 0 | +0.00632 ± 0.011 | -0.02972 ± 0.025 | +0.006275 ± 0.011 |

