# Adversarial runtime validation tables

Generated from the frozen 48-input prospective comparison by `summarize_runtime_adversaries.py` with `--validation-markdown`. Each input has six candidate attempts at 4096x4096 with 24 starts. Times are complete growth, including index construction; preparation and image encoding are excluded. A capped time is a lower bound, not a completed render.

Attempt outcomes: `{"completed": 258, "growth_timeout": 30}`; unstarted: 0. Ratios below use completed comparisons only; selected caps remain explicit.

| Policy | Selected completions | Selected caps | Median completed ratio | Worst completed ratio |
| ------ | -------------------: | ------------: | ---------------------: | --------------------: |
| R4     |                   45 |             3 |                  1.041 |                 3.696 |
| R5     |                   45 |             3 |                  1.041 |                 3.696 |
| R6     |                   46 |             2 |                  1.041 |                 3.719 |
| R7     |                   46 |             2 |                  1.043 |                 3.719 |

Classic R4 and R5 selections share the same measured R5 attempt. Algorithm 2 shares R5 with R6. R7 uses its predeclared mapping to R6, R5, or `spread_tie`; it does not select the fastest observed time. The resolved backend identifies aliases. Compilation/warm-up is logged separately and is not total setup time. Peak RSS covers the entire worker process.

## validation_camouflage_digital_a0_a_q0

`a=0`, `q=0`, `nra=a`. Fastest completed growth: 24.910 seconds. R7 uses `offsetbounded_guard128_to128_p512_f16_plain`; status: `completed`.

| Candidate        | Resolved backend                              | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard128_to128_p512_f16_plain`               |         27.048 |                       6.109 |        4.406 |
| `r6`             | `offsetbounded_guard128_to128_p512_f16_plain` |         25.901 |                       6.192 |        5.002 |
| `grid128_box`    | `grid128_box`                                 |         27.269 |                       1.908 |        4.441 |
| `adaptive128_32` | `adaptive128_32`                              |         24.910 |                       4.115 |        4.431 |
| `spread_tie`     | `spread_tie`                                  |         85.784 |                       1.906 |        5.319 |
| `tight`          | `tight`                                       |         25.326 |                       2.479 |        5.246 |

## validation_camouflage_digital_a0_a_q1

`a=0`, `q=1`, `nra=a`. Fastest completed growth: 7.890 seconds. R7 uses `offsetbounded_guard256_to256_p512_f16`; status: `completed`.

| Candidate        | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard256_to256_p512_f16`               |          8.351 |                       6.227 |        4.445 |
| `r6`             | `offsetbounded_guard256_to256_p512_f16` |          7.890 |                       6.218 |        4.602 |
| `grid256_box`    | `grid256_box`                           |          7.983 |                       1.950 |        4.508 |
| `adaptive256_32` | `adaptive256_32`                        |         15.397 |                       4.159 |        4.478 |
| `spread_tie`     | `spread_tie`                            |         30.681 |                       1.913 |        5.325 |
| `tight`          | `tight`                                 |         21.749 |                       2.484 |        5.251 |

## validation_checkerboard29_a0_a_q0

`a=0`, `q=0`, `nra=a`. Fastest completed growth: 7.988 seconds. R7 uses `offsetbounded_guard128_to128_p512_f16_plain`; status: `completed`.

| Candidate        | Resolved backend                              | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard128_to128_p512_f16_plain`               |         13.971 |                       6.150 |        4.525 |
| `r6`             | `offsetbounded_guard128_to128_p512_f16_plain` |         13.899 |                       6.170 |        4.528 |
| `grid128_box`    | `grid128_box`                                 |          7.988 |                       1.907 |        3.941 |
| `adaptive128_32` | `adaptive128_32`                              |         16.818 |                       4.105 |        3.783 |
| `spread_tie`     | `spread_tie`                                  |         21.370 |                       1.901 |        4.802 |
| `tight`          | `tight`                                       |         29.811 |                       2.434 |        4.731 |

## validation_checkerboard29_a0_a_q1

`a=0`, `q=1`, `nra=a`. Fastest completed growth: 7.400 seconds. R7 uses `offsetbounded_guard256_to256_p512_f16`; status: `completed`.

| Candidate        | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard256_to256_p512_f16`               |          7.400 |                       6.237 |        4.458 |
| `r6`             | `offsetbounded_guard256_to256_p512_f16` |         11.763 |                       6.241 |        5.033 |
| `grid256_box`    | `grid256_box`                           |          7.412 |                       1.939 |        4.366 |
| `adaptive256_32` | `adaptive256_32`                        |         17.461 |                       4.199 |        4.336 |
| `spread_tie`     | `spread_tie`                            |         24.096 |                       1.966 |        5.195 |
| `tight`          | `tight`                                 |         33.067 |                       2.499 |        5.107 |

## validation_clump_decoy43_a0_a_q0

`a=0`, `q=0`, `nra=a`. Fastest completed growth: 26.120 seconds. R7 uses `offsetbounded_guard128_to128_p512_f16`; status: `completed`.

