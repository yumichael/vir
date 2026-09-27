# Precision and jitter timing comparisons

Hot growth seconds; medians for repeated cases. Speedup is float64/float32, so values above one favor float32. First-call times include compilation and a small growth. Each dtype has its own exact-output checks; images need not match across dtypes. Missing or capped cases have no speedup.

Case manifests beside the ledgers record the complete order recipe, seed, graph, jitter, and candidate list. The summary JSON also retains preparation, factory costs, memory arrays, CPU fractions, migration counters, and incomplete attempts.

## carryover

[Inputs and order recipes](results/precision_jitter_carryover_cases.json).

| Input                             | Candidate                    | Float64 hot | Float32 hot | Speedup | First call 64/32 | Peak GiB 64/32 | Outcomes 64/32                      |
| --------------------------------- | ---------------------------- | ----------: | ----------: | ------: | ---------------: | -------------: | ----------------------------------- |
| `precision_jitter_carry_00_a0_q0` | `audit_selected`             |       1.179 |       1.137 |   1.037 |      6.630/6.550 |    0.835/0.770 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_00_a0_q0` | `template4_grid128_box_o128` |       2.643 |       2.840 |   0.931 |      6.649/6.445 |    0.931/0.817 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_01_a0_q1` | `audit_selected`             |      16.461 |      15.653 |   1.052 |      2.875/2.791 |    0.902/0.825 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_01_a0_q1` | `rebuild`                    |      13.248 |      12.395 |   1.069 |      2.807/2.817 |    0.903/0.829 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_02_a1_q0` | `audit_selected`             |       2.864 |       3.005 |   0.953 |      6.265/6.181 |    0.985/0.916 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_02_a1_q0` | `template4_grid128_box_o128` |       3.075 |       3.299 |   0.932 |      6.277/6.267 |    0.991/0.923 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_03_a1_q1` | `audit_guard128_adaptive`    |       3.559 |       3.348 |   1.063 |      6.601/6.609 |    1.179/1.095 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_03_a1_q1` | `audit_selected`             |       3.607 |       3.232 |   1.116 |      4.561/4.630 |    1.036/0.914 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_04_a2_q0` | `audit_selected`             |       2.241 |       3.282 |   0.683 |      2.603/2.631 |    0.768/0.753 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_04_a2_q0` | `grid128_box`                |       2.228 |       3.511 |   0.635 |      2.644/2.746 |    0.811/0.789 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_05_a2_q1` | `audit_canvas_tree`          |       1.325 |       1.315 |   1.007 |      6.871/6.795 |    1.987/1.971 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_05_a2_q1` | `audit_selected`             |       1.382 |       1.389 |   0.995 |      7.026/6.995 |    1.997/1.985 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_06_a0_q1` | `audit_selected`             |       0.654 |       0.653 |   1.002 |      6.308/6.381 |    0.987/0.967 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_06_a0_q1` | `template4_grid256_box_o128` |       0.803 |       0.795 |   1.009 |      6.369/6.396 |    1.040/1.020 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_07_a1_q0` | `audit_selected`             |       1.964 |       1.341 |   1.464 |      6.010/6.047 |    0.869/0.757 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_07_a1_q0` | `template4_grid128_box_o128` |       1.952 |       1.454 |   1.342 |      6.087/5.972 |    0.878/0.764 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_08_a0_q0` | `audit_selected`             |       1.384 |       1.468 |   0.943 |      6.215/6.472 |    0.881/0.775 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_08_a0_q0` | `template4_grid128_box_o128` |       3.090 |       3.079 |   1.004 |      6.227/6.249 |    0.904/0.790 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_09_a0_q1` | `audit_selected`             |       0.852 |       0.843 |   1.012 |      6.242/6.252 |    1.014/0.999 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_09_a0_q1` | `template4_grid256_box_o128` |       1.835 |       1.869 |   0.982 |      6.223/6.251 |    1.147/1.072 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_10_a1_q1` | `audit_selected`             |       0.975 |       0.955 |   1.021 |      5.821/5.874 |    1.009/0.988 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_10_a1_q1` | `template4_grid256_box_o128` |       1.843 |       1.817 |   1.015 |      5.803/5.871 |    1.142/1.059 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_11_a1_q0` | `audit_selected`             |       1.206 |       1.113 |   1.084 |      5.798/5.838 |    0.820/0.757 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_11_a1_q0` | `template4_grid128_box_o128` |       1.878 |       1.840 |   1.021 |      5.795/5.831 |    0.899/0.796 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_12_a2_q0` | `audit_selected`             |       2.426 |       2.847 |   0.852 |      2.403/2.399 |    0.704/0.638 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_12_a2_q0` | `grid128_box`                |       3.196 |       3.547 |   0.901 |      2.513/2.551 |    0.744/0.675 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_13_a2_q1` | `audit_selected`             |       2.370 |       2.331 |   1.016 |      6.708/6.745 |    1.327/1.299 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_carry_13_a2_q1` | `grid512_box`                |       2.297 |       2.303 |   0.998 |      2.572/2.579 |    1.236/1.209 | {'completed': 1} / {'completed': 1} |

## extreme_confirmation

[Inputs and order recipes](results/precision_jitter_extreme_confirmation_cases.json).

| Input                                     | Candidate                 | Float64 hot | Float32 hot | Speedup | First call 64/32 | Peak GiB 64/32 | Outcomes 64/32                      |
| ----------------------------------------- | ------------------------- | ----------: | ----------: | ------: | ---------------: | -------------: | ----------------------------------- |
| `precision_jitter_extreme_cdinf_a1_md_q0` | `audit_guard64_tight`     |      14.275 |      19.229 |   0.742 |      4.381/4.518 |    5.637/4.257 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_extreme_cdinf_a1_md_q0` | `audit_selected`          |      14.571 |      22.662 |   0.643 |      6.393/6.372 |    4.762/3.906 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_extreme_cdinf_a1_mn_q1` | `audit_guard256_adaptive` |      24.583 |      23.621 |   1.041 |      6.259/6.279 |    5.323/4.328 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_extreme_cdinf_a1_mn_q1` | `audit_selected`          |      16.400 |      15.502 |   1.058 |      4.298/4.317 |    6.013/5.015 | {'completed': 2} / {'completed': 2} |

## full

[Inputs and order recipes](results/precision_jitter_full_cases.json).

