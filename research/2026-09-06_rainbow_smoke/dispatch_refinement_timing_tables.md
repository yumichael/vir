# Dispatch refinement timing tables

Warm complete growth includes index construction. Caps are unfinished growths; a deadline cutoff is not a completed runtime or a nominal-cap lower bound. Selection ratios compare only attempted, completed candidates. See the manifests and ledgers for preparation, feature, first-call, and memory records.

## controls

Evaluation: recorded prospective selection. Outcomes: `{"completed": 22, "growth_timeout": 2}`.

### Controls: algorithm 0

| Case                                                  | Cohort   | adaptive128_32 | adaptive256_32 | baseline | grid128 | grid256 | grid64 | spread_tie |  tight | Selected / fastest |
| ----------------------------------------------------- | -------- | -------------: | -------------: | -------: | ------: | ------: | -----: | ---------: | -----: | -----------------: |
| `refine_control_stress_full_a0_a_q0_shell_core_exact` | controls |         25.697 |              — |        — |  15.482 |       — |      — |    108.836 |      — |              7.030 |
| `refine_control_stress_full_a0_a_q1_shell_core_exact` | controls |              — |         20.057 |        — |       — |  17.928 |      — |     95.993 |      — |              5.354 |
| `refine_control_full_a0_a_q0_allrgb_shuffle`          | controls |              — |              — |   25.331 |       — |       — |  9.065 |          — | 26.834 |              1.000 |
| `refine_control_full_a0_a_q1_allrgb_shuffle`          | controls |              — |              — |   26.583 |   9.646 |       — |      — |          — | 27.438 |              1.000 |
| `refine_control_full_a0_a_q1_rare_outliers_shuffle`   | controls |              — |              — |        — | cap 180 |       — |      — |          — | 27.314 |              1.000 |

### Controls: algorithm 1

| Case                                                 | Cohort   | adaptive256_32 | grid128 | Selected / fastest |
| ---------------------------------------------------- | -------- | -------------: | ------: | -----------------: |
| `refine_control_held_full_a1_a_q1_broad_hsv_shuffle` | controls |         26.401 |  13.051 |              2.023 |
| `refine_control_full_a1_mn_q1_allrgb_shuffle`        | controls |         31.597 |  76.672 |              1.000 |

### Controls: algorithm 2

| Case                                                  | Cohort   | adaptive128_32 | grid256 | grid512 | spread | spread_tie | Selected / fastest |
| ----------------------------------------------------- | -------- | -------------: | ------: | ------: | -----: | ---------: | -----------------: |
| `refine_control_held_full_a2_a_q0_warm_ramp_hue`      | controls |              — |  40.597 |  14.788 | 35.168 |          — |              2.378 |
| `refine_control_stress_full_a2_a_q0_shell_core_exact` | controls |         89.577 |       — | cap 180 |      — |     94.892 |              1.059 |

## development

Evaluation: recorded prospective selection. Outcomes: `{"completed": 590, "growth_timeout": 67}`.

### Development: algorithm 0