| Candidate        | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard128_to128_p512_f16`               |         96.167 |                       6.298 |        4.236 |
| `r6`             | `offsetbounded_guard128_to128_p512_f16` |         96.765 |                       6.299 |        4.251 |
| `grid128_box`    | `grid128_box`                           |           >120 |                       1.967 |        3.610 |
| `adaptive128_32` | `adaptive128_32`                        |         66.190 |                       4.147 |        3.748 |
| `spread_tie`     | `spread_tie`                            |        116.178 |                       1.988 |        4.629 |
| `tight`          | `tight`                                 |         26.120 |                       2.537 |        4.557 |

## validation_clump_decoy43_a0_a_q1

`a=0`, `q=1`, `nra=a`. Fastest completed growth: 26.216 seconds. R7 uses `offsetbounded_guard256_to256_p512_f16`; status: `completed`.

| Candidate        | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard256_to256_p512_f16`               |         96.893 |                       6.289 |        4.341 |
| `r6`             | `offsetbounded_guard256_to256_p512_f16` |         97.504 |                       6.297 |        4.372 |
| `grid256_box`    | `grid256_box`                           |           >120 |                       1.985 |        3.660 |
| `adaptive256_32` | `adaptive256_32`                        |         65.090 |                       4.136 |        3.913 |
| `spread_tie`     | `spread_tie`                            |        113.035 |                       1.902 |        4.646 |
| `tight`          | `tight`                                 |         26.216 |                       2.465 |        4.559 |

## validation_crossed_decoy_a0_a_q0

`a=0`, `q=0`, `nra=a`. Fastest completed growth: 13.493 seconds. R7 uses `offsetbounded_guard128_to128_p512_f16`; status: `completed`.

| Candidate        | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard128_to128_p512_f16`               |         14.250 |                       6.329 |        3.849 |
| `r6`             | `offsetbounded_guard128_to128_p512_f16` |         13.710 |                       6.318 |        3.947 |
| `grid128_box`    | `grid128_box`                           |         13.493 |                       1.964 |        3.764 |
| `adaptive128_32` | `adaptive128_32`                        |         21.418 |                       4.442 |        3.750 |
| `spread_tie`     | `spread_tie`                            |           >120 |                       1.971 |        4.629 |
| `tight`          | `tight`                                 |         31.781 |                       2.531 |        4.558 |

## validation_crossed_decoy_a0_a_q1

`a=0`, `q=1`, `nra=a`. Fastest completed growth: 22.447 seconds. R7 uses `offsetbounded_guard256_to256_p512_f16`; status: `completed`.

| Candidate        | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard256_to256_p512_f16`               |         35.967 |                       6.178 |        3.901 |
| `r6`             | `offsetbounded_guard256_to256_p512_f16` |         23.432 |                       6.177 |        4.503 |
| `grid256_box`    | `grid256_box`                           |         33.515 |                       1.943 |        3.811 |
| `adaptive256_32` | `adaptive256_32`                        |         22.447 |                       4.132 |        3.910 |
| `spread_tie`     | `spread_tie`                            |           >120 |                       1.897 |        4.632 |
| `tight`          | `tight`                                 |         33.590 |                       2.597 |        4.434 |

## validation_crossed_sheets_a0_a_q0

`a=0`, `q=0`, `nra=a`. Fastest completed growth: 11.297 seconds. R7 uses `offsetbounded_guard128_to128_p512_f16`; status: `completed`.

| Candidate        | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard128_to128_p512_f16`               |         11.765 |                       6.295 |        3.817 |
| `r6`             | `offsetbounded_guard128_to128_p512_f16` |         22.663 |                       6.284 |        4.321 |
| `grid128_box`    | `grid128_box`                           |         11.297 |                       1.965 |        3.763 |
| `adaptive128_32` | `adaptive128_32`                        |         21.959 |                       4.195 |        3.751 |
| `spread_tie`     | `spread_tie`                            |        101.569 |                       1.977 |        4.631 |
| `tight`          | `tight`                                 |         26.790 |                       2.534 |        4.560 |

## validation_crossed_sheets_a0_a_q1

`a=0`, `q=1`, `nra=a`. Fastest completed growth: 24.232 seconds. R7 uses `offsetbounded_guard256_to256_p512_f16`; status: `completed`.

| Candidate        | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard256_to256_p512_f16`               |         46.325 |                       6.269 |        3.782 |
| `r6`             | `offsetbounded_guard256_to256_p512_f16` |         25.698 |                       6.263 |        4.511 |
| `grid256_box`    | `grid256_box`                           |         44.520 |                       1.935 |        3.815 |
| `adaptive256_32` | `adaptive256_32`                        |         24.232 |                       4.258 |        3.912 |
| `spread_tie`     | `spread_tie`                            |        101.352 |                       1.985 |        4.634 |
| `tight`          | `tight`                                 |         27.094 |                       2.579 |        4.562 |

## validation_digital_rotated_a0_a_q0

`a=0`, `q=0`, `nra=a`. Fastest completed growth: 14.371 seconds. R7 uses `offsetbounded_guard128_to128_p512_f16_plain`; status: `completed`.

| Candidate        | Resolved backend                              | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard128_to128_p512_f16_plain`               |         14.534 |                       6.154 |        4.204 |
| `r6`             | `offsetbounded_guard128_to128_p512_f16_plain` |         23.858 |                       6.164 |        4.810 |
| `grid128_box`    | `grid128_box`                                 |         14.371 |                       1.922 |        4.128 |
| `adaptive128_32` | `adaptive128_32`                              |         23.160 |                       4.158 |        4.109 |
| `spread_tie`     | `spread_tie`                                  |         96.638 |                       1.915 |        4.990 |
| `tight`          | `tight`                                       |         25.169 |                       2.520 |        4.918 |

## validation_digital_rotated_a0_a_q1

`a=0`, `q=1`, `nra=a`. Fastest completed growth: 6.324 seconds. R7 uses `offsetbounded_guard256_to256_p512_f16`; status: `completed`.

| Candidate        | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard256_to256_p512_f16`               |          6.726 |                       6.311 |        4.645 |
| `r6`             | `offsetbounded_guard256_to256_p512_f16` |          6.722 |                       6.326 |        4.989 |
| `grid256_box`    | `grid256_box`                           |          6.324 |                       1.993 |        4.553 |
| `adaptive256_32` | `adaptive256_32`                        |         15.290 |                       4.269 |        4.649 |
| `spread_tie`     | `spread_tie`                            |         26.809 |                       1.993 |        5.367 |
| `tight`          | `tight`                                 |         22.562 |                       2.614 |        5.295 |