| Input                            | Candidate                    | Float64 hot | Float32 hot | Speedup | First call 64/32 | Peak GiB 64/32 | Outcomes 64/32                      |
| -------------------------------- | ---------------------------- | ----------: | ----------: | ------: | ---------------: | -------------: | ----------------------------------- |
| `precision_jitter_full_00_a0_q0` | `audit_selected`             |       9.556 |       9.311 |   1.026 |      6.349/6.365 |    4.244/3.675 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_00_a0_q0` | `template4_grid128_box_o128` |      18.026 |      17.551 |   1.027 |      6.392/6.377 |    4.625/3.819 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_01_a0_q0` | `audit_selected`             |      10.786 |       7.900 |   1.365 |      6.293/6.291 |    5.202/5.007 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_01_a0_q0` | `template4_grid128_box_o128` |       8.585 |       7.405 |   1.159 |      6.287/6.292 |    5.439/5.022 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_02_a0_q0` | `audit_selected`             |       8.619 |       7.539 |   1.143 |      6.311/6.341 |    4.701/4.509 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_02_a0_q0` | `template4_grid128_box_o128` |       8.153 |       7.028 |   1.160 |      6.321/6.345 |    4.719/4.515 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_03_a1_q0` | `audit_selected`             |      21.239 |      17.825 |   1.192 |      5.945/6.001 |    5.150/4.649 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_03_a1_q0` | `template4_grid128_box_o128` |      21.090 |      17.438 |   1.209 |      5.938/5.997 |    5.226/4.658 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_04_a1_q0` | `audit_selected`             |      12.858 |      12.338 |   1.042 |      6.129/6.230 |    4.366/3.799 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_04_a1_q0` | `template4_grid128_box_o128` |      21.600 |      21.365 |   1.011 |      6.144/6.364 |    4.651/3.824 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_05_a1_q0` | `audit_selected`             |      31.091 |      26.706 |   1.164 |      6.082/6.196 |    4.475/4.315 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_05_a1_q0` | `template4_grid128_box_o128` |      29.937 |      24.286 |   1.233 |      6.080/6.127 |    4.490/4.315 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_06_a2_q0` | `audit_selected`             |      33.475 |      31.455 |   1.064 |      2.532/2.526 |    4.248/3.696 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_06_a2_q0` | `grid128_box`                |      56.666 |      53.761 |   1.054 |      2.657/2.614 |    4.389/3.815 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_07_a2_q0` | `audit_selected`             |       5.373 |       7.622 |   0.705 |      2.464/2.439 |    4.709/4.531 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_07_a2_q0` | `grid128_box`                |       9.682 |      11.379 |   0.851 |      2.551/2.556 |    4.844/4.661 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_08_a0_q1` | `audit_selected`             |      10.630 |       9.651 |   1.101 |      6.638/6.345 |    4.249/4.070 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_08_a0_q1` | `template4_grid256_box_o128` |      15.630 |      14.103 |   1.108 |      6.458/6.285 |    4.297/4.102 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_09_a0_q1` | `audit_selected`             |       8.686 |       8.733 |   0.995 |      6.320/6.312 |    5.202/5.008 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_09_a0_q1` | `template4_grid256_box_o128` |       8.059 |       8.408 |   0.959 |      6.333/6.297 |    5.249/5.055 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_10_a0_q1` | `audit_selected`             |       8.066 |       8.317 |   0.970 |      6.391/6.308 |    4.702/4.510 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_10_a0_q1` | `template4_grid256_box_o128` |       7.305 |       7.727 |   0.945 |      6.266/6.332 |    4.750/4.555 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_11_a1_q1` | `audit_selected`             |      18.777 |      16.466 |   1.140 |      6.446/5.956 |    5.151/4.852 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_11_a1_q1` | `template4_grid256_box_o128` |      23.005 |      19.095 |   1.205 |      6.046/5.951 |    5.471/4.903 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_12_a1_q1` | `audit_selected`             |      17.970 |      17.511 |   1.026 |      6.082/6.134 |    4.859/4.350 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_12_a1_q1` | `template4_grid256_box_o128` |      20.180 |      19.537 |   1.033 |      6.074/6.111 |    4.923/4.426 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_13_a1_q1` | `audit_selected`             |      30.439 |      29.357 |   1.037 |      6.061/6.064 |    5.882/5.316 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_13_a1_q1` | `template4_grid256_box_o128` |      27.216 |      26.387 |   1.031 |      6.079/6.140 |    5.955/5.402 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_14_a2_q1` | `audit_selected`             |      50.655 |      50.318 |   1.007 |      6.724/6.854 |    4.981/4.797 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_14_a2_q1` | `grid512_box`                |      49.624 |      49.038 |   1.012 |      2.583/2.602 |    4.888/4.693 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_15_a2_q1` | `audit_selected`             |      11.028 |      11.037 |   0.999 |      6.827/7.009 |    5.434/5.252 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_15_a2_q1` | `grid512_box`                |      10.649 |      10.553 |   1.009 |      2.661/2.690 |    5.347/5.151 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_16_a0_q0` | `audit_guard64_tight`        |      10.065 |       6.243 |   1.612 |      4.722/4.737 |    8.845/8.808 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_16_a0_q0` | `audit_selected`             |      10.271 |       6.298 |   1.631 |      6.716/6.712 |    9.059/8.584 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_17_a1_q1` | `audit_guard128_tight`       |     299.313 |     301.279 |   0.993 |      4.302/4.310 |    6.022/5.020 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_17_a1_q1` | `audit_selected`             |     174.136 |     167.174 |   1.042 |      6.282/6.249 |    5.537/4.905 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_18_a1_q1` | `audit_guard128_adaptive`    |     122.811 |     107.962 |   1.138 |      6.320/6.370 |    4.659/4.354 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_18_a1_q1` | `audit_selected`             |      44.243 |      37.171 |   1.190 |      4.344/4.364 |    5.693/5.018 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_19_a1_q1` | `audit_selected`             |      12.995 |      12.539 |   1.036 |      5.995/6.004 |    4.063/4.562 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_19_a1_q1` | `template4_grid256_box_o128` |      17.685 |      16.566 |   1.068 |      6.007/5.993 |    4.094/4.483 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_20_a2_q0` | `audit_selected`             |      38.770 |      37.766 |   1.027 |      2.577/2.577 |    4.695/4.510 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_20_a2_q0` | `grid128_box`                |      59.197 |      62.218 |   0.951 |      2.667/2.655 |    5.084/4.521 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_21_a2_q1` | `audit_selected`             |      51.747 |      50.851 |   1.018 |      4.568/4.548 |    4.236/4.024 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_full_21_a2_q1` | `grid512_box`                |      56.113 |      56.034 |   1.001 |      2.571/2.583 |    4.274/4.003 | {'completed': 2} / {'completed': 2} |

## gain_confirmation

[Inputs and order recipes](results/precision_jitter_gain_confirmation_cases.json).

| Input                                    | Candidate                 | Float64 hot | Float32 hot | Speedup | First call 64/32 | Peak GiB 64/32 | Outcomes 64/32                      |
| ---------------------------------------- | ------------------------- | ----------: | ----------: | ------: | ---------------: | -------------: | ----------------------------------- |
| `precision_jitter_promoted_cd1_a1_a_q0`  | `audit_guard128_adaptive` |      35.364 |      28.830 |   1.227 |      6.121/6.156 |    5.200/4.020 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_promoted_cd1_a1_a_q0`  | `audit_selected`          |      36.807 |      30.574 |   1.204 |      6.143/6.159 |    4.582/4.012 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_promoted_cd1_a1_mn_q0` | `audit_guard128_adaptive` |      29.274 |      26.670 |   1.098 |      6.179/6.249 |    5.002/4.435 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_promoted_cd1_a1_mn_q0` | `audit_selected`          |      32.216 |      32.877 |   0.980 |      6.181/6.568 |    4.875/4.432 | {'completed': 2} / {'completed': 2} |

## jitter_full

[Inputs and order recipes](results/precision_jitter_jitter_full_cases.json).