| Case                                           | Cohort      | adaptive128_32 | grid128 | grid256 | grid64 | spread | spread_tie |  tight | Selected / fastest |
| ---------------------------------------------- | ----------- | -------------: | ------: | ------: | -----: | -----: | ---------: | -----: | -----------------: |
| `development_a0_a_q0_shell_core_0.001_shuffle` | development |          2.091 |   0.991 |       — |  0.791 |  5.800 |      6.746 |  2.576 |              1.000 |
| `development_a0_a_q1_shell_core_0.001_shuffle` | development |          2.031 |   0.865 |   1.868 |      — |  5.752 |      6.645 |  2.654 |              1.000 |
| `development_a0_a_q0_shell_core_0.001_radial`  | development |          1.876 |   1.333 |       — |  0.683 |  5.321 |      6.073 |  2.267 |              1.000 |
| `development_a0_a_q1_shell_core_0.001_radial`  | development |          1.855 |   0.917 |   3.707 |      — |  5.219 |      5.985 |  2.306 |              1.000 |
| `development_a0_a_q0_shell_core_0.03_shuffle`  | development |          2.091 |   1.126 |       — |  1.001 |  6.133 |      6.499 |  3.273 |              6.491 |
| `development_a0_a_q1_shell_core_0.03_shuffle`  | development |          2.188 |   0.978 |   1.872 |      — | 10.327 |      8.963 |  3.094 |              9.160 |
| `development_a0_a_q0_shell_core_0.03_radial`   | development |          2.034 |   0.894 |       — |  0.791 |  5.902 |      6.823 |  2.972 |              8.628 |
| `development_a0_a_q1_shell_core_0.03_radial`   | development |          2.105 |   0.820 |   1.645 |      — |  6.026 |      6.806 |  3.077 |              8.304 |
| `development_a0_a_q0_shell_core_0.1_shuffle`   | development |          2.070 |   1.889 |       — |  1.608 |  8.575 |      6.860 |  5.367 |              4.266 |
| `development_a0_a_q1_shell_core_0.1_shuffle`   | development |          1.985 |   1.678 |   2.860 |      — |  7.046 |      6.344 |  4.874 |              3.781 |
| `development_a0_a_q0_shell_core_0.1_radial`    | development |          1.738 |   2.633 |       — |  1.745 |  6.672 |      5.250 |  4.622 |              3.020 |
| `development_a0_a_q1_shell_core_0.1_radial`    | development |          1.710 |   2.103 |   5.805 |      — |  6.487 |      5.196 |  4.675 |              3.039 |
| `development_a0_a_q0_shell_core_0.5_shuffle`   | development |          1.806 |   3.997 |       — |  3.889 | 10.448 |      3.716 | 21.594 |              2.057 |
| `development_a0_a_q1_shell_core_0.5_shuffle`   | development |          1.812 |   4.109 |   4.999 |      — | 10.303 |      3.684 | 22.233 |              2.033 |
| `development_a0_a_q0_shell_core_0.5_radial`    | development |          1.843 |   3.717 |       — |  3.588 |  8.715 |      3.327 | 42.881 |              1.805 |
| `development_a0_a_q1_shell_core_0.5_radial`    | development |          1.813 |   4.292 |   4.600 |      — | 10.055 |      3.280 | 42.970 |              1.809 |
| `development_a0_a_q0_shell_core_0.9_shuffle`   | development |          1.675 |   9.239 |       — |  8.681 | 19.196 |      1.598 | 32.026 |              1.000 |
| `development_a0_a_q1_shell_core_0.9_shuffle`   | development |          1.681 |   9.269 |  11.227 |      — | 18.064 |      1.579 | 32.782 |              1.000 |
| `development_a0_a_q0_shell_core_0.9_radial`    | development |          1.292 |  10.412 |       — |  9.971 | 18.975 |      1.395 | 26.244 |              1.079 |
| `development_a0_a_q1_shell_core_0.9_radial`    | development |          1.281 |  10.583 |  12.889 |      — | 19.503 |      1.372 | 33.459 |              1.070 |
| `development_a0_a_q0_shell_core_0.999_shuffle` | development |          1.325 |  10.950 |       — | 10.708 | 22.770 |      1.347 | 38.457 |              1.016 |
| `development_a0_a_q1_shell_core_0.999_shuffle` | development |          1.326 |  11.354 |  10.705 |      — | 25.127 |      1.349 | 37.997 |              1.017 |
| `development_a0_a_q0_shell_core_0.999_radial`  | development |          1.594 |   8.976 |       — |  9.817 | 24.402 |      1.427 | 42.660 |              1.000 |
| `development_a0_a_q1_shell_core_0.999_radial`  | development |          1.637 |  10.904 |  11.215 |      — | 25.080 |      1.247 | cap 45 |              1.000 |
| `development_a0_a_q0_volume_duplicates_0.02`   | development |          2.373 |   1.882 |       — |  0.972 |  4.334 |      4.819 |  2.746 |              4.957 |
| `development_a0_a_q1_volume_duplicates_0.02`   | development |          2.195 |   0.966 |   2.054 |      — |  4.329 |      4.819 |  2.880 |              4.987 |
| `development_a0_a_q0_volume_duplicates_0.4`    | development |          2.150 |   5.764 |       — |  5.215 | 12.083 |      2.903 | 21.445 |              1.350 |
| `development_a0_a_q1_volume_duplicates_0.4`    | development |          2.078 |   3.579 |   4.251 |      — |  8.268 |      2.879 | 18.145 |              1.386 |
| `development_a0_a_q0_volume_duplicates_0.97`   | development |          1.407 |  10.789 |       — | 10.970 | 21.966 |      1.585 | 35.090 |              1.127 |
| `development_a0_a_q1_volume_duplicates_0.97`   | development |          1.378 |  10.154 |  10.510 |      — | 21.659 |      1.454 | 35.244 |              1.055 |
| `development_a0_a_q0_outliers_1e-06_1e-05`     | development |          5.164 |  cap 45 |       — | cap 45 |  4.362 |      5.019 |  3.128 |              1.000 |
| `development_a0_a_q1_outliers_1e-06_1e-05`     | development |          4.207 |  cap 45 |  cap 45 |      — |  4.188 |      4.837 |  2.929 |              1.000 |
| `development_a0_a_q0_outliers_0.002_0.001`     | development |          4.915 |  cap 45 |       — | cap 45 |  4.170 |      4.831 |  2.966 |              1.657 |
| `development_a0_a_q1_outliers_0.002_0.001`     | development |          4.259 |  cap 45 |  cap 45 |      — |  4.344 |      5.088 |  2.989 |              1.425 |
| `development_a0_a_q0_outliers_0.04_0.03`       | development |          2.522 |   7.205 |       — | 35.447 |  4.294 |      4.996 |  3.121 |              1.000 |
| `development_a0_a_q1_outliers_0.04_0.03`       | development |          2.855 |  11.055 |   3.353 |      — |  4.285 |      4.961 |  2.900 |              1.000 |
| `development_a0_a_q0_power_32`                 | development |          2.128 |   2.459 |       — |  2.981 |  3.174 |      3.763 |  6.741 |              1.401 |
| `development_a0_a_q1_power_32`                 | development |          2.211 |   2.883 |   2.333 |      — |  2.336 |      2.751 |  4.202 |              1.000 |
| `development_a0_a_q0_power_24`                 | development |          2.271 |  cap 45 |       — | cap 45 |  2.542 |      3.005 |  6.746 |              2.971 |
| `development_a0_a_q1_power_24`                 | development |          1.649 |  cap 45 |  39.716 |      — |  1.771 |      2.174 | cap 45 |              1.074 |
| `development_a0_a_q0_sheet_volume`             | development |          1.654 |   5.266 |       — |  4.201 |  2.090 |      2.572 |  4.898 |              1.000 |
| `development_a0_a_q1_sheet_volume`             | development |          2.020 |   4.080 |   5.002 |      — |  2.094 |      2.501 |  4.642 |              1.000 |
| `development_a0_a_q0_line_shell`               | development |          2.016 |   0.999 |       — |  1.151 |  4.725 |      4.759 |  1.762 |              2.019 |
| `development_a0_a_q1_line_shell`               | development |          1.603 |   1.732 |   1.393 |      — |  6.655 |      6.657 |  5.358 |              1.151 |
| `development_a0_a_q0_skew_clumps`              | development |          1.901 |  15.112 |       — | 17.398 |  2.300 |      2.771 |  2.449 |              1.000 |
| `development_a0_a_q1_skew_clumps`              | development |          2.097 |  13.845 |  10.420 |      — |  2.285 |      2.722 |  2.398 |              1.000 |
| `development_a0_a_q0_broad_hsv`                | development |          2.849 |   2.575 |       — |  1.076 |  6.802 |      7.904 |  2.843 |              1.000 |
| `development_a0_a_q1_broad_hsv`                | development |          2.613 |   0.986 |   2.927 |      — |  6.813 |      7.945 |  2.999 |              1.000 |
| `development_a0_a_q0_warm_ramp`                | development |          1.709 |   0.879 |       — |  1.264 |  2.590 |      3.147 |  2.931 |              1.437 |
| `development_a0_a_q1_warm_ramp`                | development |          1.444 |   0.990 |   0.800 |      — |  2.491 |      2.976 |  3.079 |              1.238 |
| `development_a0_a_q0_ribbon`                   | development |          1.668 |   0.793 |       — |  0.938 |  2.501 |      3.013 |  2.467 |              1.183 |
| `development_a0_a_q1_ribbon`                   | development |          1.348 |   0.954 |   0.812 |      — |  2.503 |      3.005 |  2.757 |              1.174 |
| `development_a0_a_q0_allrgb_hue_blocks_4`      | development |          2.319 |   1.752 |       — |  0.849 |  4.625 |      5.483 |  2.623 |              1.000 |
| `development_a0_a_q1_allrgb_hue_blocks_4`      | development |          2.105 |   0.826 |   1.345 |      — |  4.724 |      5.428 |  2.739 |              1.000 |
| `development_a0_a_q0_allrgb_hue_blocks_128`    | development |          2.403 |   1.791 |       — |  0.826 |  4.269 |      5.018 |  2.673 |              1.000 |
| `development_a0_a_q1_allrgb_hue_blocks_128`    | development |          2.104 |   0.827 |   1.379 |      — |  4.290 |      4.818 |  2.719 |              1.000 |
| `development_a0_a_q0_allrgb_hue_blocks_4096`   | development |          2.511 |   2.078 |       — |  0.888 |  3.859 |      4.341 |  3.143 |              1.000 |
| `development_a0_a_q1_allrgb_hue_blocks_4096`   | development |          2.326 |   0.795 |   1.608 |      — |  3.911 |      4.332 |  3.147 |              1.000 |
| `development_a0_a_q0_allrgb_order_phases`      | development |          2.516 |   1.253 |       — |  0.936 |  3.948 |      4.559 |  3.789 |              1.000 |
| `development_a0_a_q1_allrgb_order_phases`      | development |          2.105 |   0.948 |   1.187 |      — |  3.831 |      4.480 |  3.348 |              1.000 |
| `development_a0_a_q0_allrgb_spiral`            | development |          2.033 |   0.986 |       — |  0.839 |  2.966 |      3.507 |  3.093 |              1.000 |
| `development_a0_a_q1_allrgb_spiral`            | development |          1.739 |   0.886 |   0.869 |      — |  2.703 |      3.242 |  2.965 |              1.019 |
| `development_a0_a_q0_allrgb_shuffle`           | development |          2.771 |   2.874 |       — |  1.095 |  6.427 |      7.414 |  2.790 |              1.000 |
| `development_a0_a_q1_allrgb_shuffle`           | development |          2.512 |   0.916 |   2.166 |      — |  6.412 |      7.450 |  2.883 |              1.000 |