## validation_hollow_offset_a0_a_q0

`a=0`, `q=0`, `nra=a`. Fastest completed growth: 11.314 seconds. R7 uses `offsetbounded_guard128_to128_p512_f16_plain`; status: `completed`.

| Candidate        | Resolved backend                              | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard128_to128_p512_f16_plain`               |         11.789 |                       6.338 |        4.072 |
| `r6`             | `offsetbounded_guard128_to128_p512_f16_plain` |         24.300 |                       6.305 |        4.371 |
| `grid128_box`    | `grid128_box`                                 |         11.314 |                       1.923 |        3.753 |
| `adaptive128_32` | `adaptive128_32`                              |         23.657 |                       4.179 |        3.798 |
| `spread_tie`     | `spread_tie`                                  |         80.008 |                       1.920 |        4.677 |
| `tight`          | `tight`                                       |         27.543 |                       2.448 |        4.606 |

## validation_hollow_offset_a0_a_q1

`a=0`, `q=1`, `nra=a`. Fastest completed growth: 10.891 seconds. R7 uses `offsetbounded_guard256_to256_p512_f16`; status: `completed`.

| Candidate        | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard256_to256_p512_f16`               |         11.371 |                       6.343 |        4.210 |
| `r6`             | `offsetbounded_guard256_to256_p512_f16` |         11.179 |                       6.371 |        4.335 |
| `grid256_box`    | `grid256_box`                           |         10.891 |                       2.037 |        4.240 |
| `adaptive256_32` | `adaptive256_32`                        |         23.182 |                       4.307 |        4.337 |
| `spread_tie`     | `spread_tie`                            |         79.750 |                       2.024 |        5.055 |
| `tight`          | `tight`                                 |         27.386 |                       2.600 |        4.983 |

## validation_late_chirped_a0_a_q0

`a=0`, `q=0`, `nra=a`. Fastest completed growth: 16.906 seconds. R7 uses `offsetbounded_guard128_to128_p512_f16_plain`; status: `completed`.

| Candidate        | Resolved backend                              | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard128_to128_p512_f16_plain`               |         17.408 |                       6.167 |        3.870 |
| `r6`             | `offsetbounded_guard128_to128_p512_f16_plain` |         25.928 |                       6.173 |        4.354 |
| `grid128_box`    | `grid128_box`                                 |         16.906 |                       1.918 |        3.784 |
| `adaptive128_32` | `adaptive128_32`                              |         25.332 |                       4.117 |        3.760 |
| `spread_tie`     | `spread_tie`                                  |        105.403 |                       1.913 |        4.646 |
| `tight`          | `tight`                                       |         25.697 |                       2.435 |        4.591 |

## validation_late_chirped_a0_a_q1

`a=0`, `q=1`, `nra=a`. Fastest completed growth: 15.804 seconds. R7 uses `offsetbounded_guard256_to256_p512_f16`; status: `completed`.

| Candidate        | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard256_to256_p512_f16`               |         18.114 |                       6.261 |        4.312 |
| `r6`             | `offsetbounded_guard256_to256_p512_f16` |         15.929 |                       6.328 |        4.629 |
| `grid256_box`    | `grid256_box`                           |         15.804 |                       1.996 |        4.225 |
| `adaptive256_32` | `adaptive256_32`                        |         25.705 |                       4.283 |        4.322 |
| `spread_tie`     | `spread_tie`                            |        111.520 |                       1.996 |        5.024 |
| `tight`          | `tight`                                 |         27.095 |                       2.589 |        4.967 |

## validation_late_torus_a0_a_q0

`a=0`, `q=0`, `nra=a`. Fastest completed growth: 13.496 seconds. R7 uses `offsetbounded_guard128_to128_p512_f16`; status: `completed`.

| Candidate        | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard128_to128_p512_f16`               |         13.764 |                       6.159 |        4.007 |
| `r6`             | `offsetbounded_guard128_to128_p512_f16` |         25.174 |                       6.216 |        4.474 |
| `grid128_box`    | `grid128_box`                           |         13.496 |                       1.913 |        3.919 |
| `adaptive128_32` | `adaptive128_32`                        |         24.792 |                       4.128 |        3.907 |
| `spread_tie`     | `spread_tie`                            |         99.878 |                       1.903 |        4.802 |
| `tight`          | `tight`                                 |         27.197 |                       2.445 |        4.715 |

## validation_late_torus_a0_a_q1

`a=0`, `q=1`, `nra=a`. Fastest completed growth: 25.571 seconds. R7 uses `offsetbounded_guard256_to256_p512_f16`; status: `completed`.

| Candidate        | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard256_to256_p512_f16`               |         70.433 |                       6.230 |        4.168 |
| `r6`             | `offsetbounded_guard256_to256_p512_f16` |         28.170 |                       6.279 |        4.767 |
| `grid256_box`    | `grid256_box`                           |         67.627 |                       1.942 |        4.077 |
| `adaptive256_32` | `adaptive256_32`                        |         25.571 |                       4.156 |        4.208 |
| `spread_tie`     | `spread_tie`                            |        100.368 |                       1.912 |        4.898 |
| `tight`          | `tight`                                 |         27.103 |                       2.479 |        4.826 |