| Input                                      | Candidate                                                     | Float64 hot | Float32 hot | Speedup | First call 64/32 | Peak GiB 64/32 | Outcomes 64/32                      |
| ------------------------------------------ | ------------------------------------------------------------- | ----------: | ----------: | ------: | ---------------: | -------------: | ----------------------------------- |
| `precision_jitter_jitter_full_00_a0_a_q0`  | `policy:extended`                                             |      10.146 |       9.519 |   1.066 |      6.552/6.355 |    4.243/3.674 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_00_a0_a_q0`  | `template4_grid128_box_o128`                                  |      18.123 |      17.420 |   1.040 |      6.382/6.345 |    4.616/3.823 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_00_a0_a_q0`  | `template4_grid64_box_o128`                                   |      10.146 |       9.519 |   1.066 |      6.552/6.355 |    4.243/3.674 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_01_a0_a_q1`  | `policy:extended`                                             |      10.881 |      10.723 |   1.015 |      6.674/6.435 |    5.202/5.008 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_01_a0_a_q1`  | `template4_grid128_box_o128`                                  |      10.881 |      10.723 |   1.015 |      6.674/6.435 |    5.202/5.008 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_01_a0_a_q1`  | `template4_grid256_box_o128`                                  |      12.674 |      11.577 |   1.095 |      6.865/6.446 |    5.247/5.070 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_02_a1_a_q0`  | `policy:extended`                                             |      10.753 |      10.323 |   1.042 |      5.974/6.025 |    4.698/4.504 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_02_a1_a_q0`  | `template4_grid128_box_o128`                                  |      14.584 |      13.847 |   1.053 |      5.976/6.013 |    4.457/4.271 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_02_a1_a_q0`  | `template4_grid64_box_o128`                                   |      10.753 |      10.323 |   1.042 |      5.974/6.025 |    4.698/4.504 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_03_a1_mn_q1` | `policy:extended`                                             |      16.718 |      16.969 |   0.985 |      6.137/6.307 |    5.434/4.493 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_03_a1_mn_q1` | `template4_grid128_box_o128`                                  |      16.718 |      16.969 |   0.985 |      6.137/6.307 |    5.434/4.493 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_03_a1_mn_q1` | `template4_grid256_box_o128`                                  |      20.186 |      20.977 |   0.962 |      6.066/6.249 |    4.813/4.493 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_04_a1_mx_q1` | `policy:extended`                                             |      11.386 |      11.124 |   1.024 |      5.984/6.026 |    4.805/5.052 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_04_a1_mx_q1` | `template4_grid128_box_o128`                                  |      11.386 |      11.124 |   1.024 |      5.984/6.026 |    4.805/5.052 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_04_a1_mx_q1` | `template4_grid256_box_o128`                                  |      14.282 |      14.412 |   0.991 |      5.985/6.054 |    4.805/5.052 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_05_a2_a_q0`  | `grid512_box`                                                 |      23.158 |      22.935 |   1.010 |      2.687/2.730 |   10.123/7.802 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_05_a2_a_q0`  | `lattice_expand8`                                             |       8.846 |       7.785 |   1.136 |      2.552/2.552 |    9.575/7.772 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_05_a2_a_q0`  | `policy:extended`                                             |       8.846 |       7.785 |   1.136 |      2.552/2.552 |    9.575/7.772 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_06_a2_a_q0`  | `grid512_box`                                                 |      18.314 |      18.208 |   1.006 |      2.682/2.698 |    3.706/3.347 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_06_a2_a_q0`  | `policy:extended (lattice_expand8 / guard512_to256_p512_f64)` |       6.380 |      20.283 |   0.315 |      2.535/6.903 |    3.690/3.552 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_07_a2_a_q0`  | `grid512_box`                                                 |      18.946 |      16.938 |   1.119 |      2.728/2.606 |    3.651/3.327 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_07_a2_a_q0`  | `guard512_to256_p512_f64`                                     |      19.357 |      18.378 |   1.053 |      6.985/6.835 |    3.675/3.321 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_07_a2_a_q0`  | `policy:extended`                                             |      19.357 |      18.378 |   1.053 |      6.985/6.835 |    3.675/3.321 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_08_a2_a_q1`  | `grid512_box`                                                 |      43.762 |      43.754 |   1.000 |      2.618/2.626 |    4.015/3.923 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_08_a2_a_q1`  | `guard512_to256_p512_f64`                                     |      44.796 |      44.573 |   1.005 |      6.803/6.819 |    4.047/4.189 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_08_a2_a_q1`  | `policy:extended`                                             |      44.796 |      44.573 |   1.005 |      6.803/6.819 |    4.047/4.189 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_09_a0_a_q0`  | `audit_guard128_adaptive`                                     |      14.027 |      13.811 |   1.016 |      6.578/6.602 |    4.104/3.748 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_09_a0_a_q0`  | `audit_guard64_adaptive`                                      |      10.189 |      10.787 |   0.945 |      6.587/6.711 |    3.948/3.748 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_09_a0_a_q0`  | `policy:extended`                                             |      10.189 |      10.787 |   0.945 |      6.587/6.711 |    3.948/3.748 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_10_a1_mx_q1` | `audit_guard128_tight`                                        |      13.061 |      13.418 |   0.973 |      4.292/4.479 |    4.635/3.526 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_10_a1_mx_q1` | `audit_guard256_adaptive`                                     |      17.389 |      19.170 |   0.907 |      6.287/6.621 |    3.736/3.526 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_10_a1_mx_q1` | `policy:extended`                                             |      13.061 |      13.418 |   0.973 |      4.292/4.479 |    4.635/3.526 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_11_a2_a_q0`  | `audit_spreadguard512`                                        |      31.559 |      29.772 |   1.060 |      4.645/4.652 |    6.452/5.907 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_11_a2_a_q0`  | `grid512_box`                                                 |      17.259 |      17.685 |   0.976 |      2.661/2.576 |    5.354/5.140 | {'completed': 2} / {'completed': 2} |
| `precision_jitter_jitter_full_11_a2_a_q0`  | `policy:extended`                                             |      31.559 |      29.772 |   1.060 |      4.645/4.652 |    6.452/5.907 | {'completed': 2} / {'completed': 2} |

## jitter_medium

[Inputs and order recipes](results/precision_jitter_jitter_medium_cases.json).

| Input                                             | Candidate                    | Float64 hot | Float32 hot | Speedup | First call 64/32 | Peak GiB 64/32 | Outcomes 64/32                      |
| ------------------------------------------------- | ---------------------------- | ----------: | ----------: | ------: | ---------------: | -------------: | ----------------------------------- |
| `precision_jitter_jitter_medium_j0.0001_a0_a_q0`  | `audit_selected`             |       0.853 |       0.861 |   0.991 |      6.236/6.250 |    0.824/0.743 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a0_a_q0`  | `grid64_box`                 |       0.801 |       0.806 |   0.994 |      1.921/1.922 |    0.677/0.606 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a0_a_q0`  | `policy:extended`            |       0.776 |       0.803 |   0.967 |      6.206/6.244 |    0.785/0.717 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a0_a_q0`  | `policy:previous`            |       0.853 |       0.861 |   0.991 |      6.236/6.250 |    0.824/0.743 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a0_a_q0`  | `template4_grid64_box_o128`  |       0.776 |       0.803 |   0.967 |      6.206/6.244 |    0.785/0.717 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a0_a_q1`  | `audit_selected`             |       0.862 |       0.845 |   1.019 |      6.234/6.273 |    0.835/0.818 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a0_a_q1`  | `grid128_box`                |       0.793 |       0.768 |   1.033 |      1.945/1.954 |    0.744/0.723 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a0_a_q1`  | `policy:extended`            |       0.758 |       0.731 |   1.037 |      6.253/6.278 |    1.041/1.020 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a0_a_q1`  | `policy:previous`            |       0.862 |       0.845 |   1.019 |      6.234/6.273 |    0.835/0.818 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a0_a_q1`  | `template4_grid128_box_o128` |       0.758 |       0.731 |   1.037 |      6.253/6.278 |    1.041/1.020 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_a_q0`  | `audit_selected`             |       1.358 |       1.351 |   1.005 |      5.810/5.865 |    0.773/0.709 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_a_q0`  | `grid64_box`                 |       1.268 |       1.235 |   1.026 |      1.533/1.525 |    0.682/0.612 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_a_q0`  | `policy:extended`            |       1.197 |       1.194 |   1.002 |      5.807/5.840 |    0.788/0.721 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_a_q0`  | `policy:previous`            |       1.358 |       1.351 |   1.005 |      5.810/5.865 |    0.773/0.709 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_a_q0`  | `template4_grid64_box_o128`  |       1.197 |       1.194 |   1.002 |      5.807/5.840 |    0.788/0.721 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_a_q1`  | `audit_selected`             |       2.296 |       2.318 |   0.991 |      3.762/3.804 |    0.742/0.727 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_a_q1`  | `grid128_box`                |      10.438 |      10.700 |   0.975 |      1.536/1.546 |    0.705/0.685 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_a_q1`  | `policy:extended`            |       1.306 |       1.332 |   0.981 |      5.838/5.938 |    1.063/0.978 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_a_q1`  | `policy:previous`            |       2.296 |       2.318 |   0.991 |      3.762/3.804 |    0.742/0.727 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_a_q1`  | `template4_grid128_box_o128` |       1.306 |       1.332 |   0.981 |      5.838/5.938 |    1.063/0.978 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_mn_q1` | `audit_selected`             |       2.615 |       2.637 |   0.992 |      3.832/3.883 |    0.790/0.772 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_mn_q1` | `grid128_box`                |      14.183 |      13.585 |   1.044 |      1.596/1.634 |    0.749/0.729 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_mn_q1` | `policy:extended`            |       1.891 |       1.810 |   1.045 |      5.923/5.965 |    1.108/1.028 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_mn_q1` | `policy:previous`            |       2.615 |       2.637 |   0.992 |      3.832/3.883 |    0.790/0.772 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_mn_q1` | `template4_grid128_box_o128` |       1.891 |       1.810 |   1.045 |      5.923/5.965 |    1.108/1.028 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_mx_q1` | `audit_selected`             |       2.700 |       2.719 |   0.993 |      3.856/3.892 |    0.806/0.789 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_mx_q1` | `grid128_box`                |       3.056 |       3.074 |   0.994 |      1.632/1.645 |    0.764/0.744 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_mx_q1` | `policy:extended`            |       1.396 |       1.352 |   1.032 |      5.940/5.979 |    1.120/1.041 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_mx_q1` | `policy:previous`            |       2.700 |       2.719 |   0.993 |      3.856/3.892 |    0.806/0.789 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a1_mx_q1` | `template4_grid128_box_o128` |       1.396 |       1.352 |   1.032 |      5.940/5.979 |    1.120/1.041 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a2_a_q0`  | `audit_selected`             |       2.231 |       1.962 |   1.137 |      6.991/6.746 |    0.908/0.949 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a2_a_q0`  | `grid512_box`                |       6.566 |       6.564 |   1.000 |      2.611/2.596 |    1.259/1.234 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a2_a_q0`  | `guard512_to256_p512_f64`    |       6.883 |       6.602 |   1.043 |      6.973/6.757 |    1.344/1.825 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a2_a_q0`  | `policy:extended`            |       6.883 |       6.602 |   1.043 |      6.973/6.757 |    1.344/1.825 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a2_a_q0`  | `policy:previous`            |       2.231 |       1.962 |   1.137 |      6.991/6.746 |    0.908/0.949 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a2_a_q1`  | `audit_selected`             |       4.159 |       4.065 |   1.023 |      6.744/6.759 |    1.314/1.296 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a2_a_q1`  | `grid512_box`                |       4.019 |       3.989 |   1.008 |      2.583/2.609 |    1.231/1.204 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a2_a_q1`  | `guard512_to256_p512_f64`    |       4.139 |       4.072 |   1.017 |      6.742/6.765 |    1.315/1.293 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a2_a_q1`  | `policy:extended`            |       4.139 |       4.072 |   1.017 |      6.742/6.765 |    1.315/1.293 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.0001_a2_a_q1`  | `policy:previous`            |       4.159 |       4.065 |   1.023 |      6.744/6.759 |    1.314/1.296 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a0_a_q0`     | `audit_selected`             |       1.260 |       1.242 |   1.014 |      6.325/6.314 |    0.758/0.692 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a0_a_q0`     | `grid64_box`                 |       1.161 |       1.139 |   1.019 |      1.943/1.936 |    0.666/0.596 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a0_a_q0`     | `policy:extended`            |       1.087 |       1.063 |   1.023 |      6.291/6.332 |    0.775/0.706 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a0_a_q0`     | `policy:previous`            |       1.260 |       1.242 |   1.014 |      6.325/6.314 |    0.758/0.692 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a0_a_q0`     | `template4_grid64_box_o128`  |       1.087 |       1.063 |   1.023 |      6.291/6.332 |    0.775/0.706 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a0_a_q1`     | `audit_selected`             |       1.001 |       1.016 |   0.985 |      6.348/6.406 |    0.825/0.810 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a0_a_q1`     | `grid128_box`                |       0.917 |       0.897 |   1.023 |      1.971/1.966 |    0.735/0.713 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a0_a_q1`     | `policy:extended`            |       0.817 |       0.804 |   1.017 |      6.309/6.360 |    1.035/1.011 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a0_a_q1`     | `policy:previous`            |       1.001 |       1.016 |   0.985 |      6.348/6.406 |    0.825/0.810 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a0_a_q1`     | `template4_grid128_box_o128` |       0.817 |       0.804 |   1.017 |      6.309/6.360 |    1.035/1.011 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_a_q0`     | `audit_selected`             |       2.529 |       2.546 |   0.993 |      5.864/5.905 |    0.878/0.817 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_a_q0`     | `grid64_box`                 |       1.239 |       1.245 |   0.995 |      1.568/1.547 |    0.713/0.696 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_a_q0`     | `policy:extended`            |       1.336 |       1.280 |   1.044 |      5.861/5.867 |    0.862/0.822 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_a_q0`     | `policy:previous`            |       2.529 |       2.546 |   0.993 |      5.864/5.905 |    0.878/0.817 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_a_q0`     | `template4_grid64_box_o128`  |       1.336 |       1.280 |   1.044 |      5.861/5.867 |    0.862/0.822 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_a_q1`     | `audit_selected`             |       1.300 |       1.266 |   1.028 |      5.930/5.933 |    0.781/0.766 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_a_q1`     | `grid128_box`                |       1.178 |       1.147 |   1.027 |      1.542/1.578 |    0.694/0.675 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_a_q1`     | `policy:extended`            |       1.099 |       1.069 |   1.028 |      5.898/5.961 |    0.990/0.967 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_a_q1`     | `policy:previous`            |       1.300 |       1.266 |   1.028 |      5.930/5.933 |    0.781/0.766 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_a_q1`     | `template4_grid128_box_o128` |       1.099 |       1.069 |   1.028 |      5.898/5.961 |    0.990/0.967 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_mn_q1`    | `audit_selected`             |       3.555 |       3.634 |   0.978 |      3.887/4.071 |    0.740/0.724 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_mn_q1`    | `grid128_box`                |       5.133 |       5.264 |   0.975 |      1.626/1.634 |    0.704/0.680 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_mn_q1`    | `policy:extended`            |       1.999 |       2.028 |   0.986 |      5.976/6.013 |    1.063/0.978 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_mn_q1`    | `policy:previous`            |       3.555 |       3.634 |   0.978 |      3.887/4.071 |    0.740/0.724 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_mn_q1`    | `template4_grid128_box_o128` |       1.999 |       2.028 |   0.986 |      5.976/6.013 |    1.063/0.978 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_mx_q1`    | `audit_selected`             |       3.029 |       3.016 |   1.004 |      4.001/3.921 |    0.797/0.782 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_mx_q1`    | `grid128_box`                |       1.483 |       1.434 |   1.035 |      1.639/1.630 |    0.757/0.737 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_mx_q1`    | `policy:extended`            |       1.442 |       1.408 |   1.025 |      5.990/5.995 |    1.117/1.031 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_mx_q1`    | `policy:previous`            |       3.029 |       3.016 |   1.004 |      4.001/3.921 |    0.797/0.782 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a1_mx_q1`    | `template4_grid128_box_o128` |       1.442 |       1.408 |   1.025 |      5.990/5.995 |    1.117/1.031 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a2_a_q0`     | `audit_selected`             |       3.007 |       2.840 |   1.059 |      6.727/6.754 |    0.936/0.916 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a2_a_q0`     | `grid512_box`                |      10.118 |       9.406 |   1.076 |      2.605/2.611 |    1.290/1.261 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a2_a_q0`     | `guard512_to256_p512_f64`    |      10.918 |      10.074 |   1.084 |      6.806/6.804 |    1.609/1.541 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a2_a_q0`     | `policy:extended`            |      10.918 |      10.074 |   1.084 |      6.806/6.804 |    1.609/1.541 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a2_a_q0`     | `policy:previous`            |       3.007 |       2.840 |   1.059 |      6.727/6.754 |    0.936/0.916 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a2_a_q1`     | `audit_selected`             |       3.598 |       3.501 |   1.028 |      6.790/6.816 |    1.384/1.366 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a2_a_q1`     | `grid512_box`                |       3.459 |       3.402 |   1.017 |      2.594/2.603 |    1.300/1.278 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a2_a_q1`     | `guard512_to256_p512_f64`    |       3.601 |       3.513 |   1.025 |      6.790/6.810 |    1.383/1.366 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a2_a_q1`     | `policy:extended`            |       3.601 |       3.513 |   1.025 |      6.790/6.810 |    1.383/1.366 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_medium_j0.1_a2_a_q1`     | `policy:previous`            |       3.598 |       3.501 |   1.028 |      6.790/6.816 |    1.384/1.366 | {'completed': 1} / {'completed': 1} |