### Development: algorithm 1

| Case                                           | Cohort      | adaptive128_32 | grid128 | grid256 | grid64 | octree128 |  tight | Selected / fastest |
| ---------------------------------------------- | ----------- | -------------: | ------: | ------: | -----: | --------: | -----: | -----------------: |
| `development_a1_a_q0_shell_core_0.001_shuffle` | development |          2.488 |   1.383 |       — |  1.183 |     2.407 |  4.112 |              2.103 |
| `development_a1_a_q1_shell_core_0.001_shuffle` | development |          2.402 |   1.180 |   2.428 |      — |     2.369 |  4.131 |              2.035 |
| `development_a1_mn_q0_shell_core_0.03_radial`  | development |          6.502 |   6.577 |       — |  5.784 |     6.283 |  7.720 |              1.124 |
| `development_a1_mn_q1_shell_core_0.03_radial`  | development |          4.230 |   6.032 |   9.127 |      — |     4.083 |  6.672 |              1.036 |
| `development_a1_mx_q0_shell_core_0.5_shuffle`  | development |          3.342 |   5.655 |       — |  5.312 |     5.491 | cap 45 |              1.000 |
| `development_a1_mx_q1_shell_core_0.5_shuffle`  | development |          3.419 |   5.932 |  10.448 |      — |     5.553 | cap 45 |              1.000 |
| `development_a1_a_q0_shell_core_0.9_radial`    | development |          2.020 |  10.654 |       — | 10.257 |     9.587 | 34.815 |              1.000 |
| `development_a1_a_q1_shell_core_0.9_radial`    | development |          1.986 |   9.699 |  12.548 |      — |    10.110 | 38.961 |              1.000 |
| `development_a1_mn_q0_volume_duplicates_0.02`  | development |          2.731 |   2.237 |       — |  1.207 |     2.630 |  3.968 |              2.263 |
| `development_a1_mn_q1_volume_duplicates_0.02`  | development |          2.784 |   2.856 |   4.749 |      — |     2.786 |  5.636 |              1.000 |
| `development_a1_mx_q0_outliers_1e-06_1e-05`    | development |          8.621 |  cap 45 |       — | cap 45 |    cap 45 |  5.766 |              1.000 |
| `development_a1_mx_q1_outliers_1e-06_1e-05`    | development |         12.720 |  cap 45 |  cap 45 |      — |    cap 45 |  6.655 |              1.000 |
| `development_a1_a_q0_power_32`                 | development |          3.053 |  cap 45 |       — | cap 45 |     2.451 | 14.935 |              1.246 |
| `development_a1_a_q1_power_32`                 | development |          3.177 |  cap 45 |  cap 45 |      — |     2.797 |  9.249 |              1.136 |
| `development_a1_mn_q0_line_shell`              | development |          3.202 |   2.364 |       — |  2.069 |     2.146 |  3.126 |              1.548 |
| `development_a1_mn_q1_line_shell`              | development |          2.562 |   2.593 |   2.742 |      — |     1.874 |  8.413 |              1.367 |
| `development_a1_mx_q0_warm_ramp`               | development |          3.029 |  27.967 |       — | 23.645 |     3.030 |  5.945 |              1.000 |
| `development_a1_mx_q1_warm_ramp`               | development |          2.930 |  28.023 |  31.079 |      — |     2.690 |  5.952 |              1.089 |
| `development_a1_a_q0_allrgb_hue_blocks_128`    | development |          2.698 |   1.901 |       — |  1.055 |     2.562 |  3.928 |              2.557 |
| `development_a1_a_q1_allrgb_hue_blocks_128`    | development |          2.427 |   1.168 |   1.918 |      — |     2.361 |  4.096 |              2.078 |
| `development_a1_mn_q0_allrgb_spiral`           | development |          4.301 |  cap 45 |       — | cap 45 |     4.025 |  8.519 |              1.069 |
| `development_a1_mn_q1_allrgb_spiral`           | development |          3.632 |  cap 45 |  cap 45 |      — |     3.520 |  8.255 |              1.032 |

### Development: algorithm 2