## validation_torus_radial_a0_a_q0

`a=0`, `q=0`, `nra=a`. Fastest completed growth: 12.694 seconds. R7 uses `offsetbounded_guard128_to128_p512_f16`; status: `completed`.

| Candidate        | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard128_to128_p512_f16`               |         13.669 |                       6.564 |        4.327 |
| `r6`             | `offsetbounded_guard128_to128_p512_f16` |         12.694 |                       6.188 |        3.712 |
| `grid128_box`    | `grid128_box`                           |         41.719 |                       1.902 |        3.749 |
| `adaptive128_32` | `adaptive128_32`                        |         18.699 |                       4.134 |        3.630 |
| `spread_tie`     | `spread_tie`                            |         32.034 |                       1.900 |        4.609 |
| `tight`          | `tight`                                 |         47.828 |                       2.429 |        4.554 |

## validation_torus_radial_a0_a_q1

`a=0`, `q=1`, `nra=a`. Fastest completed growth: 10.179 seconds. R7 uses `offsetbounded_guard256_to256_p512_f16`; status: `completed`.

| Candidate        | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard256_to256_p512_f16`               |         10.192 |                       6.281 |        3.904 |
| `r6`             | `offsetbounded_guard256_to256_p512_f16` |         10.179 |                       6.287 |        3.903 |
| `grid256_box`    | `grid256_box`                           |        102.169 |                       2.001 |        3.814 |
| `adaptive256_32` | `adaptive256_32`                        |         16.297 |                       4.295 |        3.795 |
| `spread_tie`     | `spread_tie`                            |         32.462 |                       1.926 |        4.612 |
| `tight`          | `tight`                                 |         47.294 |                       2.535 |        4.555 |

## validation_torus_thin_a0_a_q0

`a=0`, `q=0`, `nra=a`. Fastest completed growth: 13.065 seconds. R7 uses `adaptive128_32`; status: `completed`.

| Candidate        | Resolved backend | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | ---------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `adaptive128_32` |         13.127 |                       4.108 |        3.626 |
| `r6`             | `adaptive128_32` |         13.065 |                       4.148 |        3.626 |
| `grid128_box`    | `grid128_box`    |         99.063 |                       1.913 |        3.748 |
| `adaptive128_32` | `adaptive128_32` |         13.078 |                       4.186 |        3.627 |
| `spread_tie`     | `spread_tie`     |         16.476 |                       1.912 |        4.609 |
| `tight`          | `tight`          |         82.301 |                       2.447 |        4.583 |

## validation_torus_thin_a0_a_q1

`a=0`, `q=1`, `nra=a`. Fastest completed growth: 12.747 seconds. R7 uses `adaptive256_32`; status: `completed`.

| Candidate        | Resolved backend | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | ---------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `adaptive256_32` |         12.886 |                       4.178 |        3.803 |
| `r6`             | `adaptive256_32` |         12.761 |                       4.130 |        3.805 |
| `grid256_box`    | `grid256_box`    |         64.906 |                       1.947 |        3.813 |
| `adaptive256_32` | `adaptive256_32` |         12.747 |                       4.129 |        3.804 |
| `spread_tie`     | `spread_tie`     |         16.351 |                       1.909 |        4.612 |
| `tight`          | `tight`          |         80.724 |                       2.451 |        4.555 |

## validation_translated_quantized_a0_a_q0

`a=0`, `q=0`, `nra=a`. Fastest completed growth: 20.815 seconds. R7 uses `offsetbounded_guard128_to128_p512_f16`; status: `completed`.

| Candidate        | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard128_to128_p512_f16`               |         21.878 |                       6.196 |        3.846 |
| `r6`             | `offsetbounded_guard128_to128_p512_f16` |         24.827 |                       6.173 |        4.311 |
| `grid128_box`    | `grid128_box`                           |         20.815 |                       1.900 |        3.767 |
| `adaptive128_32` | `adaptive128_32`                        |         27.565 |                       4.560 |        3.747 |
| `spread_tie`     | `spread_tie`                            |        106.119 |                       2.015 |        4.628 |
| `tight`          | `tight`                                 |         27.684 |                       2.573 |        4.557 |

## validation_translated_quantized_a0_a_q1

`a=0`, `q=1`, `nra=a`. Fastest completed growth: 26.619 seconds. R7 uses `offsetbounded_guard256_to256_p512_f16`; status: `completed`.

| Candidate        | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ---------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`             | `guard256_to256_p512_f16`               |           >120 |                       6.286 |        3.772 |
| `r6`             | `offsetbounded_guard256_to256_p512_f16` |         30.187 |                       6.298 |        4.499 |
| `grid256_box`    | `grid256_box`                           |           >120 |                       1.993 |        3.691 |
| `adaptive256_32` | `adaptive256_32`                        |         26.619 |                       4.223 |        3.912 |
| `spread_tie`     | `spread_tie`                            |         97.888 |                       1.901 |        4.631 |
| `tight`          | `tight`                                 |         27.160 |                       2.554 |        4.559 |

## validation_camouflage_digital_a1_mn_q0

`a=1`, `q=0`, `nra=mn`. Fastest completed growth: 14.001 seconds. R7 uses `offsetbounded_guard64_to128_p512_f16`; status: `completed`.