## jitter_rgb_fallback_full

[Inputs and order recipes](results/precision_jitter_jitter_rgb_fallback_full_cases.json).

| Input                                     | Candidate                 | Float64 hot | Float32 hot | Speedup | First call 64/32 | Peak GiB 64/32 | Outcomes 64/32                      |
| ----------------------------------------- | ------------------------- | ----------: | ----------: | ------: | ---------------: | -------------: | ----------------------------------- |
| `precision_jitter_jitter_rgb_fallback_00` | `audit_selected`          |      58.525 |      58.701 |   0.997 |      6.785/6.885 |    4.785/4.621 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_rgb_fallback_00` | `grid128_box`             |      56.454 |      55.707 |   1.013 |      2.558/2.529 |    4.593/4.019 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_rgb_fallback_00` | `grid256_box`             |      45.147 |      44.725 |   1.009 |      2.661/2.543 |    4.280/4.081 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_rgb_fallback_00` | `guard512_to256_p512_f64` |      58.911 |      58.544 |   1.006 |      6.897/6.754 |    4.809/4.627 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_rgb_fallback_00` | `policy:extended_fine`    |      58.911 |      58.544 |   1.006 |      6.897/6.754 |    4.809/4.627 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_rgb_fallback_00` | `policy:retain`           |      58.525 |      58.701 |   0.997 |      6.785/6.885 |    4.785/4.621 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_rgb_fallback_01` | `audit_selected`          |      38.103 |      39.908 |   0.955 |      7.080/7.018 |    5.646/5.878 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_rgb_fallback_01` | `grid128_box`             |      27.581 |      27.187 |   1.014 |      2.664/2.681 |    5.481/5.284 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_rgb_fallback_01` | `grid256_box`             |      26.802 |      25.471 |   1.052 |      2.782/2.701 |    5.544/5.345 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_rgb_fallback_01` | `guard512_to256_p512_f64` |      40.077 |      38.903 |   1.030 |      7.050/7.134 |    6.389/6.057 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_rgb_fallback_01` | `policy:extended_fine`    |      40.077 |      38.903 |   1.030 |      7.050/7.134 |    6.389/6.057 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_rgb_fallback_01` | `policy:retain`           |      38.103 |      39.908 |   0.955 |      7.080/7.018 |    5.646/5.878 | {'completed': 1} / {'completed': 1} |

## jitter_rgb_guard256_full

[Inputs and order recipes](results/precision_jitter_jitter_rgb_guard256_full_cases.json).

| Input                                     | Candidate                 | Float64 hot | Float32 hot | Speedup | First call 64/32 | Peak GiB 64/32 | Outcomes 64/32                      |
| ----------------------------------------- | ------------------------- | ----------: | ----------: | ------: | ---------------: | -------------: | ----------------------------------- |
| `precision_jitter_jitter_rgb_guard256_00` | `grid256_box`             |      46.220 |      45.489 |   1.016 |      2.775/2.648 |    4.656/4.082 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_rgb_guard256_00` | `guard256_to256_p512_f64` |      48.196 |      46.519 |   1.036 |      6.887/6.896 |    4.404/4.184 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_rgb_guard256_00` | `policy:coarse`           |      48.196 |      46.519 |   1.036 |      6.887/6.896 |    4.404/4.184 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_rgb_guard256_01` | `grid256_box`             |      25.629 |      23.893 |   1.073 |      2.660/2.801 |    5.146/5.348 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_rgb_guard256_01` | `guard256_to256_p512_f64` |      32.282 |      33.134 |   0.974 |      7.103/7.165 |    5.939/5.615 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_jitter_rgb_guard256_01` | `policy:coarse`           |      32.282 |      33.134 |   0.974 |      7.103/7.165 |    5.939/5.615 | {'completed': 1} / {'completed': 1} |

## medium

[Inputs and order recipes](results/precision_jitter_medium_cases.json).