| Case                                           | Cohort      | adaptive128_32 | grid256 | grid512 | lattice | spread | spread_tie | Selected / fastest |
| ---------------------------------------------- | ----------- | -------------: | ------: | ------: | ------: | -----: | ---------: | -----------------: |
| `development_a2_a_q0_shell_core_0.001_shuffle` | development |          5.969 |   4.535 |   3.785 |       — |  7.170 |      7.841 |              1.894 |
| `development_a2_a_q1_shell_core_0.001_shuffle` | development |          6.610 |   5.973 |   4.098 |       — |  7.040 |      7.781 |              1.718 |
| `development_a2_a_q0_shell_core_0.03_shuffle`  | development |          7.014 |  13.700 |  12.305 |       — | 34.432 |      8.886 |              1.267 |
| `development_a2_a_q1_shell_core_0.03_shuffle`  | development |          6.743 |  15.900 |  12.317 |       — | 33.671 |      7.713 |              1.144 |
| `development_a2_a_q0_shell_core_0.1_shuffle`   | development |          5.792 |  cap 45 |  cap 45 |       — | cap 45 |      7.658 |              1.322 |
| `development_a2_a_q1_shell_core_0.1_shuffle`   | development |          6.536 |  cap 45 |  cap 45 |       — | cap 45 |      7.381 |              1.129 |
| `development_a2_a_q0_shell_core_0.5_shuffle`   | development |          7.040 |  cap 45 |  cap 45 |       — | cap 45 |      7.806 |              1.109 |
| `development_a2_a_q1_shell_core_0.5_shuffle`   | development |          7.546 |  cap 45 |  cap 45 |       — | cap 45 |      7.840 |              1.039 |
| `development_a2_a_q0_shell_core_0.9_shuffle`   | development |          5.683 |  cap 45 |  cap 45 |       — | cap 45 |      4.788 |              1.000 |
| `development_a2_a_q1_shell_core_0.9_shuffle`   | development |          5.659 |  cap 45 |  cap 45 |       — | cap 45 |      4.751 |              1.000 |
| `development_a2_a_q0_shell_core_0.999_shuffle` | development |          4.608 |  cap 45 |  cap 45 |       — | cap 45 |      3.257 |              1.000 |
| `development_a2_a_q1_shell_core_0.999_shuffle` | development |          4.548 |  cap 45 |  cap 45 |       — | cap 45 |      3.260 |              1.000 |
| `development_a2_a_q0_volume_duplicates_0.02`   | development |          4.083 |   5.958 |   9.030 |       — | 10.080 |      6.031 |              1.477 |
| `development_a2_a_q1_volume_duplicates_0.02`   | development |          4.255 |   5.359 |   5.241 |       — |  9.792 |      6.039 |              1.419 |
| `development_a2_a_q0_volume_duplicates_0.97`   | development |          4.736 |  cap 45 |  cap 45 |       — | cap 45 |      3.247 |              1.000 |
| `development_a2_a_q1_volume_duplicates_0.97`   | development |          5.090 |  cap 45 |  cap 45 |       — | cap 45 |      3.402 |              1.000 |
| `development_a2_a_q0_outliers_0.002_0.001`     | development |         31.477 |  cap 45 |  cap 45 |       — |  5.748 |      6.427 |              1.000 |
| `development_a2_a_q1_outliers_0.002_0.001`     | development |         27.612 |  cap 45 |  cap 45 |       — |  5.735 |      6.317 |              1.000 |
| `development_a2_a_q0_power_32`                 | development |          2.980 |   1.728 |   4.846 |       — |  3.129 |      3.500 |              1.810 |
| `development_a2_a_q1_power_32`                 | development |          2.854 |   4.672 |   2.162 |       — |  2.355 |      2.575 |              1.089 |
| `development_a2_a_q0_sheet_volume`             | development |          2.258 |   1.544 |  22.472 |       — |  1.959 |      2.296 |              1.268 |
| `development_a2_a_q1_sheet_volume`             | development |          2.508 |   3.527 |   1.936 |       — |  1.951 |      2.344 |              1.008 |
| `development_a2_a_q0_skew_clumps`              | development |          6.924 |  cap 45 |  cap 45 |       — |  2.592 |      2.871 |              1.000 |
| `development_a2_a_q1_skew_clumps`              | development |          9.106 |  cap 45 |  cap 45 |       — |  2.605 |      2.854 |              1.000 |
| `development_a2_a_q0_warm_ramp`                | development |          2.561 |   1.435 |   1.148 |       — |  2.879 |      3.125 |              2.508 |
| `development_a2_a_q1_warm_ramp`                | development |          3.098 |   2.498 |   1.319 |       — |  2.770 |      3.010 |              2.100 |
| `development_a2_a_q0_allrgb_hue_blocks_4`      | development |          4.683 |   3.508 |   8.521 |   1.608 |  5.911 |      6.512 |              1.000 |
| `development_a2_a_q1_allrgb_hue_blocks_4`      | development |          4.331 |   2.878 |   2.381 |       — |  5.942 |      6.722 |              1.000 |
| `development_a2_a_q0_allrgb_hue_blocks_4096`   | development |          5.487 |   4.212 |  10.677 |   2.441 |  5.541 |      5.808 |              1.000 |
| `development_a2_a_q1_allrgb_hue_blocks_4096`   | development |          5.263 |   3.636 |   3.389 |       — |  5.525 |      5.890 |              1.000 |
| `development_a2_a_q0_allrgb_spiral`            | development |          2.908 |   1.631 |   4.891 |   0.766 |  3.144 |      3.617 |              1.000 |
| `development_a2_a_q1_allrgb_spiral`            | development |          2.674 |   1.401 |   1.035 |       — |  2.873 |      3.165 |              1.000 |

## guard

Evaluation: recorded prospective selection. Outcomes: `{"completed": 54, "growth_timeout": 4}`.

### Guard: algorithm 0

| Case                        | Cohort | grid512 |  grid64 | spread_tie |  tight | Selected / fastest |
| --------------------------- | ------ | ------: | ------: | ---------: | -----: | -----------------: |
| `guard_small_a0_q0_cj1e-13` | guard  |   2.366 |   1.985 |      0.087 |  0.070 |              1.240 |
| `guard_small_a0_q0_cj1e-12` | guard  |   4.159 |   1.730 |      0.087 |  0.070 |              1.244 |
| `guard_small_a0_q0_cj1e-11` | guard  |   4.165 |   0.624 |      0.086 |  0.070 |              8.879 |
| `guard_small_a0_q0_cj1e-10` | guard  |   4.131 |   0.108 |      0.089 |  0.070 |              1.539 |
| `guard_full_a0_q0_cj1e-12`  | guard  |       — | cap 180 |    111.611 | 26.304 |              4.243 |