| Candidate                | Resolved backend                       | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------ | -------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`                     | `guard64_to128_p512_f16`               |         14.104 |                       5.919 |        4.403 |
| `r6`                     | `offsetbounded_guard64_to128_p512_f16` |         14.001 |                       5.962 |        4.409 |
| `adaptive128_32`         | `adaptive128_32`                       |         28.755 |                       3.894 |        4.430 |
| `guard64_to128_p512_f16` | `guard64_to128_p512_f16`               |         14.122 |                       5.966 |        4.405 |
| `tight`                  | `tight`                                |         38.296 |                       2.273 |        5.370 |
| `hierarchy`              | `hierarchy`                            |           >120 |                       2.421 |        4.190 |

## validation_checkerboard29_a1_mn_q1

`a=1`, `q=1`, `nra=mn`. Fastest completed growth: 25.748 seconds. R7 uses `offsetbounded_guard128_to256_p512_f16`; status: `completed`.

| Candidate                 | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`                      | `guard128_to256_p512_f16`               |         25.748 |                       5.954 |        5.085 |
| `r6`                      | `offsetbounded_guard128_to256_p512_f16` |         25.772 |                       5.995 |        5.085 |
| `adaptive256_32`          | `adaptive256_32`                        |         29.706 |                       3.927 |        4.335 |
| `guard128_to256_p512_f16` | `guard128_to256_p512_f16`               |         25.790 |                       5.978 |        5.055 |
| `tight`                   | `tight`                                 |         53.026 |                       2.301 |        5.234 |
| `hierarchy`               | `hierarchy`                             |         82.424 |                       2.406 |        4.078 |

## validation_clump_decoy43_a1_mx_q1

`a=1`, `q=1`, `nra=mx`. Fastest completed growth: 37.211 seconds. R7 uses `adaptive256_32`; status: `completed`.

| Candidate                 | Resolved backend          | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | ------------------------- | -------------: | --------------------------: | -----------: |
| `r5`                      | `adaptive256_32`          |        113.004 |                       3.840 |        3.910 |
| `r6`                      | `adaptive256_32`          |        112.156 |                       3.804 |        3.911 |
| `adaptive256_32`          | `adaptive256_32`          |        113.062 |                       3.814 |        3.910 |
| `guard128_to256_p512_f16` | `guard128_to256_p512_f16` |           >120 |                       5.888 |        4.187 |
| `tight`                   | `tight`                   |         37.211 |                       2.223 |        4.686 |
| `hierarchy`               | `hierarchy`               |           >120 |                       2.305 |        3.379 |

## validation_crossed_decoy_a1_mx_q0

`a=1`, `q=0`, `nra=mx`. Fastest completed growth: 13.079 seconds. R7 uses `adaptive128_32`; status: `completed`.

| Candidate                | Resolved backend         | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------ | ------------------------ | -------------: | --------------------------: | -----------: |
| `r5`                     | `adaptive128_32`         |         25.100 |                       3.798 |        3.874 |
| `r6`                     | `adaptive128_32`         |         25.154 |                       3.790 |        3.874 |
| `adaptive128_32`         | `adaptive128_32`         |         25.384 |                       3.803 |        3.873 |
| `guard64_to128_p512_f16` | `guard64_to128_p512_f16` |         13.079 |                       5.847 |        4.258 |
| `tight`                  | `tight`                  |         49.723 |                       2.196 |        4.684 |
| `hierarchy`              | `hierarchy`              |           >120 |                       2.296 |        3.378 |

## validation_crossed_sheets_a1_mn_q1

`a=1`, `q=1`, `nra=mn`. Fastest completed growth: 18.008 seconds. R7 uses `adaptive256_32`; status: `completed`.

| Candidate                 | Resolved backend          | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | ------------------------- | -------------: | --------------------------: | -----------: |
| `r5`                      | `adaptive256_32`          |         36.845 |                       3.828 |        4.036 |
| `r6`                      | `adaptive256_32`          |         33.296 |                       3.865 |        4.065 |
| `adaptive256_32`          | `adaptive256_32`          |         33.394 |                       3.875 |        4.036 |
| `guard128_to256_p512_f16` | `guard128_to256_p512_f16` |         18.008 |                       5.863 |        3.752 |
| `tight`                   | `tight`                   |         51.321 |                       2.207 |        4.689 |
| `hierarchy`               | `hierarchy`               |           >120 |                       2.301 |        3.382 |

## validation_digital_rotated_a1_a_q0

`a=1`, `q=0`, `nra=a`. Fastest completed growth: 28.046 seconds. R7 uses `offsetbounded_guard64_to128_p512_f16`; status: `completed`.

| Candidate                | Resolved backend                       | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------ | -------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`                     | `guard64_to128_p512_f16`               |         28.507 |                       5.863 |        4.780 |
| `r6`                     | `offsetbounded_guard64_to128_p512_f16` |         28.586 |                       5.888 |        4.671 |
| `adaptive128_32`         | `adaptive128_32`                       |         28.046 |                       3.911 |        4.110 |
| `guard64_to128_p512_f16` | `guard64_to128_p512_f16`               |         28.767 |                       5.879 |        4.815 |
| `tight`                  | `tight`                                |         35.415 |                       2.195 |        4.792 |
| `hierarchy`              | `hierarchy`                            |         77.995 |                       2.304 |        3.995 |

## validation_hollow_offset_a1_mx_q0

`a=1`, `q=0`, `nra=mx`. Fastest completed growth: 28.420 seconds. R7 uses `offsetbounded_guard64_to128_p512_f16`; status: `completed`.

| Candidate                | Resolved backend                       | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------ | -------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`                     | `guard64_to128_p512_f16`               |         28.451 |                       5.861 |        4.142 |
| `r6`                     | `offsetbounded_guard64_to128_p512_f16` |         28.687 |                       5.879 |        4.148 |
| `adaptive128_32`         | `adaptive128_32`                       |         43.073 |                       3.808 |        3.923 |
| `guard64_to128_p512_f16` | `guard64_to128_p512_f16`               |         28.420 |                       5.866 |        4.147 |
| `tight`                  | `tight`                                |         59.102 |                       2.181 |        4.734 |
| `hierarchy`              | `hierarchy`                            |           >120 |                       2.286 |        3.429 |