| Input                                    | Candidate                    | Float64 hot | Float32 hot | Speedup | First call 64/32 | Peak GiB 64/32 | Outcomes 64/32                      |
| ---------------------------------------- | ---------------------------- | ----------: | ----------: | ------: | ---------------: | -------------: | ----------------------------------- |
| `precision_jitter_medium_cd1_a0_a_q0`    | `audit_guard128_adaptive`    |       0.872 |       0.888 |   0.981 |      6.767/6.797 |    0.802/0.731 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a0_a_q0`    | `audit_guard64_tight`        |       0.828 |       0.840 |   0.985 |      4.770/4.792 |    0.737/0.667 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a0_a_q0`    | `audit_selected`             |       0.825 |       0.830 |   0.994 |      6.780/6.789 |    0.790/0.724 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a0_a_q1`    | `audit_guard128_tight`       |       0.803 |       0.792 |   1.014 |      4.608/4.655 |    0.811/0.790 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a0_a_q1`    | `audit_guard256_adaptive`    |       1.263 |       1.211 |   1.044 |      6.603/6.638 |    1.112/1.093 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a0_a_q1`    | `audit_selected`             |       0.804 |       0.788 |   1.020 |      6.572/6.774 |    1.050/1.028 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_a_q0`    | `audit_guard128_adaptive`    |       3.504 |       2.293 |   1.529 |      6.355/6.158 |    0.944/0.831 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_a_q0`    | `audit_guard64_tight`        |       3.891 |       2.781 |   1.399 |      4.305/4.472 |    0.970/0.804 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_a_q0`    | `audit_selected`             |       3.300 |       2.318 |   1.423 |      6.332/6.382 |    0.936/0.822 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_a_q1`    | `audit_guard128_tight`       |       3.286 |       2.934 |   1.120 |      4.409/4.547 |    1.504/1.477 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_a_q1`    | `audit_guard256_adaptive`    |       2.575 |       2.506 |   1.027 |      6.466/6.601 |    1.673/1.589 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_a_q1`    | `audit_selected`             |       2.592 |       2.430 |   1.067 |      6.457/6.850 |    1.620/1.536 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_md_q0`   | `audit_guard128_adaptive`    |       3.984 |       3.946 |   1.010 |      6.350/6.326 |    0.877/0.766 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_md_q0`   | `audit_guard64_tight`        |       2.101 |       2.030 |   1.035 |      4.370/4.384 |    0.903/0.733 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_md_q0`   | `audit_selected`             |       1.987 |       2.000 |   0.993 |      6.271/6.316 |    0.843/0.758 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_md_q1`   | `audit_guard128_tight`       |       2.659 |       2.549 |   1.043 |      4.458/4.406 |    0.980/0.857 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_md_q1`   | `audit_guard256_adaptive`    |       2.753 |       2.736 |   1.006 |      6.398/6.371 |    1.188/1.106 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_md_q1`   | `audit_selected`             |       2.420 |       2.358 |   1.026 |      6.389/6.443 |    1.126/1.044 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mn_q0`   | `audit_guard128_adaptive`    |       3.298 |       2.833 |   1.164 |      6.273/6.284 |    0.896/0.829 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mn_q0`   | `audit_guard64_tight`        |       2.985 |       2.415 |   1.236 |      4.288/4.354 |    0.926/0.804 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mn_q0`   | `audit_selected`             |       2.724 |       2.243 |   1.215 |      6.248/6.293 |    0.896/0.828 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mn_q1`   | `audit_guard128_tight`       |      10.551 |       9.813 |   1.075 |      4.332/4.329 |    0.920/0.797 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mn_q1`   | `audit_guard256_adaptive`    |       8.878 |       8.364 |   1.061 |      6.269/6.334 |    1.124/1.040 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mn_q1`   | `audit_selected`             |       8.639 |       8.066 |   1.071 |      6.342/6.309 |    1.069/0.986 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mr_q0`   | `audit_guard128_adaptive`    |       4.220 |       4.037 |   1.045 |      6.423/6.453 |    0.998/0.931 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mr_q0`   | `audit_guard64_tight`        |       5.006 |       4.720 |   1.061 |      4.439/4.489 |    1.023/0.905 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mr_q0`   | `audit_selected`             |       3.579 |       3.796 |   0.943 |      6.449/6.462 |    0.991/0.923 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mr_q1`   | `audit_guard128_tight`       |       2.324 |       2.249 |   1.034 |      4.410/4.445 |    0.826/0.806 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mr_q1`   | `audit_guard256_adaptive`    |       3.335 |       3.517 |   0.948 |      6.365/6.578 |    1.185/1.105 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mr_q1`   | `audit_selected`             |       2.328 |       2.252 |   1.034 |      6.410/6.424 |    1.068/1.048 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mx_q0`   | `audit_guard128_adaptive`    |       3.210 |       3.206 |   1.001 |      6.329/6.357 |    0.882/0.768 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mx_q0`   | `audit_guard64_tight`        |       1.516 |       1.476 |   1.027 |      4.351/4.419 |    0.911/0.742 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mx_q0`   | `audit_selected`             |       1.485 |       1.483 |   1.001 |      6.372/6.336 |    0.826/0.749 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mx_q1`   | `audit_guard128_tight`       |       1.727 |       1.674 |   1.032 |      4.229/4.282 |    0.917/0.796 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mx_q1`   | `audit_guard256_adaptive`    |       1.652 |       1.606 |   1.029 |      6.200/6.239 |    1.122/1.039 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_mx_q1`   | `audit_selected`             |       1.705 |       1.679 |   1.015 |      6.202/6.247 |    1.068/0.985 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_x_q0`    | `audit_guard128_adaptive`    |       1.688 |       1.389 |   1.215 |      6.388/6.386 |    0.933/0.867 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_x_q0`    | `audit_guard64_tight`        |       1.459 |       1.184 |   1.232 |      4.397/4.404 |    0.959/0.840 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_x_q0`    | `audit_selected`             |       1.463 |       1.199 |   1.220 |      6.324/6.441 |    0.926/0.858 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_x_q1`    | `audit_guard128_tight`       |       1.373 |       1.227 |   1.119 |      4.612/4.395 |    0.751/0.732 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_x_q1`    | `audit_guard256_adaptive`    |       3.100 |       2.935 |   1.056 |      6.707/6.408 |    1.112/1.028 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a1_x_q1`    | `audit_selected`             |       1.361 |       1.234 |   1.103 |      6.789/6.362 |    0.995/0.975 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a2_a_q0`    | `audit_selected`             |       2.621 |       2.785 |   0.941 |      2.526/2.522 |    0.762/0.714 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a2_a_q0`    | `grid128_box`                |       3.534 |       3.593 |   0.984 |      2.610/2.575 |    0.786/0.769 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a2_a_q0`    | `grid512_box`                |      11.536 |      11.597 |   0.995 |      2.585/2.639 |    1.278/1.260 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a2_a_q1`    | `audit_selected`             |       1.055 |       1.066 |   0.990 |      4.585/4.546 |    1.324/1.303 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a2_a_q1`    | `grid512_box`                |       1.283 |       1.294 |   0.991 |      2.571/2.591 |    1.262/1.244 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd1_a2_a_q1`    | `spread_tie`                 |       2.837 |       2.831 |   1.002 |      2.907/3.032 |    0.837/0.792 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a0_a_q0`    | `adaptive128_32`             |       2.766 |       2.767 |   1.000 |      4.150/4.188 |    0.713/0.650 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a0_a_q0`    | `audit_selected`             |       1.145 |       1.164 |   0.983 |      6.252/6.262 |    0.824/0.740 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a0_a_q0`    | `template4_grid128_box_o128` |       2.891 |       2.903 |   0.996 |      6.275/6.256 |    0.869/0.753 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a0_a_q1`    | `adaptive256_32`             |       1.909 |       1.936 |   0.986 |      4.344/4.381 |    0.941/0.923 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a0_a_q1`    | `audit_selected`             |       0.752 |       0.736 |   1.021 |      6.549/6.568 |    1.043/1.021 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a0_a_q1`    | `template4_grid256_box_o128` |       1.027 |       0.981 |   1.047 |      6.484/6.554 |    1.103/1.080 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_a_q0`    | `adaptive128_32`             |       3.776 |       3.761 |   1.004 |      3.801/3.838 |    0.850/0.834 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_a_q0`    | `audit_selected`             |       2.893 |       2.703 |   1.070 |      5.907/5.919 |    0.986/0.917 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_a_q0`    | `template4_grid128_box_o128` |       3.587 |       2.882 |   1.245 |      5.882/5.924 |    0.994/0.922 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_a_q1`    | `adaptive256_32`             |       3.700 |       3.650 |   1.014 |      3.862/4.004 |    0.969/0.950 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_a_q1`    | `audit_selected`             |       1.565 |       1.654 |   0.947 |      5.924/6.070 |    1.060/1.040 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_a_q1`    | `template4_grid256_box_o128` |       2.367 |       2.509 |   0.944 |      5.951/6.200 |    1.177/1.095 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_md_q0`   | `adaptive128_32`             |       3.164 |       3.180 |   0.995 |      4.095/4.133 |    0.756/0.741 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_md_q0`   | `audit_selected`             |       1.914 |       1.891 |   1.012 |      6.251/6.390 |    0.883/0.826 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_md_q0`   | `template4_grid128_box_o128` |       2.137 |       2.122 |   1.007 |      6.257/6.284 |    0.895/0.826 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_md_q1`   | `adaptive256_32`             |       2.941 |       2.916 |   1.009 |      4.129/4.163 |    0.958/0.937 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_md_q1`   | `audit_selected`             |       1.914 |       1.800 |   1.063 |      6.227/6.246 |    1.113/1.029 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_md_q1`   | `template4_grid256_box_o128` |       2.089 |       1.882 |   1.110 |      6.241/6.273 |    1.166/1.083 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mn_q0`   | `adaptive128_32`             |       2.833 |       2.810 |   1.008 |      3.952/3.947 |    0.789/0.772 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mn_q0`   | `audit_selected`             |       1.611 |       1.508 |   1.068 |      6.039/6.068 |    0.923/0.855 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mn_q0`   | `template4_grid128_box_o128` |       1.763 |       1.789 |   0.986 |      6.053/6.019 |    0.930/0.861 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mn_q1`   | `adaptive256_32`             |       3.306 |       3.286 |   1.006 |      3.880/3.919 |    0.897/0.879 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mn_q1`   | `audit_selected`             |       1.470 |       1.514 |   0.971 |      5.991/5.960 |    1.050/0.967 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mn_q1`   | `template4_grid256_box_o128` |       2.881 |       2.822 |   1.021 |      5.990/5.977 |    1.107/1.022 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mr_q0`   | `adaptive128_32`             |       4.640 |       4.589 |   1.011 |      3.887/3.898 |    1.434/1.373 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mr_q0`   | `audit_selected`             |       3.636 |       3.456 |   1.052 |      6.025/5.938 |    1.549/1.433 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mr_q0`   | `template4_grid128_box_o128` |       3.507 |       3.378 |   1.038 |      5.935/5.986 |    1.557/1.441 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mr_q1`   | `adaptive256_32`             |       4.242 |       4.218 |   1.006 |      3.895/3.943 |    1.014/0.995 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mr_q1`   | `audit_selected`             |       2.144 |       2.101 |   1.021 |      5.968/6.001 |    1.123/1.104 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mr_q1`   | `template4_grid256_box_o128` |       3.402 |       3.359 |   1.013 |      5.971/6.016 |    1.233/1.150 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mx_q0`   | `adaptive128_32`             |       3.189 |       3.131 |   1.019 |      3.871/3.940 |    0.808/0.792 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mx_q0`   | `audit_selected`             |       1.407 |       1.344 |   1.047 |      6.061/6.007 |    0.874/0.844 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mx_q0`   | `template4_grid128_box_o128` |       3.294 |       3.236 |   1.018 |      6.048/5.972 |    0.926/0.858 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mx_q1`   | `adaptive256_32`             |       3.643 |       3.654 |   0.997 |      3.896/3.960 |    0.957/0.936 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mx_q1`   | `audit_selected`             |       3.020 |       2.933 |   1.030 |      6.013/5.996 |    1.110/1.029 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_mx_q1`   | `template4_grid256_box_o128` |       3.447 |       3.274 |   1.053 |      6.004/5.992 |    1.163/1.083 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_x_q0`    | `adaptive128_32`             |       2.874 |       2.655 |   1.082 |      3.937/3.948 |    0.739/0.675 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_x_q0`    | `audit_selected`             |       1.668 |       1.458 |   1.144 |      5.974/5.975 |    0.868/0.755 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_x_q0`    | `template4_grid128_box_o128` |       1.711 |       1.466 |   1.167 |      5.985/5.998 |    0.879/0.763 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_x_q1`    | `adaptive256_32`             |       2.634 |       2.600 |   1.013 |      3.975/4.070 |    0.964/0.945 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_x_q1`    | `audit_selected`             |       1.358 |       1.316 |   1.032 |      6.062/6.136 |    1.124/1.039 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a1_x_q1`    | `template4_grid256_box_o128` |       1.474 |       1.509 |   0.976 |      6.091/6.143 |    1.187/1.102 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a2_a_q0`    | `audit_selected`             |       0.662 |       0.736 |   0.899 |      2.427/2.433 |    0.697/0.628 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a2_a_q0`    | `grid128_box`                |       1.011 |       1.087 |   0.931 |      2.545/2.552 |    0.758/0.683 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a2_a_q0`    | `grid512_box`                |       4.702 |       4.978 |   0.945 |      2.605/2.602 |    1.250/1.174 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a2_a_q1`    | `audit_selected`             |       1.379 |       1.296 |   1.064 |      7.181/6.809 |    1.951/1.933 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a2_a_q1`    | `grid512_box`                |       1.325 |       1.237 |   1.071 |      2.764/2.688 |    1.874/1.846 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cd2_a2_a_q1`    | `spread_tie`                 |       3.867 |       3.723 |   1.039 |      3.055/3.062 |    1.356/1.403 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a0_a_q0`  | `audit_guard128_adaptive`    |       0.903 |       0.844 |   1.070 |      6.560/6.567 |    0.850/0.831 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a0_a_q0`  | `audit_guard64_tight`        |       0.729 |       0.662 |   1.101 |      4.611/4.623 |    0.787/0.767 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a0_a_q0`  | `audit_selected`             |       0.714 |       0.664 |   1.075 |      6.554/6.546 |    0.845/0.822 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a0_a_q1`  | `audit_guard128_tight`       |       0.918 |       0.888 |   1.033 |      4.649/4.775 |    0.740/0.719 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a0_a_q1`  | `audit_guard256_adaptive`    |       2.219 |       2.152 |   1.031 |      6.740/6.643 |    1.117/1.033 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a0_a_q1`  | `audit_selected`             |       0.906 |       0.915 |   0.990 |      6.625/6.795 |    0.981/0.959 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_a_q0`  | `audit_guard128_adaptive`    |       3.404 |       3.371 |   1.010 |      6.157/6.211 |    0.993/0.926 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_a_q0`  | `audit_guard64_tight`        |       1.715 |       1.694 |   1.012 |      4.203/4.263 |    0.887/0.867 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_a_q0`  | `audit_selected`             |       1.705 |       1.728 |   0.987 |      6.204/6.213 |    0.937/0.918 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_a_q1`  | `audit_guard128_tight`       |       3.824 |       3.319 |   1.152 |      4.229/4.242 |    1.031/0.912 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_a_q1`  | `audit_guard256_adaptive`    |       3.088 |       3.038 |   1.016 |      6.226/6.186 |    1.235/1.148 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_a_q1`  | `audit_selected`             |       3.107 |       2.990 |   1.039 |      6.186/6.220 |    1.181/1.093 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_md_q0` | `audit_guard128_adaptive`    |       1.749 |       2.295 |   0.762 |      6.437/6.398 |    0.879/0.776 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_md_q0` | `audit_guard64_tight`        |       1.585 |       2.021 |   0.784 |      4.455/4.612 |    0.914/0.743 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_md_q0` | `audit_selected`             |       1.678 |       2.408 |   0.697 |      6.359/6.713 |    0.869/0.769 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_md_q1` | `audit_guard128_adaptive`    |       1.815 |       1.817 |   0.999 |      6.612/6.538 |    1.130/1.046 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_md_q1` | `audit_guard256_adaptive`    |       1.904 |       1.930 |   0.987 |      6.624/6.731 |    1.192/1.109 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_md_q1` | `audit_selected`             |       1.831 |       1.762 |   1.039 |      4.562/4.426 |    0.986/0.865 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mn_q0` | `audit_guard128_adaptive`    |       2.135 |       1.918 |   1.113 |      6.786/6.285 |    0.899/0.832 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mn_q0` | `audit_guard64_tight`        |       1.381 |       1.385 |   0.998 |      4.353/4.378 |    0.933/0.813 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mn_q0` | `audit_selected`             |       1.464 |       1.439 |   1.017 |      6.321/6.329 |    0.889/0.831 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mn_q1` | `audit_guard128_adaptive`    |       2.233 |       1.961 |   1.139 |      6.251/6.354 |    1.116/1.032 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mn_q1` | `audit_guard256_adaptive`    |       2.089 |       1.895 |   1.103 |      6.279/6.270 |    1.170/1.086 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mn_q1` | `audit_selected`             |       2.633 |       1.704 |   1.546 |      4.304/4.390 |    0.968/0.850 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mr_q0` | `audit_guard128_adaptive`    |       2.483 |       2.865 |   0.867 |      6.260/6.279 |    0.950/0.834 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mr_q0` | `audit_guard64_tight`        |       2.711 |       3.015 |   0.899 |      4.284/4.345 |    0.975/0.808 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mr_q0` | `audit_selected`             |       2.830 |       2.948 |   0.960 |      6.261/6.270 |    0.943/0.826 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mr_q1` | `audit_guard128_tight`       |       3.347 |       3.212 |   1.042 |      4.342/4.419 |    1.504/1.481 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mr_q1` | `audit_guard256_adaptive`    |       2.920 |       2.807 |   1.040 |      6.282/6.381 |    1.678/1.594 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mr_q1` | `audit_selected`             |       2.824 |       2.811 |   1.005 |      6.322/6.306 |    1.622/1.537 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mx_q0` | `audit_guard128_adaptive`    |       2.625 |       2.293 |   1.145 |      6.151/6.188 |    1.498/1.384 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mx_q0` | `audit_guard64_tight`        |       1.955 |       2.257 |   0.866 |      4.199/4.250 |    1.436/1.360 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mx_q0` | `audit_selected`             |       2.163 |       2.288 |   0.945 |      6.140/6.178 |    1.491/1.377 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mx_q1` | `audit_guard128_adaptive`    |       1.525 |       1.443 |   1.057 |      6.504/6.521 |    1.114/1.030 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mx_q1` | `audit_guard256_adaptive`    |       2.671 |       2.513 |   1.063 |      6.505/6.360 |    1.176/1.092 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_mx_q1` | `audit_selected`             |       1.513 |       1.496 |   1.011 |      4.477/4.545 |    0.972/0.850 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_x_q0`  | `audit_guard128_adaptive`    |       1.698 |       1.713 |   0.991 |      6.531/6.554 |    0.893/0.827 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_x_q0`  | `audit_guard64_tight`        |       1.252 |       1.255 |   0.998 |      4.523/4.570 |    0.770/0.750 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_x_q0`  | `audit_selected`             |       1.230 |       1.248 |   0.986 |      6.535/6.648 |    0.825/0.805 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_x_q1`  | `audit_guard128_adaptive`    |       1.235 |       1.208 |   1.023 |      6.438/6.450 |    1.067/0.984 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_x_q1`  | `audit_guard256_adaptive`    |       1.309 |       1.302 |   1.005 |      6.424/6.457 |    1.122/1.039 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a1_x_q1`  | `audit_selected`             |       1.155 |       1.142 |   1.012 |      4.431/4.496 |    0.920/0.798 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a2_a_q0`  | `audit_selected`             |       1.980 |       2.315 |   0.855 |      2.649/2.662 |    0.696/0.633 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a2_a_q0`  | `grid128_box`                |       2.466 |       2.428 |   1.015 |      2.737/2.682 |    0.741/0.669 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a2_a_q0`  | `grid512_box`                |      11.378 |      11.343 |   1.003 |      2.803/2.772 |    1.725/1.165 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a2_a_q1`  | `audit_selected`             |       1.324 |       1.321 |   1.002 |      4.672/4.688 |    1.273/1.253 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a2_a_q1`  | `grid512_box`                |       1.385 |       1.366 |   1.014 |      2.701/2.715 |    1.229/1.214 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_medium_cdinf_a2_a_q1`  | `spread_tie`                 |       3.656 |       3.463 |   1.056 |      2.995/3.015 |    0.789/0.743 | {'completed': 1} / {'completed': 1} |

## native

[Inputs and order recipes](results/precision_jitter_native_cases.json).

| Input                              | Candidate                    | Float64 hot | Float32 hot | Speedup | First call 64/32 | Peak GiB 64/32 | Outcomes 64/32                      |
| ---------------------------------- | ---------------------------- | ----------: | ----------: | ------: | ---------------: | -------------: | ----------------------------------- |
| `precision_jitter_native_00_a0_q0` | `audit_selected`             |       9.297 |       9.183 |   1.012 |      6.323/6.444 |    4.241/3.173 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_00_a0_q0` | `template4_grid128_box_o128` |      17.390 |      17.209 |   1.011 |      6.254/6.296 |    4.623/3.597 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_04_a1_q0` | `audit_selected`             |      12.120 |      11.611 |   1.044 |      5.938/5.947 |    4.366/3.174 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_04_a1_q0` | `template4_grid128_box_o128` |      20.456 |      22.379 |   0.914 |      5.917/6.192 |    4.649/3.623 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_06_a2_q0` | `audit_selected`             |      33.505 |      31.606 |   1.060 |      2.408/2.430 |    4.247/3.054 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_06_a2_q0` | `grid128_box`                |      55.554 |      53.743 |   1.034 |      2.513/2.522 |    4.390/3.190 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_09_a0_q1` | `audit_selected`             |       8.624 |       8.294 |   1.040 |      6.331/6.296 |    5.201/3.819 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_09_a0_q1` | `template4_grid256_box_o128` |       8.054 |       7.542 |   1.068 |      6.301/6.574 |    5.246/3.881 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_11_a1_q1` | `audit_selected`             |      18.001 |      17.167 |   1.049 |      5.890/5.997 |    5.400/3.977 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_11_a1_q1` | `template4_grid256_box_o128` |      22.317 |      19.188 |   1.163 |      5.977/5.995 |    5.331/4.027 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_12_a1_q1` | `audit_selected`             |      18.865 |      18.219 |   1.035 |      6.393/6.079 |    4.859/3.779 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_12_a1_q1` | `template4_grid256_box_o128` |      21.088 |      20.730 |   1.017 |      6.050/6.112 |    4.919/3.843 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_17_a1_q1` | `audit_guard128_tight`       |     300.825 |     333.258 |   0.903 |      4.411/4.438 |    6.023/4.829 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_17_a1_q1` | `audit_selected`             |     173.919 |     173.998 |   1.000 |      6.515/6.432 |    5.539/4.466 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_18_a1_q1` | `audit_guard128_adaptive`    |     123.606 |     132.591 |   0.932 |      6.338/6.334 |    4.653/4.067 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_18_a1_q1` | `audit_selected`             |      43.831 |      41.200 |   1.064 |      4.369/4.395 |    6.023/4.393 | {'completed': 1} / {'completed': 1} |