### Guard: algorithm 1

| Case                        | Cohort | adaptive128_32 | adaptive256_32 | grid128 | hierarchy | octree256 |  tight | Selected / fastest |
| --------------------------- | ------ | -------------: | -------------: | ------: | --------: | --------: | -----: | -----------------: |
| `guard_small_a1_q1_cj1e-13` | guard  |          1.244 |              — |   3.028 |     0.150 |     2.125 |  0.098 |              1.522 |
| `guard_small_a1_q1_cj1e-12` | guard  |          4.896 |              — |   1.691 |     0.159 |     6.385 |  0.099 |              1.607 |
| `guard_small_a1_q1_cj1e-11` | guard  |          0.378 |              — |   1.691 |     0.127 |     0.431 |  0.099 |              3.812 |
| `guard_small_a1_q1_cj1e-10` | guard  |          0.091 |              — |   0.424 |     0.126 |     0.100 |  0.099 |              1.000 |
| `guard_full_a1_q1_cj1e-12`  | guard  |              — |        cap 180 | cap 180 |    99.004 |         — | 36.196 |              2.735 |

### Guard: algorithm 2

| Case                        | Cohort | grid512 |  spread | spread_tie | Selected / fastest |
| --------------------------- | ------ | ------: | ------: | ---------: | -----------------: |
| `guard_small_a2_q0_cj1e-13` | guard  |   6.492 |   0.090 |      0.097 |              1.071 |
| `guard_small_a2_q0_cj1e-12` | guard  |   5.944 |   0.105 |      0.097 |              1.000 |
| `guard_small_a2_q0_cj1e-11` | guard  |   5.959 |   0.091 |      0.098 |              1.000 |
| `guard_small_a2_q0_cj1e-10` | guard  |   3.858 |   0.090 |      0.098 |              1.000 |
| `guard_full_a2_q0_cj1e-11`  | guard  | cap 180 | 111.487 |    118.603 |              1.000 |

## profiles

Evaluation: instrumented profiles; not dispatch-fit timings. Outcomes: `{"completed": 6}`.

### Profiles: algorithm 2

| Case                                | Cohort   | grid256 | grid512 | Selected / fastest |
| ----------------------------------- | -------- | ------: | ------: | -----------------: |
| `refine_profile_a2_q0_sheet_volume` | profiles |   1.610 |  33.142 |                  — |
| `refine_profile_a2_q0_power_32`     | profiles |   1.796 |   6.134 |                  — |
| `refine_profile_a2_q0_warm_ramp`    | profiles |   1.485 |   1.263 |                  — |

## scaling

Evaluation: recorded prospective selection. Outcomes: `{"completed": 6}`.

### Scaling: algorithm 2

| Case                                | Cohort  | grid256 | grid512 | spread | Selected / fastest |
| ----------------------------------- | ------- | ------: | ------: | -----: | -----------------: |
| `refine_scaling_a2_q0_sheet_volume` | scaling |  49.347 |  23.385 | 20.465 |              1.000 |
| `refine_scaling_a2_q0_power_32`     | scaling |  66.460 |  25.070 | 33.365 |              1.331 |

## validation

Evaluation: recorded prospective selection. Outcomes: `{"budget_interrupted": 1, "completed": 211, "growth_timeout": 52, "unstarted": 64}`.

### Validation: algorithm 0