## validation_late_chirped_a1_a_q1

`a=1`, `q=1`, `nra=a`. Fastest completed growth: 11.588 seconds. R7 uses `offsetbounded_guard128_to256_p512_f16`; status: `completed`.

| Candidate                 | Resolved backend                        | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | --------------------------------------- | -------------: | --------------------------: | -----------: |
| `r5`                      | `guard128_to256_p512_f16`               |         12.187 |                       6.229 |        4.378 |
| `r6`                      | `offsetbounded_guard128_to256_p512_f16` |         12.677 |                       6.258 |        4.454 |
| `adaptive256_32`          | `adaptive256_32`                        |         26.922 |                       3.823 |        4.444 |
| `guard128_to256_p512_f16` | `guard128_to256_p512_f16`               |         11.588 |                       5.902 |        4.376 |
| `tight`                   | `tight`                                 |         36.193 |                       2.223 |        5.092 |
| `hierarchy`               | `hierarchy`                             |         80.963 |                       2.292 |        3.788 |

## validation_late_torus_a1_mn_q0

`a=1`, `q=0`, `nra=mn`. Fastest completed growth: 23.928 seconds. R7 uses `adaptive128_32`; status: `completed`.

| Candidate                | Resolved backend         | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------ | ------------------------ | -------------: | --------------------------: | -----------: |
| `r5`                     | `adaptive128_32`         |         34.267 |                       3.901 |        3.923 |
| `r6`                     | `adaptive128_32`         |         33.919 |                       3.885 |        3.924 |
| `adaptive128_32`         | `adaptive128_32`         |         36.196 |                       3.866 |        4.048 |
| `guard64_to128_p512_f16` | `guard64_to128_p512_f16` |         23.928 |                       6.245 |        4.377 |
| `tight`                  | `tight`                  |         51.828 |                       2.400 |        4.464 |
| `hierarchy`              | `hierarchy`              |         99.442 |                       2.399 |        3.533 |

## validation_torus_radial_a1_mx_q1

`a=1`, `q=1`, `nra=mx`. Fastest completed growth: 56.713 seconds. R7 uses `adaptive256_32`; status: `completed`.

| Candidate                 | Resolved backend          | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | ------------------------- | -------------: | --------------------------: | -----------: |
| `r5`                      | `adaptive256_32`          |         58.668 |                       3.820 |        4.625 |
| `r6`                      | `adaptive256_32`          |         59.108 |                       3.834 |        4.625 |
| `adaptive256_32`          | `adaptive256_32`          |         59.177 |                       3.837 |        4.624 |
| `guard128_to256_p512_f16` | `guard128_to256_p512_f16` |         56.713 |                       5.878 |        4.571 |
| `tight`                   | `tight`                   |           >120 |                       2.225 |        4.306 |
| `hierarchy`               | `hierarchy`               |           >120 |                       2.310 |        3.419 |

## validation_torus_thin_a1_a_q0

`a=1`, `q=0`, `nra=a`. Fastest completed growth: 23.372 seconds. R7 uses `adaptive128_32`; status: `completed`.

| Candidate                | Resolved backend         | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------ | ------------------------ | -------------: | --------------------------: | -----------: |
| `r5`                     | `adaptive128_32`         |         23.372 |                       3.817 |        3.695 |
| `r6`                     | `adaptive128_32`         |         23.418 |                       3.774 |        3.694 |
| `adaptive128_32`         | `adaptive128_32`         |         23.473 |                       3.829 |        3.694 |
| `guard64_to128_p512_f16` | `guard64_to128_p512_f16` |         24.101 |                       5.849 |        4.212 |
| `tight`                  | `tight`                  |           >120 |                       2.283 |        4.303 |
| `hierarchy`              | `hierarchy`              |         29.614 |                       2.323 |        3.477 |

## validation_translated_quantized_a1_a_q1

`a=1`, `q=1`, `nra=a`. Fastest completed growth: 21.332 seconds. R7 uses `adaptive256_32`; status: `completed`.

| Candidate                 | Resolved backend          | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | ------------------------- | -------------: | --------------------------: | -----------: |
| `r5`                      | `adaptive256_32`          |         29.923 |                       3.828 |        4.036 |
| `r6`                      | `adaptive256_32`          |         29.878 |                       3.810 |        4.036 |
| `adaptive256_32`          | `adaptive256_32`          |         29.643 |                       3.824 |        4.035 |
| `guard128_to256_p512_f16` | `guard128_to256_p512_f16` |         21.332 |                       5.891 |        3.976 |
| `tight`                   | `tight`                   |         35.623 |                       2.216 |        4.683 |
| `hierarchy`               | `hierarchy`               |         46.111 |                       2.287 |        3.504 |

## validation_camouflage_digital_a2_a_q0

`a=2`, `q=0`, `nra=a`. Fastest completed growth: 36.986 seconds. R7 uses `lattice_expand8`; status: `completed`.