## native_additive

[Inputs and order recipes](results/precision_jitter_native_additive_cases.json).

| Input                                       | Candidate        | Float64 hot | Float32 hot | Speedup | First call 64/32 | Peak GiB 64/32 | Outcomes 64/32                      |
| ------------------------------------------- | ---------------- | ----------: | ----------: | ------: | ---------------: | -------------: | ----------------------------------- |
| `precision_jitter_native_additive_14_a2_q1` | `audit_selected` |      51.054 |      50.806 |   1.005 |      6.913/6.930 |    4.982/3.797 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_additive_14_a2_q1` | `grid512_box`    |      50.052 |      49.598 |   1.009 |      2.674/2.690 |    4.890/3.694 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_additive_15_a2_q1` | `audit_selected` |      13.113 |      11.818 |   1.110 |      6.955/6.885 |    5.933/4.442 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_additive_15_a2_q1` | `grid512_box`    |      11.108 |      11.231 |   0.989 |      2.685/2.711 |    5.846/4.338 | {'completed': 1} / {'completed': 1} |

## native_extremes

[Inputs and order recipes](results/precision_jitter_native_extremes_cases.json).

| Input                                       | Candidate                    | Float64 hot | Float32 hot | Speedup | First call 64/32 | Peak GiB 64/32 | Outcomes 64/32                      |
| ------------------------------------------- | ---------------------------- | ----------: | ----------: | ------: | ---------------: | -------------: | ----------------------------------- |
| `precision_jitter_native_extremes_01_a0_q0` | `audit_selected`             |      10.797 |       8.437 |   1.280 |      6.487/6.344 |    5.202/3.821 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_extremes_01_a0_q0` | `template4_grid128_box_o128` |       8.736 |       7.952 |   1.099 |      6.355/6.551 |    5.437/3.828 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_extremes_07_a2_q0` | `audit_selected`             |       5.420 |       7.882 |   0.688 |      2.612/2.524 |    4.712/3.265 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_extremes_07_a2_q0` | `grid128_box`                |       9.780 |      11.745 |   0.833 |      2.624/2.604 |    4.843/3.330 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_extremes_16_a0_q0` | `audit_guard64_tight`        |      10.129 |       6.029 |   1.680 |      4.689/4.787 |    7.266/8.432 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_native_extremes_16_a0_q0` | `audit_selected`             |      10.280 |       6.231 |   1.650 |      6.642/6.702 |    9.014/6.724 | {'completed': 1} / {'completed': 1} |