| Case                                          | Cohort     | adaptive128_32 | adaptive256_32 | grid128 | grid256 | grid64 |  spread | spread_tie |   tight | Selected / fastest |
| --------------------------------------------- | ---------- | -------------: | -------------: | ------: | ------: | -----: | ------: | ---------: | ------: | -----------------: |
| `validation_a0_a_q0_allrgb_order_phases`      | validation |         24.286 |              — |  11.523 |  46.766 |      — |  76.881 |     86.644 |  32.507 |              1.000 |
| `validation_a0_a_q0_shell_core_0.96_radial`   | validation |         11.409 |              — | 163.034 | 172.724 |      — | cap 180 |     11.843 | cap 180 |              1.000 |
| `validation_a0_a_q1_volume_duplicates_0.985`  | validation |              — |         14.192 | 163.852 | 164.145 |      — | cap 180 |     14.459 | cap 180 |              1.000 |
| `validation_a0_a_q0_outliers_0.08_0.08`       | validation |         18.893 |              — |  59.349 |  19.418 |      — |  66.301 |     76.084 |  32.235 |              1.000 |
| `validation_a0_a_q1_power_18`                 | validation |              — |         24.574 | 158.935 | 147.152 |      — |  26.431 |     30.882 |  59.091 |              5.988 |
| `validation_a0_a_q1_sheet_volume`             | validation |              — |         22.186 | cap 180 | cap 180 |      — |  23.857 |     27.746 |  80.022 |            > 8.113 |
| `validation_a0_a_q0_line_shell`               | validation |         15.873 |              — |  12.044 |  12.584 |      — |  56.036 |     64.534 |  16.860 |              1.318 |
| `validation_a0_a_q1_skew_clumps`              | validation |              — |         18.270 | cap 180 | cap 180 |      — |  21.500 |     25.439 |  27.688 |              1.177 |
| `validation_a0_a_q0_broad_hsv`                | validation |         26.044 |              — |  15.460 |  92.581 |      — | 100.988 |    111.701 |  27.087 |              1.000 |
| `validation_a0_a_q1_warm_ramp`                | validation |              — |         15.832 |  24.473 |  16.582 |      — |  26.455 |     31.002 |  36.124 |              1.047 |
| `validation_a0_a_q0_ribbon`                   | validation |         14.966 |              — |   8.852 |   7.368 |      — |  27.818 |     32.944 |  22.965 |              1.201 |
| `validation_a0_a_q1_allrgb_hue_blocks_8192`   | validation |              — |         22.025 |   7.627 |   8.369 |      — |  50.730 |     55.719 |  28.305 |              1.097 |
| `validation_a0_a_q1_shell_core_0.07_shuffle`  | validation |              — |         19.913 |  50.826 |  54.329 |      — | 172.448 |     90.836 |  98.862 |              2.728 |
| `validation_a0_a_q1_volume_duplicates_0.08`   | validation |              — |         20.995 |  14.536 |  15.964 |      — |  75.200 |     76.339 |  43.786 |              1.098 |
| `validation_a0_a_q1_outliers_0.008_0.007`     | validation |              — |         42.313 | cap 180 | cap 180 |      — |  66.657 |     75.319 |  28.980 |              1.000 |
| `validation_a0_a_q0_power_27`                 | validation |         21.252 |              — | cap 180 | cap 180 |      — |  22.906 |     27.458 |  80.920 |              1.000 |
| `validation_a0_a_q0_allrgb_shuffle`           | validation |         26.604 |              — |  17.692 | 108.038 |  9.787 | 101.882 |    113.426 |  26.316 |              1.000 |
| `validation_a0_a_q0_shell_core_0.27_radial`   | validation |         14.295 |              — |  55.433 |  82.036 |      — | 152.740 |     64.623 | 136.386 |              1.000 |
| `validation_a0_a_q0_volume_duplicates_0.65`   | validation |         18.534 |              — | cap 180 | cap 180 |      — | cap 180 |     25.158 | cap 180 |              1.000 |
| `validation_a0_a_q0_outliers_3e-05_3e-05`     | validation |         60.277 |              — | cap 180 | cap 180 |      — |  64.884 |     73.765 |  30.056 |              1.000 |
| `validation_a0_a_q1_allrgb_spiral`            | validation |              — |         16.904 |  13.598 |   9.474 |      — |  36.560 |     43.655 |  28.017 |              1.000 |
| `validation_a0_a_q1_shell_core_0.96_shuffle`  | validation |              — |         14.831 | 160.408 | 157.797 |      — | cap 180 |     15.196 | cap 180 |              1.000 |
| `validation_a0_a_q0_allrgb_hue_blocks_257`    | validation |         21.297 |              — |  10.930 |  45.965 |      — |  64.520 |     69.123 |  23.535 |              1.000 |
| `validation_a0_a_q1_shell_core_0.27_shuffle`  | validation |              — |         18.251 |  51.881 |  56.658 |      — | 168.275 |     70.919 | cap 180 |              1.000 |
| `validation_a0_a_q1_allrgb_hue_blocks_11`     | validation |              — |         21.099 |   9.185 |  11.175 |      — |  75.862 |     86.965 |  25.338 |              1.217 |
| `validation_a0_a_q0_shell_core_0.998_radial`  | validation |         14.766 |              — | 147.270 | 151.421 |      — | cap 180 |     12.882 | cap 180 |              1.146 |
| `validation_a0_a_q0_shell_core_0.76_radial`   | validation |         15.740 |              — | 111.020 | 110.701 |      — | cap 180 |     27.425 | cap 180 |              1.000 |
| `validation_a0_a_q1_shell_core_0.004_shuffle` | validation |              — |         20.424 |  11.038 |  14.233 |      — |  94.595 |     98.323 |  29.693 |              1.290 |
| `validation_a0_a_q1_shell_core_0.76_shuffle`  | validation |              — |         15.881 | 106.944 | 107.716 |      — | cap 180 |     27.510 | cap 180 |              1.000 |
| `validation_a0_a_q0_shell_core_0.07_radial`   | validation |         18.949 |              — |  10.996 |  15.315 |      — |  87.678 |     92.234 |  68.429 |              1.000 |
| `validation_a0_a_q1_shell_core_0.998_shuffle` | validation |              — |              — |       — |       — |      — |       — |          — |       — |                  — |
| `validation_a0_a_q0_shell_core_0.004_radial`  | validation |              — |              — |       — |       — |      — |       — |          — |       — |                  — |

### Validation: algorithm 1

| Case                                          | Cohort     | adaptive128_32 | adaptive256_32 | grid128 | grid256 |  grid64 | octree128 | octree256 |   tight | Selected / fastest |
| --------------------------------------------- | ---------- | -------------: | -------------: | ------: | ------: | ------: | --------: | --------: | ------: | -----------------: |
| `validation_a1_mn_q1_line_shell`              | validation |              — |         24.267 |  69.550 |  95.569 |       — |         — |    19.931 |  87.717 |              1.218 |
| `validation_a1_mx_q0_warm_ramp`               | validation |         73.788 |              — | cap 180 |       — | cap 180 |    60.955 |         — | 120.363 |              1.211 |
| `validation_a1_a_q0_power_18`                 | validation |         36.837 |              — | cap 180 |       — | cap 180 |    40.129 |         — | cap 180 |              1.000 |
| `validation_a1_mx_q1_outliers_3e-05_3e-05`    | validation |              — |        cap 180 | cap 180 | cap 180 |       — |         — |   cap 180 | 100.906 |              1.000 |
| `validation_a1_mn_q0_volume_duplicates_0.08`  | validation |         27.680 |              — |  58.120 |       — |  55.341 |    65.077 |         — | 132.305 |              1.000 |
| `validation_a1_a_q1_allrgb_hue_blocks_257`    | validation |              — |         24.393 |  16.158 |  14.078 |       — |         — |    23.436 |  41.323 |              1.148 |
| `validation_a1_mn_q0_allrgb_spiral`           | validation |              — |              — | cap 180 |       — | cap 180 |         — |         — |       — |                  — |
| `validation_a1_a_q1_shell_core_0.96_radial`   | validation |              — |              — |       — |       — |       — |         — |         — |       — |                  — |
| `validation_a1_a_q0_shell_core_0.004_shuffle` | validation |              — |              — |       — |       — |       — |         — |         — |       — |                  — |
| `validation_a1_mx_q0_shell_core_0.76_shuffle` | validation |              — |              — |       — |       — |       — |         — |         — |       — |                  — |
| `validation_a1_mn_q1_shell_core_0.07_radial`  | validation |              — |              — |       — |       — |       — |         — |         — |       — |                  — |

### Validation: algorithm 2

