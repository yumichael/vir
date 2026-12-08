# Integer-width timing tables

Times are seconds. Hot growth is the median of repeated fresh growths within one compiled worker; bracketed values give the measured minimum and maximum. First-call excess estimates growth compilation and initialization overhead. See the [report](integer_width.md) for exclusions and interpretation.

## Full

Raw measurements: [integer_width_full.jsonl](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/integer_width_full.jsonl"); [source and workload manifest](results/integer_width_full.metadata.json).

| Case                                |             `current` hot |               `int32` hot |               `int64` hot |
| ----------------------------------- | ------------------------: | ------------------------: | ------------------------: |
| `a0_rgb_~`                          |    11.637 [11.583–11.690] |    11.554 [11.501–11.607] |    13.190 [13.066–13.315] |
| `a0_oklab_ok_h~`                    |       9.305 [9.168–9.442] |       9.370 [9.253–9.486] |    10.294 [10.138–10.450] |
| `a0_oklab_ok_C~`                    |    11.186 [11.182–11.189] |    11.745 [11.335–12.156] |    13.048 [12.145–13.951] |
| `a1_rgb_~_arithmetic_mean`          |    12.758 [12.325–13.192] |    12.359 [12.097–12.621] |    13.448 [13.355–13.540] |
| `a1_oklab_ok_h~_arithmetic_mean`    |    19.363 [19.333–19.393] |    19.382 [19.281–19.484] |    19.820 [19.666–19.974] |
| `a1_oklab_ok_C~_arithmetic_mean`    |    14.542 [14.538–14.546] |    14.304 [14.253–14.355] |    15.725 [15.672–15.779] |
| `a1_rgb_~_coordinate_minimum`       |    13.040 [13.039–13.040] |    12.551 [12.453–12.650] |    13.804 [13.748–13.859] |
| `a1_oklab_ok_h~_coordinate_minimum` |    39.692 [38.819–40.566] |    37.024 [36.669–37.378] |    39.324 [39.048–39.600] |
| `a1_oklab_ok_C~_coordinate_minimum` |    31.326 [31.192–31.461] |    30.910 [30.818–31.003] |    36.464 [36.238–36.691] |
| `a1_rgb_~_coordinate_maximum`       |    15.638 [15.566–15.709] |    15.176 [14.900–15.452] |    16.972 [16.954–16.989] |
| `a1_oklab_ok_h~_coordinate_maximum` |    39.567 [39.337–39.796] |    38.080 [37.867–38.293] |    39.970 [39.683–40.256] |
| `a1_oklab_ok_C~_coordinate_maximum` |    26.200 [26.065–26.335] |    25.779 [25.412–26.146] |    28.254 [28.012–28.496] |
| `a2_rgb_~`                          |    38.535 [38.407–38.663] |    38.407 [38.369–38.445] |    38.557 [38.417–38.696] |
| `a2_oklab_ok_h~`                    |    10.737 [10.611–10.862] |    10.731 [10.658–10.804] |    11.445 [11.414–11.476] |
| `a2_oklab_ok_C~`                    |    13.969 [13.862–14.077] |    14.253 [14.044–14.461] |    15.194 [15.185–15.203] |
| `a0_rgb_hue_stride`                 |    10.232 [10.044–10.420] |       9.898 [9.813–9.984] |    11.036 [10.847–11.225] |
| `a1_oklab_hue_stride_min`           |    30.798 [30.773–30.822] |    31.872 [31.726–32.018] |    36.310 [35.920–36.700] |
| `a2_rgb_corner_stride`              |       8.605 [8.413–8.798] |       8.323 [8.213–8.433] |       9.413 [9.407–9.419] |
| `a0_clumps`                         |    32.692 [32.565–32.820] |    32.124 [32.123–32.125] |    34.566 [34.562–34.571] |
| `a1_line_min`                       | 157.592 [157.253–157.931] | 155.979 [155.757–156.201] | 172.257 [171.765–172.749] |
| `a2_constant`                       |    59.820 [59.586–60.054] |    60.165 [59.955–60.375] |    68.743 [68.521–68.965] |
| `a0_rgb_eight`                      |    11.969 [11.898–12.039] |    10.946 [10.757–11.135] |    12.811 [12.750–12.872] |
| `a1_oklab_eight_min`                |    51.512 [51.426–51.597] |    51.119 [51.035–51.203] |    56.052 [55.975–56.130] |
| `a2_oklab_eight`                    |    11.293 [11.242–11.344] |    11.259 [11.148–11.370] |    11.846 [11.750–11.943] |

First-call excess and whole-worker peak RSS, respectively (seconds / GiB):

| Case                                |   `current` |     `int32` |     `int64` |
| ----------------------------------- | ----------: | ----------: | ----------: |
| `a0_rgb_~`                          | 7.49 / 4.07 | 7.50 / 3.32 | 7.21 / 3.10 |
| `a0_oklab_ok_h~`                    | 7.78 / 4.26 | 7.59 / 4.27 | 7.56 / 4.25 |
| `a0_oklab_ok_C~`                    | 7.72 / 4.14 | 7.65 / 4.14 | 8.35 / 4.13 |
| `a1_rgb_~_arithmetic_mean`          | 7.12 / 2.68 | 7.36 / 2.69 | 6.93 / 4.07 |
| `a1_oklab_ok_h~_arithmetic_mean`    | 7.28 / 4.23 | 7.44 / 4.22 | 6.81 / 4.63 |
| `a1_oklab_ok_C~_arithmetic_mean`    | 7.08 / 4.11 | 7.13 / 4.13 | 6.64 / 4.51 |
| `a1_rgb_~_coordinate_minimum`       | 6.95 / 3.87 | 7.09 / 2.69 | 6.63 / 2.92 |
| `a1_oklab_ok_h~_coordinate_minimum` | 7.06 / 4.24 | 7.26 / 4.26 | 6.73 / 4.33 |
| `a1_oklab_ok_C~_coordinate_minimum` | 7.42 / 4.11 | 7.61 / 4.13 | 7.29 / 4.26 |
| `a1_rgb_~_coordinate_maximum`       | 7.17 / 2.68 | 7.29 / 2.69 | 6.82 / 2.92 |
| `a1_oklab_ok_h~_coordinate_maximum` | 7.33 / 4.24 | 7.37 / 4.26 | 6.81 / 4.46 |
| `a1_oklab_ok_C~_coordinate_maximum` | 7.11 / 4.11 | 7.26 / 4.14 | 6.81 / 4.25 |
| `a2_rgb_~`                          | 2.34 / 3.76 | 2.50 / 3.14 | 2.28 / 4.50 |
| `a2_oklab_ok_h~`                    | 7.60 / 4.25 | 9.20 / 4.29 | 7.23 / 4.93 |
| `a2_oklab_ok_C~`                    | 7.58 / 4.62 | 9.35 / 4.17 | 7.33 / 4.93 |
| `a0_rgb_hue_stride`                 | 7.54 / 3.28 | 7.47 / 3.18 | 7.27 / 3.61 |
| `a1_oklab_hue_stride_min`           | 7.27 / 3.95 | 7.24 / 3.70 | 7.11 / 4.58 |
| `a2_rgb_corner_stride`              | 2.35 / 4.34 | 2.65 / 3.72 | 2.43 / 4.88 |
| `a0_clumps`                         | 5.11 / 3.54 | 5.02 / 2.86 | 4.85 / 3.78 |
| `a1_line_min`                       | 4.69 / 3.40 | 4.81 / 2.82 | 4.57 / 3.64 |
| `a2_constant`                       | 3.11 / 4.55 | 3.64 / 3.87 | 2.99 / 4.92 |
| `a0_rgb_eight`                      | 7.38 / 3.25 | 7.26 / 2.70 | 7.06 / 3.60 |
| `a1_oklab_eight_min`                | 7.10 / 4.14 | 7.45 / 4.14 | 6.87 / 4.97 |
| `a2_oklab_eight`                    | 7.61 / 4.25 | 9.36 / 4.29 | 7.32 / 4.93 |

## Screen

Raw measurements: [integer_width_screen.jsonl](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/integer_width_screen.jsonl"); [source and workload manifest](results/integer_width_screen.metadata.json).

| Case                                |          `index32` hot |            `int64` hot |
| ----------------------------------- | ---------------------: | ---------------------: |
| `a0_rgb_~`                          |    1.045 [1.038–1.051] |    1.130 [1.129–1.132] |
| `a0_oklab_ok_h~`                    |    0.710 [0.706–0.713] |    0.795 [0.785–0.804] |
| `a0_oklab_ok_C~`                    |    0.682 [0.679–0.684] |    0.793 [0.789–0.797] |
| `a1_rgb_~_arithmetic_mean`          |    1.055 [1.039–1.071] |    1.157 [1.154–1.161] |
| `a1_oklab_ok_h~_arithmetic_mean`    |    1.713 [1.709–1.718] |    1.818 [1.796–1.841] |
| `a1_oklab_ok_C~_arithmetic_mean`    |    1.065 [1.058–1.071] |    1.184 [1.179–1.189] |
| `a1_rgb_~_coordinate_minimum`       |    1.259 [1.248–1.271] |    1.367 [1.356–1.377] |
| `a1_oklab_ok_h~_coordinate_minimum` |    2.846 [2.843–2.850] |    2.994 [2.991–2.996] |
| `a1_oklab_ok_C~_coordinate_minimum` |    1.721 [1.713–1.730] |    1.856 [1.830–1.882] |
| `a1_rgb_~_coordinate_maximum`       |    1.294 [1.284–1.303] |    1.404 [1.399–1.409] |
| `a1_oklab_ok_h~_coordinate_maximum` |    3.502 [3.497–3.507] |    3.597 [3.592–3.603] |
| `a1_oklab_ok_C~_coordinate_maximum` |    1.656 [1.654–1.658] |    1.795 [1.764–1.826] |
| `a2_rgb_~`                          |    2.643 [2.634–2.651] |    2.940 [2.931–2.950] |
| `a2_oklab_ok_h~`                    |    1.160 [1.150–1.170] |    1.224 [1.216–1.232] |
| `a2_oklab_ok_C~`                    |    1.609 [1.528–1.689] |    1.676 [1.661–1.690] |
| `a0_rgb_hue_stride`                 |    1.021 [1.002–1.040] |    1.123 [1.108–1.139] |
| `a1_oklab_hue_stride_min`           |    1.886 [1.885–1.887] |    1.888 [1.849–1.927] |
| `a2_rgb_corner_stride`              |    0.901 [0.881–0.920] |    0.898 [0.892–0.904] |
| `a0_rgb_corner_stride`              |    1.015 [1.009–1.021] |    1.099 [1.086–1.112] |
| `a0_clumps`                         |    3.278 [3.264–3.293] |    3.444 [3.408–3.481] |
| `a1_line_min`                       |    7.914 [7.907–7.921] |    8.908 [8.796–9.020] |
| `a1_repeats_max`                    |    2.684 [2.673–2.695] |    2.787 [2.766–2.809] |
| `a2_repeated`                       |    3.929 [3.926–3.931] |    4.169 [4.156–4.181] |
| `a2_constant`                       |    3.397 [3.385–3.410] |    3.845 [3.834–3.855] |
| `a0_rgb_eight`                      |    1.164 [1.139–1.188] |    1.274 [1.272–1.276] |
| `a1_oklab_eight_min`                |    3.198 [3.191–3.204] |    3.491 [3.438–3.545] |
| `a2_oklab_eight`                    |    1.266 [1.239–1.293] |    1.300 [1.296–1.303] |
| `a0_rgb_linf`                       |    0.926 [0.918–0.935] |    1.027 [1.015–1.040] |
| `a1_oklab_linf_max`                 |    2.778 [2.757–2.799] |    2.954 [2.925–2.982] |
| `a2_rgb_l3_canvas`                  |    0.901 [0.890–0.911] |    0.934 [0.928–0.940] |
| `a0_rgb_lp`                         |    4.537 [4.534–4.541] |    4.608 [4.583–4.634] |
| `a0_forced_fixed`                   | 10.494 [10.352–10.637] | 11.264 [11.258–11.269] |
| `a1_forced_hierarchy`               |    3.925 [3.911–3.939] |    4.115 [4.100–4.130] |

First-call excess and whole-worker peak RSS, respectively (seconds / GiB):

| Case                                |   `index32` |     `int64` |
| ----------------------------------- | ----------: | ----------: |
| `a0_rgb_~`                          | 7.31 / 0.73 | 6.80 / 0.76 |
| `a0_oklab_ok_h~`                    | 7.29 / 0.83 | 6.90 / 1.10 |
| `a0_oklab_ok_C~`                    | 7.24 / 0.83 | 6.95 / 1.09 |
| `a1_rgb_~_arithmetic_mean`          | 6.66 / 0.70 | 6.38 / 0.73 |
| `a1_oklab_ok_h~_arithmetic_mean`    | 6.77 / 1.06 | 6.39 / 1.28 |
| `a1_oklab_ok_C~_arithmetic_mean`    | 6.81 / 1.06 | 6.41 / 1.27 |
| `a1_rgb_~_coordinate_minimum`       | 6.76 / 0.85 | 6.41 / 0.74 |
| `a1_oklab_ok_h~_coordinate_minimum` | 6.89 / 1.06 | 6.56 / 1.30 |
| `a1_oklab_ok_C~_coordinate_minimum` | 6.85 / 1.06 | 6.52 / 1.30 |
| `a1_rgb_~_coordinate_maximum`       | 6.81 / 0.95 | 6.46 / 1.05 |
| `a1_oklab_ok_h~_coordinate_maximum` | 6.88 / 1.06 | 6.59 / 1.30 |
| `a1_oklab_ok_C~_coordinate_maximum` | 6.93 / 1.06 | 6.54 / 1.30 |
| `a2_rgb_~`                          | 2.26 / 0.72 | 2.21 / 0.78 |
| `a2_oklab_ok_h~`                    | 7.69 / 1.40 | 7.40 / 1.79 |
| `a2_oklab_ok_C~`                    | 8.61 / 1.39 | 7.95 / 1.79 |
| `a0_rgb_hue_stride`                 | 8.03 / 0.80 | 7.62 / 0.83 |
| `a1_oklab_hue_stride_min`           | 7.80 / 1.12 | 7.29 / 1.36 |
| `a2_rgb_corner_stride`              | 2.39 / 0.75 | 2.33 / 0.82 |
| `a0_rgb_corner_stride`              | 7.91 / 0.92 | 7.53 / 0.80 |
| `a0_clumps`                         | 5.49 / 0.76 | 5.19 / 0.81 |
| `a1_line_min`                       | 4.99 / 0.77 | 4.84 / 0.84 |
| `a1_repeats_max`                    | 4.80 / 0.74 | 4.63 / 0.80 |
| `a2_repeated`                       | 4.66 / 1.23 | 4.50 / 1.80 |
| `a2_constant`                       | 3.13 / 0.81 | 3.06 / 0.85 |
| `a0_rgb_eight`                      | 7.51 / 0.79 | 7.35 / 0.82 |
| `a1_oklab_eight_min`                | 7.24 / 1.12 | 6.89 / 1.30 |
| `a2_oklab_eight`                    | 7.74 / 1.40 | 7.40 / 1.85 |
| `a0_rgb_linf`                       | 7.67 / 0.80 | 7.30 / 0.82 |
| `a1_oklab_linf_max`                 | 5.05 / 1.18 | 4.91 / 1.35 |
| `a2_rgb_l3_canvas`                  | 2.45 / 0.75 | 2.36 / 0.82 |
| `a0_rgb_lp`                         | 3.46 / 0.85 | 3.33 / 0.95 |
| `a0_forced_fixed`                   | 2.67 / 0.83 | 2.49 / 0.86 |
| `a1_forced_hierarchy`               | 3.05 / 0.63 | 2.88 / 0.65 |

## Confirmation

Raw measurements: [integer_width_confirmation.jsonl](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/integer_width_confirmation.jsonl"); [source and workload manifest](results/integer_width_confirmation.metadata.json).

| Case                                |          `current` hot |            `int32` hot |            `int64` hot |
| ----------------------------------- | ---------------------: | ---------------------: | ---------------------: |
| `a1_oklab_ok_h~_coordinate_minimum` | 43.249 [43.122–43.376] | 42.600 [42.591–42.608] | 45.268 [45.039–45.496] |

First-call excess and whole-worker peak RSS, respectively (seconds / GiB):

| Case                                |   `current` |     `int32` |     `int64` |
| ----------------------------------- | ----------: | ----------: | ----------: |
| `a1_oklab_ok_h~_coordinate_minimum` | 7.17 / 4.24 | 7.21 / 4.26 | 6.77 / 4.33 |

## Attribution

Raw measurements: [integer_width_attribution.jsonl](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/integer_width_attribution.jsonl"); [source and workload manifest](results/integer_width_attribution.metadata.json).

| Case       |          `current` hot |          `color64` hot |          `pixel64` hot |            `int32` hot |            `int64` hot |
| ---------- | ---------------------: | ---------------------: | ---------------------: | ---------------------: | ---------------------: |
| `a2_rgb_~` | 35.561 [35.531–35.579] | 35.437 [35.390–35.577] | 35.950 [35.883–36.204] | 36.139 [35.733–36.150] | 36.451 [36.365–36.459] |

First-call excess and whole-worker peak RSS, respectively (seconds / GiB):

| Case       |   `current` |   `color64` |   `pixel64` |     `int32` |     `int64` |
| ---------- | ----------: | ----------: | ----------: | ----------: | ----------: |
| `a2_rgb_~` | 2.36 / 3.76 | 2.32 / 4.00 | 2.33 / 3.82 | 2.55 / 3.14 | 2.28 / 4.13 |

## Eight confirmation

Raw measurements: [integer_width_eight_confirmation.jsonl](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/integer_width_eight_confirmation.jsonl"); [source and workload manifest](results/integer_width_eight_confirmation.metadata.json).

| Case           |          `current` hot |            `int32` hot |
| -------------- | ---------------------: | ---------------------: |
| `a0_rgb_eight` | 11.360 [11.282–11.455] | 10.610 [10.365–11.029] |

First-call excess and whole-worker peak RSS, respectively (seconds / GiB):

| Case           |   `current` |     `int32` |
| -------------- | ----------: | ----------: |
| `a0_rgb_eight` | 7.37 / 4.57 | 7.30 / 3.82 |