| Candidate                 | Resolved backend          | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | ------------------------- | -------------: | --------------------------: | -----------: |
| `r4`                      | `lattice`                 |         36.986 |                       2.324 |        4.448 |
| `r5`                      | `lattice_expand8`         |         36.998 |                       2.481 |        4.448 |
| `adaptive128_32`          | `adaptive128_32`          |         78.637 |                       4.851 |        4.378 |
| `spread_tie`              | `spread_tie`              |         80.153 |                       2.915 |        5.285 |
| `guard512_to128_p512_f64` | `guard512_to128_p512_f64` |         65.530 |                       6.720 |        5.053 |
| `grid512_unique_box`      | `grid512_unique_box`      |         63.491 |                       2.620 |        5.092 |

## validation_checkerboard29_a2_a_q1

`a=2`, `q=1`, `nra=a`. Fastest completed growth: 15.584 seconds. R7 uses `guard512_to256_p512_f64`; status: `completed`.

| Candidate                 | Resolved backend          | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | ------------------------- | -------------: | --------------------------: | -----------: |
| `r4`                      | `guard512_to256_p512_f64` |         16.018 |                       6.683 |        4.916 |
| `r5`                      | `guard512_to256_p512_f64` |         15.845 |                       6.660 |        4.915 |
| `adaptive256_32`          | `adaptive256_32`          |         29.536 |                       4.715 |        5.205 |
| `spread_tie`              | `spread_tie`              |         28.440 |                       2.846 |        5.274 |
| `guard512_to256_p512_f64` | `guard512_to256_p512_f64` |         15.972 |                       6.661 |        4.915 |
| `grid512_unique_box`      | `grid512_unique_box`      |         15.584 |                       2.552 |        4.952 |

## validation_clump_decoy43_a2_a_q1

`a=2`, `q=1`, `nra=a`. No candidate completed. R7 uses `compactguard256_to256_p512_f64`; status: `growth_timeout`.

| Candidate                 | Resolved backend                 | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | -------------------------------- | -------------: | --------------------------: | -----------: |
| `r4`                      | `grid256_unique_box`             |           >120 |                       2.531 |        3.650 |
| `r5`                      | `compactguard256_to256_p512_f64` |           >120 |                       6.590 |        4.235 |
| `adaptive256_32`          | `adaptive256_32`                 |           >120 |                       4.782 |        3.979 |
| `spread_tie`              | `spread_tie`                     |           >120 |                       2.929 |        4.682 |
| `guard512_to256_p512_f64` | `guard512_to256_p512_f64`        |           >120 |                       6.775 |        4.728 |
| `grid512_unique_box`      | `grid512_unique_box`             |           >120 |                       2.649 |        4.129 |

## validation_crossed_decoy_a2_a_q0

`a=2`, `q=0`, `nra=a`. Fastest completed growth: 99.783 seconds. R7 uses `guard512_to128_p512_f64`; status: `growth_timeout`.

| Candidate                 | Resolved backend          | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | ------------------------- | -------------: | --------------------------: | -----------: |
| `r4`                      | `guard512_to128_p512_f64` |           >120 |                       6.806 |        3.079 |
| `r5`                      | `guard512_to128_p512_f64` |           >120 |                       7.063 |        3.156 |
| `adaptive128_32`          | `adaptive128_32`          |         99.783 |                       4.927 |        5.454 |
| `spread_tie`              | `spread_tie`              |           >120 |                       2.813 |        3.238 |
| `guard512_to128_p512_f64` | `guard512_to128_p512_f64` |           >120 |                       6.624 |        3.079 |
| `grid512_unique_box`      | `grid512_unique_box`      |           >120 |                       2.558 |        3.077 |

## validation_crossed_sheets_a2_a_q1

`a=2`, `q=1`, `nra=a`. Fastest completed growth: 41.629 seconds. R7 uses `guard512_to256_p512_f64`; status: `completed`.

| Candidate                 | Resolved backend          | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | ------------------------- | -------------: | --------------------------: | -----------: |
| `r4`                      | `guard512_to256_p512_f64` |         41.644 |                       6.628 |        4.366 |
| `r5`                      | `guard512_to256_p512_f64` |         41.629 |                       6.595 |        4.365 |
| `adaptive256_32`          | `adaptive256_32`          |         62.983 |                       4.677 |        3.885 |
| `spread_tie`              | `spread_tie`              |        119.160 |                       2.823 |        4.726 |
| `guard512_to256_p512_f64` | `guard512_to256_p512_f64` |         43.097 |                       6.992 |        4.740 |
| `grid512_unique_box`      | `grid512_unique_box`      |         43.085 |                       2.794 |        4.651 |

## validation_digital_rotated_a2_a_q0

`a=2`, `q=0`, `nra=a`. Fastest completed growth: 22.320 seconds. R7 uses `lattice_expand8`; status: `completed`.

| Candidate                 | Resolved backend          | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | ------------------------- | -------------: | --------------------------: | -----------: |
| `r4`                      | `lattice`                 |         22.400 |                       2.313 |        4.122 |
| `r5`                      | `lattice_expand8`         |         22.320 |                       2.483 |        4.121 |
| `adaptive128_32`          | `adaptive128_32`          |         56.702 |                       4.832 |        4.184 |
| `spread_tie`              | `spread_tie`              |         80.886 |                       2.903 |        4.959 |
| `guard512_to128_p512_f64` | `guard512_to128_p512_f64` |         59.214 |                       6.732 |        5.390 |
| `grid512_unique_box`      | `grid512_unique_box`      |         41.181 |                       2.618 |        4.764 |

## validation_hollow_offset_a2_a_q0

`a=2`, `q=0`, `nra=a`. Fastest completed growth: 23.785 seconds. R7 uses `lattice_expand8`; status: `completed`.