| Case                                          | Cohort     | adaptive256_32 | grid256 | grid512 |  spread | spread_tie | Selected / fastest |
| --------------------------------------------- | ---------- | -------------: | ------: | ------: | ------: | ---------: | -----------------: |
| `validation_a2_a_q1_sheet_volume`             | validation |         27.178 | cap 180 |  66.586 |  24.552 |     25.185 |              2.712 |
| `validation_a2_a_q1_skew_clumps`              | validation |         53.544 | cap 180 | cap 180 |  23.931 |     26.353 |              1.000 |
| `validation_a2_a_q1_warm_ramp`                | validation |         29.899 |  51.839 |  16.908 |  28.801 |     32.520 |              1.000 |
| `validation_a2_a_q1_power_18`                 | validation |         31.704 | cap 180 |  82.530 |  26.982 |     29.694 |              3.059 |
| `validation_a2_a_q1_volume_duplicates_0.08`   | validation |         63.424 | cap 180 | cap 180 | cap 180 |     87.477 |              1.000 |
| `validation_a2_a_q1_outliers_0.008_0.007`     | validation |        cap 180 | cap 180 | cap 180 |  79.705 |     86.135 |              1.000 |
| `validation_a2_a_q1_volume_duplicates_0.985`  | validation |        103.445 | cap 180 | cap 180 | cap 180 |     87.149 |              1.000 |
| `validation_a2_a_q1_allrgb_hue_blocks_11`     | validation |         62.131 | cap 180 |  43.999 |  80.493 |     88.419 |              1.000 |
| `validation_a2_a_q1_allrgb_spiral`            | validation |         30.687 |  51.892 |  16.550 |  42.122 |     47.986 |              1.000 |
| `validation_a2_a_q1_allrgb_hue_blocks_8192`   | validation |         80.749 | 163.604 |  59.615 |  81.735 |     88.790 |              1.000 |
| `validation_a2_a_q1_shell_core_0.004_shuffle` | validation |              — |       — |       — |       — |          — |                  — |
| `validation_a2_a_q1_shell_core_0.96_shuffle`  | validation |              — |       — |       — |       — |          — |                  — |
| `validation_a2_a_q1_shell_core_0.27_shuffle`  | validation |              — |       — |       — |       — |          — |                  — |
| `validation_a2_a_q1_shell_core_0.998_shuffle` | validation |              — |       — |       — |       — |          — |                  — |
| `validation_a2_a_q1_shell_core_0.07_shuffle`  | validation |              — |       — |       — |       — |          — |                  — |
| `validation_a2_a_q1_shell_core_0.76_shuffle`  | validation |              — |       — |       — |       — |          — |                  — |

## blocks

Evaluation: recorded prospective selection. Outcomes: `{"completed": 10, "growth_timeout": 1}`.

### Blocks: algorithm 0

| Case                              | Cohort | adaptive128_32 | grid128 | spread_tie | Selected / fastest |
| --------------------------------- | ------ | -------------: | ------: | ---------: | -----------------: |
| `block_challenge_a0_q0_4096x4096` | blocks |         10.208 |   8.154 |     11.454 |              1.000 |

### Blocks: algorithm 2

| Case                              | Cohort | adaptive128_32 | grid256 | grid512 | spread_tie | Selected / fastest |
| --------------------------------- | ------ | -------------: | ------: | ------: | ---------: | -----------------: |
| `block_challenge_a2_q0_1024x2048` | blocks |          1.928 |   0.979 |  46.991 |      1.666 |              1.000 |
| `block_challenge_a2_q0_4096x4096` | blocks |         21.153 |  22.009 | cap 180 |     20.310 |            > 8.863 |

## compaction

Evaluation: index comparison; not dispatch-fit timings. Outcomes: `{"completed": 17}`.

### Compaction: algorithm 2

| Case                                 | Cohort               | adaptive256_32 | grid256 | grid256_unique | grid512 | grid512_unique | spread_tie | Selected / fastest |
| ------------------------------------ | -------------------- | -------------: | ------: | -------------: | ------: | -------------: | ---------: | -----------------: |
| `compaction_profile_quantized33`     | instrumented_profile |              — |       — |              — |   1.881 |          1.718 |          — |                  — |
| `compaction_full_quantized33_blocks` | index_compaction     |              — |  22.863 |          8.679 |       — |         11.600 |     19.942 |                  — |
| `compaction_full_core10_last`        | index_compaction     |              — |       — |              — |       — |        110.471 |     94.003 |                  — |
| `compaction_full_volume_repeats`     | index_compaction     |        103.079 |       — |              — |       — |         82.576 |     86.281 |                  — |
| `compaction_full_allrgb_oklab`       | index_compaction     |              — |       — |              — |  71.130 |         70.526 |          — |                  — |
| `compaction_full_warm_ramp`          | index_compaction     |              — |       — |              — |  14.672 |         14.633 |          — |                  — |
| `compaction_full_eight_colors`       | index_compaction     |              — |       — |              — |       — |         92.305 |    103.418 |                  — |

## followup

Evaluation: recorded prospective selection on new parameters; repeats, scaling and profiles excluded. Outcomes: `{"completed": 57, "growth_timeout": 4}`.

### Followup: algorithm 0

| Case                                      | Cohort         | adaptive128_32 | adaptive256_32 | grid128 | grid256 |  spread | spread_tie | Selected / fastest |
| ----------------------------------------- | -------------- | -------------: | -------------: | ------: | ------: | ------: | ---------: | -----------------: |
| `followup_repeat_a0_q1_power_18`          | repeat         |              — |         23.112 |       — | 146.237 |  26.406 |          — |                  — |
| `followup_scaling_a0_q1_power_18`         | scaling        |          2.214 |              — |   2.723 |       — |   2.409 |          — |                  — |
| `followup_repeat_a0_q1_sheet_volume`      | repeat         |              — |         22.596 |       — | cap 180 |  23.805 |          — |                  — |
| `followup_scaling_a0_q1_sheet_volume`     | scaling        |          2.118 |              — |   3.477 |       — |   2.188 |          — |                  — |
| `followup_new_a0_q1_power_10`             | new_parameters |              — |         22.242 |       — | 105.828 |  27.900 |          — |              1.000 |
| `followup_new_a0_q1_power_42`             | new_parameters |              — |         22.855 |       — | cap 180 |  24.418 |          — |              1.000 |
| `followup_new_a0_q1_sheet_volume_30`      | new_parameters |              — |         23.950 |       — | cap 180 |  28.649 |          — |              1.000 |
| `followup_new_a0_q1_warm_ramp`            | new_parameters |              — |         16.611 |       — |  16.178 |  28.786 |          — |              1.027 |
| `followup_new_a0_q1_ribbon`               | new_parameters |              — |         13.536 |       — |   8.824 |  30.607 |          — |              1.534 |
| `followup_new_a0_q1_broad_hsv`            | new_parameters |              — |         27.120 |       — |  17.883 | 101.610 |          — |              1.000 |
| `followup_new_a0_q1_shell_core_0.06`      | new_parameters |              — |         20.287 |       — |  54.092 |       — |     93.206 |              1.000 |
| `followup_new_a0_q1_broad_hsv_hue`        | new_parameters |              — |         18.880 |       — |  28.186 |  30.053 |          — |              1.000 |
| `followup_new_a0_q1_broad_hsv_chroma`     | new_parameters |              — |         15.948 |       — |   9.112 |  36.093 |          — |              1.000 |
| `followup_new_a0_q1_shell_core_0.06_last` | new_parameters |              — |         19.891 |       — |  13.264 |       — |     92.576 |              1.000 |