## palettes

[Inputs and order recipes](results/precision_jitter_palettes_cases.json).

| Input                               | Candidate        | Float64 hot | Float32 hot | Speedup | First call 64/32 | Peak GiB 64/32 | Outcomes 64/32        |
| ----------------------------------- | ---------------- | ----------: | ----------: | ------: | ---------------: | -------------: | --------------------- |
| `precision_jitter_palette_00_a0_q0` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_00_a0_q0` | `spread_tie`     |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_00_a1_q1` | `adaptive128_32` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_00_a1_q1` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_00_a2_q0` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_00_a2_q0` | `spread_tie`     |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_01_a0_q1` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_01_a0_q1` | `spread_tie`     |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_01_a1_q0` | `adaptive128_32` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_01_a1_q0` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_01_a2_q1` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_01_a2_q1` | `spread_tie`     |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_02_a0_q0` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_02_a0_q0` | `spread_tie`     |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_02_a1_q1` | `adaptive128_32` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_02_a1_q1` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_02_a2_q0` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_02_a2_q0` | `spread_tie`     |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_03_a0_q1` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_03_a0_q1` | `spread_tie`     |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_03_a1_q0` | `adaptive128_32` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_03_a1_q0` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_03_a2_q1` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_03_a2_q1` | `spread_tie`     |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_04_a0_q0` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_04_a0_q0` | `spread_tie`     |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_04_a1_q1` | `adaptive128_32` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_04_a1_q1` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_04_a2_q0` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_04_a2_q0` | `spread_tie`     |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_05_a0_q1` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_05_a0_q1` | `spread_tie`     |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_05_a1_q0` | `adaptive128_32` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_05_a1_q0` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_05_a2_q1` | `audit_selected` |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |
| `precision_jitter_palette_05_a2_q1` | `spread_tie`     |           — |           — |       — |              —/— |            —/— | unstarted / unstarted |

## palettes_repaired

[Inputs and order recipes](results/precision_jitter_palettes_repaired_cases.json).

| Input                                         | Candidate         | Float64 hot | Float32 hot | Speedup | First call 64/32 | Peak GiB 64/32 | Outcomes 64/32                      |
| --------------------------------------------- | ----------------- | ----------: | ----------: | ------: | ---------------: | -------------: | ----------------------------------- |
| `precision_jitter_palettes_repaired_00_a0_q0` | `audit_selected`  |       0.007 |       0.007 |   0.969 |      6.651/6.662 |    0.307/0.303 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_palettes_repaired_00_a0_q0` | `precision_brute` |       0.009 |       0.010 |   0.905 |      1.469/1.623 |    0.153/0.153 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_palettes_repaired_01_a2_q1` | `audit_selected`  |       0.066 |       0.063 |   1.059 |      7.072/7.098 |    0.787/0.786 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_palettes_repaired_01_a2_q1` | `precision_brute` |       0.026 |       0.026 |   0.999 |      2.013/2.013 |    0.168/0.167 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_palettes_repaired_02_a1_q1` | `audit_selected`  |       0.002 |       0.002 |   0.916 |      3.972/4.075 |    0.239/0.239 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_palettes_repaired_02_a1_q1` | `precision_brute` |       0.009 |       0.010 |   0.955 |      0.969/0.973 |    0.151/0.151 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_palettes_repaired_03_a1_q0` | `audit_selected`  |       0.006 |       0.004 |   1.263 |      2.380/4.176 |    0.171/0.238 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_palettes_repaired_03_a1_q0` | `precision_brute` |       0.010 |       0.011 |   0.931 |      1.041/1.047 |    0.154/0.153 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_palettes_repaired_04_a2_q0` | `audit_selected`  |       0.025 |       0.025 |   0.984 |      7.052/4.662 |    0.357/0.285 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_palettes_repaired_04_a2_q0` | `precision_brute` |       0.025 |       0.025 |   1.002 |      2.008/2.009 |    0.163/0.164 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_palettes_repaired_05_a0_q1` | `audit_selected`  |       0.004 |       0.004 |   1.047 |      2.736/2.653 |    0.171/0.170 | {'completed': 1} / {'completed': 1} |
| `precision_jitter_palettes_repaired_05_a0_q1` | `precision_brute` |       0.009 |       0.009 |   0.924 |      1.404/1.409 |    0.152/0.151 | {'completed': 1} / {'completed': 1} |

## Unpaired precision inputs

These inputs test jitter or other coverage in one precision. They do not establish a dtype speedup. Status counts include censored or unstarted measurements; a hot time from only some repetitions is provisional.