| Candidate                 | Resolved backend          | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | ------------------------- | -------------: | --------------------------: | -----------: |
| `r4`                      | `lattice`                 |         23.785 |                       2.325 |        3.935 |
| `r5`                      | `lattice_expand8`         |         24.216 |                       2.491 |        3.934 |
| `adaptive128_32`          | `adaptive128_32`          |         57.449 |                       4.894 |        3.996 |
| `spread_tie`              | `spread_tie`              |         83.178 |                       2.848 |        4.646 |
| `guard512_to128_p512_f64` | `guard512_to128_p512_f64` |         44.534 |                       6.726 |        4.662 |
| `grid512_unique_box`      | `grid512_unique_box`      |         42.550 |                       2.627 |        4.576 |

## validation_late_chirped_a2_a_q1

`a=2`, `q=1`, `nra=a`. Fastest completed growth: 50.417 seconds. R7 uses `guard512_to256_p512_f64`; status: `completed`.

| Candidate                 | Resolved backend          | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | ------------------------- | -------------: | --------------------------: | -----------: |
| `r4`                      | `guard512_to256_p512_f64` |         51.186 |                       6.627 |        5.006 |
| `r5`                      | `guard512_to256_p512_f64` |         52.194 |                       6.619 |        5.005 |
| `adaptive256_32`          | `adaptive256_32`          |         99.006 |                       4.718 |        4.860 |
| `spread_tie`              | `spread_tie`              |        117.301 |                       2.833 |        5.103 |
| `guard512_to256_p512_f64` | `guard512_to256_p512_f64` |         50.996 |                       6.624 |        5.006 |
| `grid512_unique_box`      | `grid512_unique_box`      |         50.417 |                       2.553 |        4.920 |

## validation_late_torus_a2_a_q0

`a=2`, `q=0`, `nra=a`. Fastest completed growth: 84.562 seconds. R7 uses `spread_tie`; status: `completed`.

| Candidate                 | Resolved backend          | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | ------------------------- | -------------: | --------------------------: | -----------: |
| `r4`                      | `spread`                  |        100.622 |                       2.849 |        4.771 |
| `r5`                      | `spread`                  |        100.447 |                       2.824 |        4.770 |
| `adaptive128_32`          | `adaptive128_32`          |         88.889 |                       4.812 |        4.350 |
| `spread_tie`              | `spread_tie`              |        107.982 |                       2.916 |        4.835 |
| `guard512_to128_p512_f64` | `guard512_to128_p512_f64` |         84.562 |                       6.756 |        5.950 |
| `grid512_unique_box`      | `grid512_unique_box`      |           >120 |                       2.638 |        4.380 |

## validation_torus_radial_a2_a_q1

`a=2`, `q=1`, `nra=a`. Fastest completed growth: 12.402 seconds. R7 uses `guard512_to256_p512_f64`; status: `completed`.

| Candidate                 | Resolved backend          | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | ------------------------- | -------------: | --------------------------: | -----------: |
| `r4`                      | `guard512_to256_p512_f64` |         12.429 |                       6.829 |        4.288 |
| `r5`                      | `guard512_to256_p512_f64` |         12.402 |                       6.815 |        4.290 |
| `adaptive256_32`          | `adaptive256_32`          |         26.027 |                       4.861 |        6.489 |
| `spread_tie`              | `spread_tie`              |         31.460 |                       2.998 |        3.263 |
| `guard512_to256_p512_f64` | `guard512_to256_p512_f64` |         12.559 |                       6.799 |        3.287 |
| `grid512_unique_box`      | `grid512_unique_box`      |         13.087 |                       2.700 |        3.193 |

## validation_torus_thin_a2_a_q0

`a=2`, `q=0`, `nra=a`. Fastest completed growth: 12.938 seconds. R7 uses `spread_tie`; status: `completed`.

| Candidate                 | Resolved backend          | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | ------------------------- | -------------: | --------------------------: | -----------: |
| `r4`                      | `spread`                  |         13.055 |                       2.855 |        4.513 |
| `r5`                      | `spread`                  |         12.938 |                       2.824 |        4.514 |
| `adaptive128_32`          | `adaptive128_32`          |         14.941 |                       4.840 |        6.805 |
| `spread_tie`              | `spread_tie`              |         14.583 |                       2.920 |        4.703 |
| `guard512_to128_p512_f64` | `guard512_to128_p512_f64` |         14.982 |                       6.778 |        7.881 |
| `grid512_unique_box`      | `grid512_unique_box`      |           >120 |                       2.634 |        4.058 |

## validation_translated_quantized_a2_a_q1

`a=2`, `q=1`, `nra=a`. Fastest completed growth: 50.663 seconds. R7 uses `compactguard512_to256_p512_f64`; status: `completed`.

| Candidate                 | Resolved backend                 | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |
| ------------------------- | -------------------------------- | -------------: | --------------------------: | -----------: |
| `r4`                      | `grid512_unique_box`             |         50.663 |                       2.589 |        4.543 |
| `r5`                      | `compactguard512_to256_p512_f64` |         51.546 |                       6.729 |        4.254 |
| `adaptive256_32`          | `adaptive256_32`                 |         86.943 |                       4.847 |        6.892 |
| `spread_tie`              | `spread_tie`                     |           >120 |                       2.944 |        4.682 |
| `guard512_to256_p512_f64` | `guard512_to256_p512_f64`        |           >120 |                       6.731 |        4.299 |
| `grid512_unique_box`      | `grid512_unique_box`             |         51.139 |                       2.648 |        4.542 |