### Followup: algorithm 2

| Case                                      | Cohort               | adaptive128_32 | adaptive256_32 | grid256 | grid512 | spread | spread_tie | Selected / fastest |
| ----------------------------------------- | -------------------- | -------------: | -------------: | ------: | ------: | -----: | ---------: | -----------------: |
| `followup_profile_a2_q0_quantized_33`     | instrumented_profile |              — |              — |   0.236 |   1.887 |      — |          — |                  — |
| `followup_new_a2_q0_quantized_49_blocks`  | new_parameters       |         16.557 |              — |       — |  11.326 |      — |     15.416 |              1.361 |
| `followup_new_a2_q0_quantized_33_shuffle` | new_parameters       |         80.418 |              — |       — | cap 180 |      — |    130.137 |              1.000 |
| `followup_new_a2_q1_power_10`             | new_parameters       |              — |         33.774 |       — |  74.020 | 30.331 |          — |              1.000 |
| `followup_new_a2_q1_power_42`             | new_parameters       |              — |         31.109 |       — |  93.196 | 24.574 |          — |              1.000 |
| `followup_new_a2_q1_sheet_volume_30`      | new_parameters       |              — |         29.332 |       — |  45.931 | 28.918 |          — |              1.000 |
| `followup_profile_a2_q1_sheet_volume`     | instrumented_profile |              — |              — |       — |  62.066 |      — |          — |                  — |
| `followup_profile_a2_q1_power_18`         | instrumented_profile |              — |              — |       — |  83.955 |      — |          — |                  — |

## completion

Evaluation: recorded prospective selection. Outcomes: `{"completed": 9, "growth_timeout": 14}`.

### Completion: algorithm 1

| Case                                          | Cohort             | adaptive128_32 | adaptive256_32 | grid128 | grid256 | grid64 | octree128 | octree256 |  tight | Selected / fastest |
| --------------------------------------------- | ------------------ | -------------: | -------------: | ------: | ------: | -----: | --------: | --------: | -----: | -----------------: |
| `validation_a1_mn_q0_allrgb_spiral`           | primary_completion |         41.605 |              — |       — |       — |      — |    41.327 |         — | cap 90 |              1.007 |
| `validation_a1_a_q1_shell_core_0.96_radial`   | primary_completion |              — |         17.283 |  cap 90 |  cap 90 |      — |         — |    cap 90 | cap 90 |              1.000 |
| `validation_a1_a_q0_shell_core_0.004_shuffle` | primary_completion |         22.836 |              — |  13.582 |       — | 16.583 |    23.443 |         — | 43.368 |              1.221 |
| `validation_a1_mx_q0_shell_core_0.76_shuffle` | primary_completion |         32.879 |              — |  cap 90 |       — | cap 90 |    cap 90 |         — | cap 90 |              1.000 |
| `validation_a1_mn_q1_shell_core_0.07_radial`  | primary_completion |              — |         cap 90 |  cap 90 |  cap 90 |      — |         — |    cap 90 | cap 90 |                  — |

## compaction_contrasts

Evaluation: index comparison; not dispatch-fit timings. Outcomes: `{"completed": 4}`.

### Compaction_contrasts: algorithm 2

| Case                                             | Cohort           | grid256_unique | grid512_unique | Selected / fastest |
| ------------------------------------------------ | ---------------- | -------------: | -------------: | -----------------: |
| `compaction_contrast_a2_q0_quantized_49_blocks`  | index_compaction |          4.585 |          6.405 |                  — |
| `compaction_contrast_a2_q0_quantized_33_shuffle` | index_compaction |         33.281 |         36.419 |                  — |

## a1_tail

Evaluation: index comparison; not dispatch-fit timings. Outcomes: `{"completed": 1, "growth_timeout": 1}`.

### A1_tail: algorithm 1

| Case                                   | Cohort        | adaptive256_32 | hierarchy | Selected / fastest |
| -------------------------------------- | ------------- | -------------: | --------: | -----------------: |
| `tail_a1_mn_q1_shell_core_0.07_radial` | targeted_tail |        146.106 |   cap 180 |                  — |

## boxes

Evaluation: index comparison; not dispatch-fit timings. Outcomes: `{"completed": 7}`.

### Boxes: algorithm 0

| Case                                      | Cohort           | grid256_box | Selected / fastest |
| ----------------------------------------- | ---------------- | ----------: | -----------------: |
| `box_followup_new_a0_q1_broad_hsv_chroma` | index_comparison |       8.995 |                  — |

### Boxes: algorithm 1

| Case                                              | Cohort           | grid64_box | Selected / fastest |
| ------------------------------------------------- | ---------------- | ---------: | -----------------: |
| `box_validation_a1_a_q0_shell_core_0.004_shuffle` | index_comparison |     14.642 |                  — |

### Boxes: algorithm 2

| Case                                  | Cohort               | grid512_box | Selected / fastest |
| ------------------------------------- | -------------------- | ----------: | -----------------: |
| `box_validation_a2_a_q1_sheet_volume` | index_comparison     |      19.577 |                  — |
| `box_validation_a2_a_q1_power_18`     | index_comparison     |      22.264 |                  — |
| `box_compaction_full_allrgb_oklab`    | index_comparison     |      51.237 |                  — |
| `box_compaction_full_warm_ramp`       | index_comparison     |      11.831 |                  — |
| `box_profile_a2_q1_sheet_volume`      | instrumented_profile |      19.872 |                  — |

## box_repeats

Evaluation: index comparison; not dispatch-fit timings. Outcomes: `{"completed": 6}`.

### Box_repeats: algorithm 2

| Case                                         | Cohort                    | grid512 | grid512_box | spread | Selected / fastest |
| -------------------------------------------- | ------------------------- | ------: | ----------: | -----: | -----------------: |
| `box_repeat_validation_a2_a_q1_power_18`     | reversed_full_size_repeat |  82.334 |      21.828 | 27.333 |                  — |
| `box_repeat_validation_a2_a_q1_sheet_volume` | reversed_full_size_repeat |  61.281 |      19.150 | 22.683 |                  — |