| Input                                                      | Precision | Candidate                    | Hot seconds | Status counts    |
| ---------------------------------------------------------- | --------- | ---------------------------- | ----------: | ---------------- |
| `precision_jitter_jitter_medium_j1e-07_a0_a_q0_float64`    | float64   | `audit_selected`             |       1.324 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a0_a_q0_float64`    | float64   | `grid64_box`                 |       1.238 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a0_a_q0_float64`    | float64   | `template4_grid64_box_o128`  |       1.141 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a0_a_q1_float64`    | float64   | `audit_selected`             |       0.822 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a0_a_q1_float64`    | float64   | `grid128_box`                |       0.768 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a0_a_q1_float64`    | float64   | `template4_grid128_box_o128` |       0.755 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a1_a_q0_float64`    | float64   | `audit_selected`             |       2.499 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a1_a_q0_float64`    | float64   | `grid64_box`                 |       5.720 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a1_a_q0_float64`    | float64   | `template4_grid64_box_o128`  |       1.250 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a1_mn_q1_float64`   | float64   | `audit_selected`             |       3.104 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a1_mn_q1_float64`   | float64   | `grid128_box`                |       2.356 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a1_mn_q1_float64`   | float64   | `template4_grid128_box_o128` |       1.540 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a1_mx_q1_float64`   | float64   | `audit_selected`             |       2.714 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a1_mx_q1_float64`   | float64   | `grid128_box`                |       3.061 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a1_mx_q1_float64`   | float64   | `template4_grid128_box_o128` |       1.434 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a1_a_q1_float64`    | float64   | `audit_selected`             |       3.834 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a1_a_q1_float64`    | float64   | `grid128_box`                |      27.780 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a1_a_q1_float64`    | float64   | `template4_grid128_box_o128` |       2.803 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a2_a_q0_float64`    | float64   | `audit_selected`             |       1.470 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a2_a_q0_float64`    | float64   | `grid512_box`                |       5.108 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a2_a_q0_float64`    | float64   | `lattice_expand8`            |       0.553 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a2_a_q1_float64`    | float64   | `audit_selected`             |       1.315 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a2_a_q1_float64`    | float64   | `grid512_box`                |       1.278 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1e-07_a2_a_q1_float64`    | float64   | `guard512_to256_p512_f64`    |       1.298 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a0_a_q0_float64`  | float64   | `audit_selected`             |       0.930 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a0_a_q0_float64`  | float64   | `grid64_box`                 |       0.814 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a0_a_q0_float64`  | float64   | `template4_grid64_box_o128`  |       0.801 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a0_a_q1_float64`  | float64   | `audit_selected`             |       1.109 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a0_a_q1_float64`  | float64   | `grid128_box`                |       1.034 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a0_a_q1_float64`  | float64   | `template4_grid128_box_o128` |       0.977 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a1_a_q0_float64`  | float64   | `audit_selected`             |       1.479 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a1_a_q0_float64`  | float64   | `grid64_box`                 |       1.321 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a1_a_q0_float64`  | float64   | `template4_grid64_box_o128`  |       1.257 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a1_mn_q1_float64` | float64   | `audit_selected`             |       3.691 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a1_mn_q1_float64` | float64   | `grid128_box`                |      49.258 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a1_mn_q1_float64` | float64   | `template4_grid128_box_o128` |       2.983 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a1_mx_q1_float64` | float64   | `audit_selected`             |       2.684 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a1_mx_q1_float64` | float64   | `grid128_box`                |       9.759 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a1_mx_q1_float64` | float64   | `template4_grid128_box_o128` |       1.717 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a1_a_q1_float64`  | float64   | `audit_selected`             |       1.768 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a1_a_q1_float64`  | float64   | `grid128_box`                |       1.628 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a1_a_q1_float64`  | float64   | `template4_grid128_box_o128` |       1.556 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a2_a_q0_float64`  | float64   | `audit_selected`             |       4.185 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a2_a_q0_float64`  | float64   | `grid512_box`                |      19.495 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a2_a_q0_float64`  | float64   | `lattice_expand8`            |       1.391 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a2_a_q1_float64`  | float64   | `audit_selected`             |       1.302 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a2_a_q1_float64`  | float64   | `grid512_box`                |       1.243 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.2e-06_a2_a_q1_float64`  | float64   | `guard512_to256_p512_f64`    |       1.300 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a0_a_q0_float64`     | float64   | `audit_selected`             |       0.837 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a0_a_q0_float64`     | float64   | `grid64_box`                 |       0.774 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a0_a_q0_float64`     | float64   | `template4_grid64_box_o128`  |       0.721 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a0_a_q1_float64`     | float64   | `audit_selected`             |       1.208 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a0_a_q1_float64`     | float64   | `grid128_box`                |       1.118 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a0_a_q1_float64`     | float64   | `template4_grid128_box_o128` |       1.014 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a1_a_q0_float64`     | float64   | `audit_selected`             |       2.530 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a1_a_q0_float64`     | float64   | `grid64_box`                 |       1.721 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a1_a_q0_float64`     | float64   | `template4_grid64_box_o128`  |       1.307 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a1_mn_q1_float64`    | float64   | `audit_selected`             |       3.583 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a1_mn_q1_float64`    | float64   | `grid128_box`                |      16.915 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a1_mn_q1_float64`    | float64   | `template4_grid128_box_o128` |       2.487 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a1_mx_q1_float64`    | float64   | `audit_selected`             |       2.661 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a1_mx_q1_float64`    | float64   | `grid128_box`                |       2.274 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a1_mx_q1_float64`    | float64   | `template4_grid128_box_o128` |       1.373 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a1_a_q1_float64`     | float64   | `audit_selected`             |       2.907 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a1_a_q1_float64`     | float64   | `grid128_box`                |       7.684 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a1_a_q1_float64`     | float64   | `template4_grid128_box_o128` |       1.828 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a2_a_q0_float64`     | float64   | `audit_selected`             |       1.966 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a2_a_q0_float64`     | float64   | `grid512_box`                |       5.122 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a2_a_q0_float64`     | float64   | `guard512_to256_p512_f64`    |       5.351 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a2_a_q1_float64`     | float64   | `audit_selected`             |       3.359 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a2_a_q1_float64`     | float64   | `grid512_box`                |       3.252 | {'completed': 1} |
| `precision_jitter_jitter_medium_j0.01_a2_a_q1_float64`     | float64   | `guard512_to256_p512_f64`    |       3.365 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a0_a_q0_float64`      | float64   | `audit_selected`             |       1.083 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a0_a_q0_float64`      | float64   | `grid64_box`                 |       1.011 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a0_a_q0_float64`      | float64   | `template4_grid64_box_o128`  |       0.893 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a0_a_q1_float64`      | float64   | `audit_selected`             |       1.664 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a0_a_q1_float64`      | float64   | `grid128_box`                |       1.536 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a0_a_q1_float64`      | float64   | `template4_grid128_box_o128` |       1.577 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a1_a_q0_float64`      | float64   | `audit_selected`             |       1.322 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a1_a_q0_float64`      | float64   | `grid64_box`                 |       1.247 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a1_a_q0_float64`      | float64   | `template4_grid64_box_o128`  |       1.212 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a1_mn_q1_float64`     | float64   | `audit_selected`             |       3.403 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a1_mn_q1_float64`     | float64   | `grid128_box`                |       2.069 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a1_mn_q1_float64`     | float64   | `template4_grid128_box_o128` |       2.356 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a1_mx_q1_float64`     | float64   | `audit_selected`             |       3.384 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a1_mx_q1_float64`     | float64   | `grid128_box`                |       2.100 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a1_mx_q1_float64`     | float64   | `template4_grid128_box_o128` |       2.446 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a1_a_q1_float64`      | float64   | `audit_selected`             |       3.931 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a1_a_q1_float64`      | float64   | `grid128_box`                |       2.132 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a1_a_q1_float64`      | float64   | `template4_grid128_box_o128` |       2.067 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a2_a_q0_float64`      | float64   | `audit_selected`             |       4.625 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a2_a_q0_float64`      | float64   | `grid512_box`                |      18.294 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a2_a_q0_float64`      | float64   | `guard512_to256_p512_f64`    |      19.676 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a2_a_q1_float64`      | float64   | `audit_selected`             |       7.668 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a2_a_q1_float64`      | float64   | `grid512_box`                |       7.162 | {'completed': 1} |
| `precision_jitter_jitter_medium_j1.0_a2_a_q1_float64`      | float64   | `guard512_to256_p512_f64`    |       7.503 | {'completed': 1} |
| `precision_jitter_jitter_metric_cd1_a0_a_q0_float64`       | float64   | `audit_guard64_adaptive`     |       0.824 | {'completed': 1} |
| `precision_jitter_jitter_metric_cd1_a0_a_q0_float64`       | float64   | `audit_selected`             |       3.790 | {'completed': 1} |
| `precision_jitter_jitter_metric_cd1_a0_a_q1_float64`       | float64   | `audit_guard128_adaptive`    |       0.919 | {'completed': 1} |
| `precision_jitter_jitter_metric_cd1_a0_a_q1_float64`       | float64   | `audit_selected`             |       4.888 | {'completed': 1} |
| `precision_jitter_jitter_metric_cd1_a1_mx_q1_float64`      | float64   | `audit_guard128_adaptive`    |       1.429 | {'completed': 1} |
| `precision_jitter_jitter_metric_cd1_a1_mx_q1_float64`      | float64   | `audit_selected`             |       5.458 | {'completed': 1} |
| `precision_jitter_jitter_metric_cd1_a2_a_q0_float64`       | float64   | `audit_selected`             |       3.873 | {'completed': 1} |
| `precision_jitter_jitter_metric_cd1_a2_a_q0_float64`       | float64   | `audit_spreadguard512`       |       4.213 | {'completed': 1} |
| `precision_jitter_jitter_metric_cd1_a2_a_q1_float64`       | float64   | `audit_selected`             |       5.506 | {'completed': 1} |
| `precision_jitter_jitter_metric_cd1_a2_a_q1_float64`       | float64   | `audit_spreadguard512`       |       1.851 | {'completed': 1} |
| `precision_jitter_jitter_metric_cdinf_a0_a_q0_float64`     | float64   | `audit_guard64_adaptive`     |       0.945 | {'completed': 1} |
| `precision_jitter_jitter_metric_cdinf_a0_a_q0_float64`     | float64   | `audit_selected`             |       5.849 | {'completed': 1} |
| `precision_jitter_jitter_metric_cdinf_a0_a_q1_float64`     | float64   | `audit_guard128_adaptive`    |       0.889 | {'completed': 1} |
| `precision_jitter_jitter_metric_cdinf_a0_a_q1_float64`     | float64   | `audit_selected`             |       7.595 | {'completed': 1} |
| `precision_jitter_jitter_metric_cdinf_a1_mx_q1_float64`    | float64   | `audit_guard128_tight`       |       2.382 | {'completed': 1} |
| `precision_jitter_jitter_metric_cdinf_a1_mx_q1_float64`    | float64   | `audit_selected`             |       7.064 | {'completed': 1} |
| `precision_jitter_jitter_metric_cdinf_a2_a_q0_float64`     | float64   | `audit_selected`             |       3.812 | {'completed': 1} |
| `precision_jitter_jitter_metric_cdinf_a2_a_q0_float64`     | float64   | `audit_spreadguard512`       |       4.421 | {'completed': 1} |
| `precision_jitter_jitter_metric_cdinf_a2_a_q1_float64`     | float64   | `audit_selected`             |       9.730 | {'completed': 1} |
| `precision_jitter_jitter_metric_cdinf_a2_a_q1_float64`     | float64   | `audit_spreadguard512`       |       3.509 | {'completed': 1} |
