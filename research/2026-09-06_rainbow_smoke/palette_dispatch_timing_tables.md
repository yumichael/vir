# Color geometry study: timing tables

The first tables contain all 53 configurations and 244 attempts in the [full-size manifest](results/palette_dispatch_full_cases.json) and [ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_full.jsonl"). Every completed time is one observation in seconds, including index construction and growth. Preparation and cold compilation are separate. `cap 600` means growth did not complete within its 600-second limit; a dash means that candidate was not attempted.

Every case uses 4096×4096 pixels, 24 random starts, four neighbors, and Euclidean color distance. Algorithm 2 holds `hybrid_scan32` fixed for the canvas index. `allrgb_white` means ordering **away from white**. Generator details and experimental-index descriptions are in the [main report](palette_dispatch.md).

## Algorithm 0, RGB

| Case                      |  grid64 | grid128 | balanced |  spread |   tight | hierarchy | adaptive128_32 |
| ------------------------- | ------: | ------: | -------: | ------: | ------: | --------: | -------------: |
| `allrgb_shuffle`          |  15.417 |  28.447 |  133.134 |       — |  35.850 |         — |              — |
| `allrgb_ok_hue`           |  20.495 |  18.472 |   35.405 |       — |  47.953 |         — |              — |
| `allrgb_ok_chroma`        |  18.226 |  12.612 |   60.124 |       — |  34.764 |         — |              — |
| `allrgb_hue_stride24`     |  13.834 |  18.001 |  105.534 |       — |  34.527 |         — |              — |
| `sheet_shuffle`           |  21.810 |  15.134 |  245.723 | 115.815 |  61.168 |    58.453 |         20.477 |
| `tilted_sheet_shuffle`    |  19.143 |  14.145 |  112.728 | 111.554 |  30.837 |    44.159 |         25.034 |
| `axis_line_axis`          |       — | cap 600 |   32.661 |  16.838 | 107.784 |    13.524 |         12.702 |
| `rare_outliers_shuffle`   | cap 600 | cap 600 |  132.842 | 133.159 |  34.726 |   108.576 |         82.782 |
| `very_rare_outliers_axis` |       — | cap 600 |   42.671 |  49.914 |  51.391 |   434.103 |        175.385 |

## Algorithm 0, Oklab

| Case                      | grid128 | grid256 | balanced |  spread |   tight | hierarchy | adaptive128_32 |
| ------------------------- | ------: | ------: | -------: | ------: | ------: | --------: | -------------: |
| `allrgb_shuffle`          |  16.073 |  21.688 |  135.303 |       — |  36.074 |         — |              — |
| `allrgb_ok_hue`           |  18.354 |  12.321 |   32.119 |       — |  35.222 |         — |              — |
| `allrgb_ok_chroma`        |  16.333 |  11.781 |   57.601 |       — |  30.975 |         — |              — |
| `allrgb_hue_stride24`     |  17.110 |  17.519 |  103.548 |       — |  35.475 |         — |              — |
| `sheet_shuffle`           |  23.238 |  16.160 |  118.976 | 111.210 |  30.970 |    39.041 |         25.833 |
| `tilted_sheet_shuffle`    |  21.078 |  14.966 |  114.055 | 113.126 |  31.583 |    37.340 |         26.412 |
| `axis_line_axis`          | cap 600 |       — |   14.338 |  14.672 | cap 600 |    13.682 |         12.936 |
| `rare_outliers_shuffle`   | cap 600 | cap 600 |  132.908 | 133.067 |  35.282 |    90.344 |         84.931 |
| `very_rare_outliers_axis` | cap 600 |       — |   56.404 |  56.784 |  32.931 |    70.547 |         72.364 |

## Algorithm 1, means, RGB

| Case                          | grid64 | octree128 |   tight | hierarchy | adaptive128_32 | adaptive128_8 |
| ----------------------------- | -----: | --------: | ------: | --------: | -------------: | ------------: |
| `allrgb_shuffle`              | 15.130 |    35.387 |  46.416 |   100.701 |         37.190 |             — |
| `allrgb_white`                |      — |    28.133 |  87.525 |   126.833 |         29.135 |        29.198 |
| `axis_line_axis`              |      — |   cap 600 | 282.819 |    27.178 |         21.231 |             — |
| `rare_outliers_axis_reverse`  |      — |   cap 600 |  53.651 |   213.346 |         64.882 |             — |
| `constant_shuffle_zerojitter` |      — |   183.674 | cap 600 |    14.924 |         17.575 |             — |

## Algorithm 1, means, Oklab

| Case                         | grid128 | octree256 |   tight | hierarchy | adaptive256_32 | adaptive256_8 |
| ---------------------------- | ------: | --------: | ------: | --------: | -------------: | ------------: |
| `allrgb_shuffle`             |  17.315 |    35.299 |  47.801 |   104.305 |         36.962 |             — |
| `allrgb_white`               |       — |    31.330 |  97.507 |   139.732 |         32.197 |        34.206 |
| `axis_line_axis`             |       — |   cap 600 | cap 600 |    27.440 |         21.026 |             — |
| `rare_outliers_axis_reverse` |       — |   cap 600 |  35.776 |    48.740 |         40.115 |             — |

## Algorithm 1, minima, RGB

| Case                          | grid64 | octree128 |   tight | hierarchy | adaptive128_32 | adaptive128_8 |
| ----------------------------- | -----: | --------: | ------: | --------: | -------------: | ------------: |
| `allrgb_shuffle`              | 18.268 |    38.055 |  50.311 |   175.173 |         39.420 |             — |
| `allrgb_white`                |      — |    34.929 |  70.223 |   202.542 |         35.555 |        35.935 |
| `axis_line_axis`              |      — |   cap 600 | 230.126 |    28.430 |         24.013 |             — |
| `rare_outliers_axis_reverse`  |      — |   cap 600 |  52.873 |   131.485 |        141.865 |             — |
| `constant_shuffle_zerojitter` |      — |   181.014 | cap 600 |    15.794 |         18.438 |             — |

## Algorithm 1, minima, Oklab

| Case                         | grid128 | octree256 |   tight | hierarchy | adaptive256_32 | adaptive256_8 |
| ---------------------------- | ------: | --------: | ------: | --------: | -------------: | ------------: |
| `allrgb_shuffle`             | 118.381 |    42.474 |  87.379 |   448.102 |         44.096 |             — |
| `allrgb_white`               |       — |    36.241 |  82.096 |   188.946 |         36.741 |        39.440 |
| `axis_line_axis`             |       — |   cap 600 | cap 600 |    29.469 |         25.416 |             — |
| `rare_outliers_axis_reverse` |       — |   cap 600 |  79.476 |   295.302 |        248.119 |             — |

## Algorithm 1, maxima, RGB

| Case           | octree128 |   tight | hierarchy | adaptive128_32 | adaptive128_8 |
| -------------- | --------: | ------: | --------: | -------------: | ------------: |
| `allrgb_white` |   191.650 | 445.479 |   cap 600 |        197.458 |       208.923 |

## Algorithm 1, maxima, Oklab

| Case             | octree256 |   tight | hierarchy | adaptive256_32 |
| ---------------- | --------: | ------: | --------: | -------------: |
| `axis_line_axis` |   411.660 | cap 600 |    25.483 |         20.953 |

## Algorithm 2, RGB

| Case                            | grid128 | grid256 | lattice | balanced |  spread | hierarchy | adaptive128_32 |
| ------------------------------- | ------: | ------: | ------: | -------: | ------: | --------: | -------------: |
| `allrgb_shuffle`                |  95.401 |       — |  38.449 |  123.225 |       — |         — |              — |
| `allrgb_hue_stride24`           |  70.179 |       — |  21.349 |   95.942 |       — |         — |              — |
| `sheet_axis`                    |       — |  94.965 |       — |  179.774 |  22.920 |         — |         25.116 |
| `axis_line_axis`                |       — | cap 600 |       — |   31.155 |  15.407 |         — |         13.130 |
| `rare_outliers_axis_reverse`    |       — | cap 600 |       — |   45.865 |  54.967 |         — |        495.500 |
| `unequal_clumps_shuffle`        |       — | cap 600 |       — |  134.211 | 134.052 |         — |        cap 600 |
| `tiny_clumps_zipper`            |       — | cap 600 |       — |   37.629 |  42.827 |         — |        132.102 |
| `quantized8_shuffle_zerojitter` |       — | cap 600 |       — |  cap 600 | cap 600 |   119.615 |        119.035 |

## Algorithm 2, Oklab

| Case                         | grid256 | grid512 | balanced |  spread | adaptive128_32 |
| ---------------------------- | ------: | ------: | -------: | ------: | -------------: |
| `allrgb_shuffle`             | 388.963 |  85.093 |  134.426 |       — |              — |
| `allrgb_hue_stride24`        | 259.039 |  53.316 |  100.007 |       — |              — |
| `sheet_axis`                 |       — |  86.662 |   30.557 |  23.456 |         35.784 |
| `axis_line_axis`             |       — | cap 600 |   12.970 |  13.172 |         13.536 |
| `rare_outliers_axis_reverse` |       — | cap 600 |   55.515 |  56.342 |        336.190 |
| `unequal_clumps_shuffle`     |       — | cap 600 |  134.856 | 134.283 |        cap 600 |
| `tiny_clumps_zipper`         |       — | cap 600 |   53.683 |  54.658 |        183.456 |

## Retained index storage and process memory

The following examples separate arrays retained by the final color index from peak worker RSS, which also includes preparation, inputs, canvas state, and compilation. They are not total allocation-volume measurements. Shared arrays in the adaptive forest are counted once.

| Case                                         | Candidate        | Index arrays, MiB | Peak worker RSS, GiB |
| -------------------------------------------- | ---------------- | ----------------: | -------------------: |
| `full_a0_a_q0_allrgb_shuffle`                | `grid64`         |             769.0 |                2.797 |
| `full_a0_a_q0_allrgb_shuffle`                | `tight`          |            1856.0 |                2.911 |
| `full_a0_a_q0_allrgb_shuffle`                | `balanced`       |            1424.0 |                2.881 |
| `full_a1_a_q0_allrgb_shuffle`                | `grid64`         |             769.0 |                3.327 |
| `full_a1_a_q0_allrgb_shuffle`                | `octree128`      |             584.3 |                3.322 |
| `full_a1_a_q0_allrgb_shuffle`                | `adaptive128_32` |             664.4 |                3.313 |
| `full_a1_a_q0_allrgb_shuffle`                | `hierarchy`      |             457.0 |                3.307 |
| `full_a1_a_q0_allrgb_shuffle`                | `tight`          |            1856.0 |                3.588 |
| `full_a2_a_q0_rare_outliers_axis_reverse`    | `balanced`       |            1424.0 |                3.043 |
| `full_a2_a_q0_rare_outliers_axis_reverse`    | `spread`         |            1424.0 |                3.181 |
| `full_a2_a_q0_rare_outliers_axis_reverse`    | `adaptive128_32` |            2968.3 |                3.737 |
| `full_a2_a_q0_quantized8_shuffle_zerojitter` | `hierarchy`      |            2752.0 |                3.669 |
| `full_a2_a_q0_quantized8_shuffle_zerojitter` | `adaptive128_32` |            2968.3 |                3.893 |

## Held-out comparisons at 1024×2048

These 36 configurations cover nine prepared palette/order/colorspace combinations across algorithm 0, algorithm-1 means, algorithm-1 maxima, and algorithm 2. They use seed 7, 24 random starts, four neighbors, and Euclidean color distance. They were excluded from the timing data used to choose the frozen selection rules. Bold numbers identify the fastest completed candidate in each row; `cap 60` is an unfinished growth. All times include index construction and growth. The selected-to-fastest ratio uses completed times and measures the proposal against the candidates actually attempted, not against every possible implementation. The [manifest](results/palette_dispatch_held_out_cases.json), [raw ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_held_out.jsonl"), and [recorded selection analysis](results/palette_dispatch_held_out_selection.json) retain the details.

| Algorithm                      | Measured selections | Median selected / fastest | Maximum selected / fastest |
| ------------------------------ | ------------------: | ------------------------: | -------------------------: |
| Algorithm 0                    |                 9/9 |                     1.000 |                      1.659 |
| Algorithm 1, arithmetic means  |                 9/9 |                     1.060 |                      2.450 |
| Algorithm 1, coordinate maxima |                 9/9 |                     1.046 |                      1.793 |
| Algorithm 2                    |                 9/9 |                     1.075 |                      2.526 |

### Held-out algorithm 0

| Case / space                  | grid64 |   grid128 | adaptive128_32 |     tight |  balanced | spread | spread_tie |       Selected / fastest |
| ----------------------------- | -----: | --------: | -------------: | --------: | --------: | -----: | ---------: | -----------------------: |
| `warm_ramp_hue` / RGB         |  1.702 | **1.031** |          1.942 |     3.455 |     3.556 |  3.391 |      4.099 |         1.651 (`grid64`) |
| `ribbon5_chroma` / Oklab      |      — | **1.044** |          1.481 |     2.897 |     2.931 |  2.955 |      3.589 |        1.000 (`grid128`) |
| `unequal_mixture_bands` / RGB | 14.102 |     4.258 |      **2.938** |     3.405 |     7.982 |  8.522 |      9.771 |          1.159 (`tight`) |
| `broad_hsv_shuffle` / Oklab   |      — | **1.409** |          3.235 |     3.675 |    11.653 | 11.156 |     12.297 |        1.000 (`grid128`) |
| `thicker_sheet_hue` / RGB     |  2.724 |     2.390 |      **1.642** |     6.219 |     2.383 |  2.454 |      2.886 |         1.659 (`grid64`) |
| `helix2_chroma` / Oklab       |      — |     2.162 |      **1.754** |     3.973 |     2.255 |  2.170 |      2.594 | 1.000 (`adaptive128_32`) |
| `mild_outliers_bands` / RGB   | cap 60 |    21.953 |          3.799 | **3.297** |     8.597 |  9.375 |      9.997 |          1.000 (`tight`) |
| `clumps16_shuffle` / Oklab    |      — |    19.198 |          3.846 | **3.362** |    10.451 | 10.328 |     11.291 |          1.000 (`tight`) |
| `thicker_line_axis` / RGB     | 10.072 |     6.591 |          1.809 |    26.925 | **1.768** |  1.800 |      2.257 | 1.023 (`adaptive128_32`) |

### Held-out algorithm 1, arithmetic means

| Case / space                  | grid64 |   grid128 | octree128 | adaptive128_32 |     tight | hierarchy |       Selected / fastest |
| ----------------------------- | -----: | --------: | --------: | -------------: | --------: | --------: | -----------------------: |
| `warm_ramp_hue` / RGB         |  3.673 |         — | **2.492** |          2.510 |     6.594 |     6.893 | 1.007 (`adaptive128_32`) |
| `ribbon5_chroma` / Oklab      |      — |     7.596 | **1.856** |          1.967 |     5.848 |     4.501 | 1.060 (`adaptive128_32`) |
| `unequal_mixture_bands` / RGB | 26.979 |         — | **2.906** |          4.159 |     4.973 |    12.148 |          1.711 (`tight`) |
| `broad_hsv_shuffle` / Oklab   |      — | **1.390** |     3.191 |          3.404 |     4.920 |     8.798 | 2.450 (`adaptive128_32`) |
| `thicker_sheet_hue` / RGB     | cap 60 |         — | **2.398** |          2.683 |    12.968 |     4.980 | 1.118 (`adaptive128_32`) |
| `helix2_chroma` / Oklab       |      — |    26.662 | **2.582** |          2.939 |     7.315 |     3.827 | 1.138 (`adaptive128_32`) |
| `mild_outliers_bands` / RGB   | cap 60 |         — |     7.105 |          5.701 | **4.702** |    12.933 |          1.000 (`tight`) |
| `clumps16_shuffle` / Oklab    |      — |    24.208 |    12.011 |          5.480 | **5.083** |     6.836 |          1.000 (`tight`) |
| `thicker_line_axis` / RGB     | cap 60 |         — |    14.352 |      **2.811** |    cap 60 |     3.191 | 1.000 (`adaptive128_32`) |

### Held-out algorithm 1, coordinate maxima

| Case / space                  | grid64 |   grid128 | octree128 | adaptive128_32 |     tight | hierarchy |       Selected / fastest |
| ----------------------------- | -----: | --------: | --------: | -------------: | --------: | --------: | -----------------------: |
| `warm_ramp_hue` / RGB         | 26.539 |         — | **3.526** |          3.687 |     7.858 |    10.019 | 1.046 (`adaptive128_32`) |
| `ribbon5_chroma` / Oklab      |      — |    12.521 | **2.298** |          2.473 |     6.962 |     5.721 | 1.076 (`adaptive128_32`) |
| `unequal_mixture_bands` / RGB | 22.531 |         — | **2.838** |          4.191 |     4.960 |     9.452 |          1.748 (`tight`) |
| `broad_hsv_shuffle` / Oklab   |      — | **2.107** |     3.627 |          3.777 |     6.125 |    15.688 | 1.793 (`adaptive128_32`) |
| `thicker_sheet_hue` / RGB     | cap 60 |         — | **3.309** |          3.625 |    13.478 |     5.942 | 1.095 (`adaptive128_32`) |
| `helix2_chroma` / Oklab       |      — |    55.353 |     3.759 |      **3.469** |     8.788 |     4.399 | 1.000 (`adaptive128_32`) |
| `mild_outliers_bands` / RGB   | cap 60 |         — |     6.444 |          5.601 | **4.914** |    11.979 |          1.000 (`tight`) |
| `clumps16_shuffle` / Oklab    |      — |    cap 60 |    29.547 |          7.720 | **6.352** |    10.830 |          1.000 (`tight`) |
| `thicker_line_axis` / RGB     | 20.239 |         — |     9.455 |      **2.915** |    59.307 |     3.066 | 1.000 (`adaptive128_32`) |

### Held-out algorithm 2

| Case / space                  | grid256 |   grid512 | adaptive128_32 |  balanced |     spread | spread_tie | Selected / fastest |
| ----------------------------- | ------: | --------: | -------------: | --------: | ---------: | ---------: | -----------------: |
| `warm_ramp_hue` / RGB         |   1.630 | **1.393** |          2.886 |     3.616 |      3.517 |      3.990 |   2.526 (`spread`) |
| `ribbon5_chroma` / Oklab      |   2.877 | **1.557** |          3.420 |     3.473 |      3.392 |      3.956 |   2.179 (`spread`) |
| `unequal_mixture_bands` / RGB |  cap 60 |    28.810 |         19.099 | **9.088** |      9.770 |     10.177 |   1.075 (`spread`) |
| `broad_hsv_shuffle` / Oklab   |   8.043 | **4.669** |         10.244 |    12.234 |     11.553 |     12.366 |   2.474 (`spread`) |
| `thicker_sheet_hue` / RGB     |   1.580 | **1.131** |          2.777 |     2.441 |      2.441 |      2.702 |   2.158 (`spread`) |
| `helix2_chroma` / Oklab       |  11.706 |     4.273 |          2.791 | **2.344** |      2.356 |      2.609 |   1.005 (`spread`) |
| `mild_outliers_bands` / RGB   |  cap 60 |    cap 60 |         32.796 | **9.554** |     10.028 |     10.724 |   1.050 (`spread`) |
| `clumps16_shuffle` / Oklab    |  cap 60 |    cap 60 |         34.752 |    11.570 | **11.301** |     12.350 |   1.000 (`spread`) |
| `thicker_line_axis` / RGB     |  31.433 |    16.205 |          2.502 |     1.813 |  **1.783** |      2.187 |   1.000 (`spread`) |

## Supplemental comparisons

The [supplemental manifest](results/palette_dispatch_supplemental_cases.json) contains 90 configurations and 345 planned attempts. As of 2026-09-11 23:22 UTC, the [ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_supplemental.jsonl") contains 336 completed growths and 9 growth caps; 0 planned attempts were not run. Other outcomes: none. Every scheduled candidate is retained below, so unstarted work cannot be mistaken for a successful or capped run.

Cells contain warm growth seconds, including index construction. Comma-separated values are separate repetitions in repeat-number order. `cap N` means the growth phase did not finish within N seconds. A shorter interruption imposed by the study cutoff is labeled `deadline`, even if the worker reports its shared alarm as a phase timeout. Preparation and compilation are excluded. All cases use 24 random starts and four neighbors. IDs identify complete palette/order settings in the manifest; the metric, jitter, and frontier-choice controls differ from the primary configuration as their IDs indicate.

### Full resolution, 4096×4096

| Case ID                                      | Algorithm / representative | Space | Shape     | Candidates and seconds                                                         |
| -------------------------------------------- | -------------------------- | ----- | --------- | ------------------------------------------------------------------------------ |
| `full_a0_a_q1_axis_line_axis`                | 0                          | Oklab | 4096×4096 | `adaptive256_32`: 12.783                                                       |
| `full_a2_a_q0_quantized8_shuffle_zerojitter` | 2                          | RGB   | 4096×4096 | `spread_tie`: 110.609                                                          |
| `held_full_a1_a_q1_broad_hsv_shuffle`        | 1 / a                      | Oklab | 4096×4096 | `adaptive256_32`: 36.283; `grid128`: 18.768; `octree256`: 35.911               |
| `held_full_a2_a_q0_warm_ramp_hue`            | 2                          | RGB   | 4096×4096 | `spread`: 52.989; `grid512`: 19.719; `grid256`: 60.538                         |
| `held_full_a2_a_q1_ribbon5_chroma`           | 2                          | Oklab | 4096×4096 | `spread`: 49.984; `grid512`: 43.178; `grid256`: 157.223                        |
| `known_tail_a1_mn_q0_toward_white`           | 1 / mn                     | RGB   | 4096×4096 | `octree128`: 257.812; `adaptive128_32`: 264.147; `tight`: cap 600              |
| `known_tail_a1_mn_q1_away_blue`              | 1 / mn                     | Oklab | 4096×4096 | `octree256`: 111.339; `adaptive256_32`: 114.698; `tight`: 327.891              |
| `known_tail_a1_a_q0_oklab_hue`               | 1 / a                      | RGB   | 4096×4096 | `octree128`: 28.363; `adaptive128_32`: 28.890; `tight`: 139.084                |
| `known_tail_a1_a_q1_oklab_hue`               | 1 / a                      | Oklab | 4096×4096 | `octree256`: 24.691; `adaptive256_32`: 26.619; `tight`: 156.464                |
| `known_tail_a1_mx_q0_toward_black`           | 1 / mx                     | RGB   | 4096×4096 | `octree128`: 277.750; `adaptive128_32`: 278.980; `tight`: cap 600              |
| `stress_full_a0_a_q0_shell_core_exact`       | 0                          | RGB   | 4096×4096 | `spread_tie`: 112.851; `grid128`: 16.059; `adaptive128_32`: 27.668             |
| `stress_full_a0_a_q0_shell_core_near`        | 0                          | RGB   | 4096×4096 | `tight`: 32.711; `grid128`: 18.772; `adaptive128_32`: 27.705                   |
| `stress_full_a0_a_q0_antipodal_shuffle`      | 0                          | RGB   | 4096×4096 | `grid128`: 26.547; `adaptive128_32`: 36.951; `tight`: 34.600                   |
| `stress_full_a1_a_q0_antipodal_hue`          | 1 / a                      | RGB   | 4096×4096 | `adaptive128_32`: 35.391; `octree128`: 35.058; `grid64`: cap 180               |
| `stress_full_a2_a_q0_antipodal_shuffle`      | 2                          | RGB   | 4096×4096 | `lattice`: 36.240; `spread`: 121.163; `adaptive128_32`: 88.235                 |
| `stress_full_a0_a_q1_shell_core_exact`       | 0                          | Oklab | 4096×4096 | `spread_tie`: 111.142; `grid256`: 18.003; `adaptive256_32`: 28.260             |
| `stress_full_a0_a_q1_shell_core_near`        | 0                          | Oklab | 4096×4096 | `tight`: 32.546; `grid256`: 19.804; `adaptive256_32`: 28.739                   |
| `stress_full_a0_a_q1_antipodal_shuffle`      | 0                          | Oklab | 4096×4096 | `grid256`: 21.813; `adaptive256_32`: 36.058; `tight`: 35.732                   |
| `stress_full_a1_a_q1_antipodal_hue`          | 1 / a                      | Oklab | 4096×4096 | `adaptive256_32`: 33.985; `octree256`: 31.295; `grid128`: cap 180              |
| `stress_full_a2_a_q1_antipodal_shuffle`      | 2                          | Oklab | 4096×4096 | `grid512`: 84.158; `spread`: 129.366; `adaptive128_32`: 132.991                |
| `stress_full_a2_a_q0_shell_core_exact`       | 2                          | RGB   | 4096×4096 | `spread_tie`: 111.629; `balanced`: cap 180; `adaptive128_32`: 105.518          |
| `full_a0_a_q0_allrgb_shuffle`                | 0                          | RGB   | 4096×4096 | `baseline`: 33.793, 33.759; `grid64`: 14.922, 15.022; `tight`: 35.276, 35.019  |
| `full_a0_a_q0_allrgb_ok_hue`                 | 0                          | RGB   | 4096×4096 | `baseline`: 62.838                                                             |
| `full_a0_a_q0_rare_outliers_shuffle`         | 0                          | RGB   | 4096×4096 | `baseline`: 33.553                                                             |
| `full_a0_a_q0_very_rare_outliers_axis`       | 0                          | RGB   | 4096×4096 | `baseline`: 55.056                                                             |
| `full_a0_a_q1_allrgb_shuffle`                | 0                          | Oklab | 4096×4096 | `baseline`: 35.009, 35.319; `grid128`: 15.026, 15.225; `tight`: 36.874, 36.785 |
| `full_a0_a_q1_allrgb_ok_hue`                 | 0                          | Oklab | 4096×4096 | `baseline`: 41.298                                                             |
| `full_a0_a_q1_rare_outliers_shuffle`         | 0                          | Oklab | 4096×4096 | `baseline`: 34.865                                                             |
| `full_a0_a_q1_very_rare_outliers_axis`       | 0                          | Oklab | 4096×4096 | `baseline`: 32.203                                                             |
| `full_a1_a_q0_allrgb_shuffle`                | 1 / a                      | RGB   | 4096×4096 | `baseline`: 43.395                                                             |
| `full_a1_a_q1_allrgb_shuffle`                | 1 / a                      | Oklab | 4096×4096 | `baseline`: 45.070                                                             |
| `full_a1_mn_q0_allrgb_shuffle`               | 1 / mn                     | RGB   | 4096×4096 | `baseline`: 48.977                                                             |
| `full_a1_mn_q1_allrgb_shuffle`               | 1 / mn                     | Oklab | 4096×4096 | `baseline`: 143.319                                                            |
| `confirm_a1_mx_q0_allrgb_shuffle`            | 1 / mx                     | RGB   | 4096×4096 | `grid64`: 19.496; `adaptive128_32`: 39.696                                     |
| `confirm_a1_mx_q1_allrgb_shuffle`            | 1 / mx                     | Oklab | 4096×4096 | `grid128`: 36.473; `adaptive256_32`: 40.590                                    |

### Reduced-resolution controls

| Case ID                                         | Algorithm / representative | Space | Shape     | Candidates and seconds                                                                                                                |
| ----------------------------------------------- | -------------------------- | ----- | --------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| `constant_oklab_a0_a`                           | 0                          | Oklab | 64×64     | `tight`: 0.004; `hierarchy`: 0.001; `octree32`: 0.001; `adaptive32_4`: 0.002; `balanced`: 0.003; `spread`: 0.003; `spread_tie`: 0.001 |
| `constant_oklab_a1_a`                           | 1 / a                      | Oklab | 64×64     | `tight`: 0.007; `hierarchy`: 0.002; `octree32`: 0.002; `adaptive32_4`: 0.003                                                          |
| `constant_oklab_a1_mn`                          | 1 / mn                     | Oklab | 64×64     | `tight`: 0.008; `hierarchy`: 0.002; `octree32`: 0.002; `adaptive32_4`: 0.003                                                          |
| `constant_oklab_a1_mx`                          | 1 / mx                     | Oklab | 64×64     | `tight`: 0.006; `hierarchy`: 0.002; `octree32`: 0.002; `adaptive32_4`: 0.003                                                          |
| `constant_oklab_a2_a`                           | 2                          | Oklab | 64×64     | `tight`: 0.066; `hierarchy`: 0.002; `octree32`: 0.025; `adaptive32_4`: 0.003; `balanced`: 0.041; `spread`: 0.039; `spread_tie`: 0.002 |
| `scale_tiny_range_a0_a_q0`                      | 0                          | RGB   | 256×256   | `balanced`: 0.081; `tie_pruned`: 0.094; `spread_tie`: 0.096; `hierarchy`: 0.093; `adaptive128_32`: 0.149; `grid128`: 1.513            |
| `scale_squared_underflow_a0_a_q0`               | 0                          | RGB   | 256×256   | `balanced`: 1.307; `tie_pruned`: 0.058; `spread_tie`: 0.092; `hierarchy`: 0.030; `adaptive128_32`: 0.048; `grid128`: 1.174            |
| `scale_squared_overflow_a0_a_q0`                | 0                          | RGB   | 256×256   | `balanced`: 1.345; `tie_pruned`: 0.063; `spread_tie`: 0.064; `hierarchy`: 0.046; `adaptive128_32`: 0.911; `grid128`: 1.991            |
| `scale_tiny_range_a1_a_q1`                      | 1 / a                      | Oklab | 256×256   | `tight`: 0.106; `hierarchy`: 0.141; `adaptive128_32`: 0.203; `grid128`: 1.722                                                         |
| `scale_squared_underflow_a1_a_q1`               | 1 / a                      | Oklab | 256×256   | `tight`: 0.409; `hierarchy`: 0.051; `adaptive128_32`: 0.061; `grid128`: 1.138                                                         |
| `scale_squared_overflow_a1_a_q1`                | 1 / a                      | Oklab | 256×256   | `tight`: 0.412; `hierarchy`: 0.072; `adaptive128_32`: 0.942; `grid128`: 1.913                                                         |
| `scale_tiny_range_a1_mx_q0`                     | 1 / mx                     | RGB   | 256×256   | `tight`: 0.114; `hierarchy`: 0.140; `adaptive128_32`: 0.245; `grid128`: 1.821                                                         |
| `scale_squared_underflow_a1_mx_q0`              | 1 / mx                     | RGB   | 256×256   | `tight`: 0.409; `hierarchy`: 0.054; `adaptive128_32`: 0.064; `grid128`: 1.142                                                         |
| `scale_squared_overflow_a1_mx_q0`               | 1 / mx                     | RGB   | 256×256   | `tight`: 0.411; `hierarchy`: 0.072; `adaptive128_32`: 0.941; `grid128`: 1.987                                                         |
| `scale_tiny_range_a2_a_q1`                      | 2                          | Oklab | 256×256   | `balanced`: 0.099; `tie_pruned`: 0.115; `spread_tie`: 0.111; `hierarchy`: 0.294; `adaptive128_32`: 0.511; `grid128`: 10.290           |
| `scale_squared_underflow_a2_a_q1`               | 2                          | Oklab | 256×256   | `balanced`: cap 30; `tie_pruned`: 0.050; `spread_tie`: 0.052; `hierarchy`: 0.069; `adaptive128_32`: 0.081; `grid128`: 9.682           |
| `scale_squared_overflow_a2_a_q1`                | 2                          | Oklab | 256×256   | `balanced`: cap 30; `tie_pruned`: 0.067; `spread_tie`: 0.069; `hierarchy`: 0.171; `adaptive128_32`: cap 30; `grid128`: 4.643          |
| `metric_a0_a_q0_cd1`                            | 0                          | RGB   | 512×512   | `grid128`: 0.176; `balanced`: 0.278; `spread`: 0.294; `hierarchy`: 0.390; `tight`: 0.452                                              |
| `metric_a0_a_q0_cdinf`                          | 0                          | RGB   | 512×512   | `grid128`: 0.389; `balanced`: 0.276; `spread`: 0.288; `hierarchy`: 0.398; `tight`: 0.462                                              |
| `jitter_a0_a_q0_cj0.01`                         | 0                          | RGB   | 512×512   | `grid128`: 0.792; `octree128`: 0.340; `balanced`: 0.488; `hierarchy`: 0.483; `spread`: 0.506; `grid64`: 0.184                         |
| `jitter_a0_a_q0_cj1.0`                          | 0                          | RGB   | 512×512   | `grid128`: 0.611; `octree128`: 0.367; `balanced`: 0.511; `hierarchy`: 0.647; `spread`: 0.521; `grid64`: 0.162                         |
| `metric_a0_a_q1_cd1`                            | 0                          | Oklab | 512×512   | `grid128`: 0.152; `balanced`: 0.530; `spread`: 0.529; `hierarchy`: 0.489; `tight`: 0.381                                              |
| `metric_a0_a_q1_cdinf`                          | 0                          | Oklab | 512×512   | `grid128`: 0.127; `balanced`: 0.491; `spread`: 0.484; `hierarchy`: 0.395; `tight`: 0.342                                              |
| `jitter_a0_a_q1_cj0.01`                         | 0                          | Oklab | 512×512   | `grid128`: 0.142; `octree128`: 0.319; `balanced`: 0.516; `hierarchy`: 0.432; `spread`: 0.496                                          |
| `jitter_a0_a_q1_cj1.0`                          | 0                          | Oklab | 512×512   | `grid128`: 0.355; `octree128`: 0.360; `balanced`: 0.528; `hierarchy`: 0.546; `spread`: 0.534                                          |
| `metric_a1_a_q0_cd1`                            | 1 / a                      | RGB   | 512×512   | `grid64`: 1.971; `hierarchy`: 1.014; `tight`: 0.880                                                                                   |
| `metric_a1_a_q0_cdinf`                          | 1 / a                      | RGB   | 512×512   | `grid64`: 2.135; `hierarchy`: 0.614; `tight`: 0.698                                                                                   |
| `jitter_a1_a_q0_cj0.01`                         | 1 / a                      | RGB   | 512×512   | `grid64`: 0.192; `octree128`: 0.373; `hierarchy`: 0.971; `tight`: 0.484; `adaptive128_32`: 0.397                                      |
| `jitter_a1_a_q0_cj1.0`                          | 1 / a                      | RGB   | 512×512   | `grid64`: 0.175; `octree128`: 0.386; `hierarchy`: 0.977; `tight`: 0.494; `adaptive128_32`: 0.414                                      |
| `metric_a1_a_q1_cd1`                            | 1 / a                      | Oklab | 512×512   | `grid64`: 0.149; `hierarchy`: 0.707; `tight`: 0.530                                                                                   |
| `metric_a1_a_q1_cdinf`                          | 1 / a                      | Oklab | 512×512   | `grid64`: 0.107; `hierarchy`: 0.602; `tight`: 0.520                                                                                   |
| `jitter_a1_a_q1_cj0.01`                         | 1 / a                      | Oklab | 512×512   | `grid64`: 0.122; `octree128`: 0.337; `hierarchy`: 0.748; `tight`: 0.493; `adaptive128_32`: 0.364                                      |
| `jitter_a1_a_q1_cj1.0`                          | 1 / a                      | Oklab | 512×512   | `grid64`: 0.148; `octree128`: 0.391; `hierarchy`: 0.806; `tight`: 0.497; `adaptive128_32`: 0.418                                      |
| `metric_a1_mx_q0_cd1`                           | 1 / mx                     | RGB   | 512×512   | `grid64`: 1.086; `hierarchy`: 0.874; `tight`: 0.838                                                                                   |
| `metric_a1_mx_q0_cdinf`                         | 1 / mx                     | RGB   | 512×512   | `grid64`: 2.334; `hierarchy`: 0.617; `tight`: 0.737                                                                                   |
| `jitter_a1_mx_q0_cj0.01`                        | 1 / mx                     | RGB   | 512×512   | `grid64`: 0.235; `octree128`: 0.452; `hierarchy`: 0.946; `tight`: 0.508; `adaptive128_32`: 0.425                                      |
| `jitter_a1_mx_q0_cj1.0`                         | 1 / mx                     | RGB   | 512×512   | `grid64`: 0.313; `octree128`: 0.414; `hierarchy`: 0.926; `tight`: 0.519; `adaptive128_32`: 0.433                                      |
| `metric_a1_mx_q1_cd1`                           | 1 / mx                     | Oklab | 512×512   | `grid64`: 0.217; `hierarchy`: 0.799; `tight`: 0.586                                                                                   |
| `metric_a1_mx_q1_cdinf`                         | 1 / mx                     | Oklab | 512×512   | `grid64`: 0.206; `hierarchy`: 0.765; `tight`: 0.537                                                                                   |
| `jitter_a1_mx_q1_cj0.01`                        | 1 / mx                     | Oklab | 512×512   | `grid64`: 0.211; `octree128`: 0.452; `hierarchy`: 0.738; `tight`: 0.552; `adaptive128_32`: 0.378                                      |
| `jitter_a1_mx_q1_cj1.0`                         | 1 / mx                     | Oklab | 512×512   | `grid64`: 0.178; `octree128`: 0.408; `hierarchy`: 1.045; `tight`: 0.519; `adaptive128_32`: 0.431                                      |
| `metric_a2_a_q0_cd1`                            | 2                          | RGB   | 512×512   | `lattice`: 0.056; `grid128`: 0.145; `balanced`: 0.265; `spread`: 0.286; `hierarchy`: 0.697                                            |
| `metric_a2_a_q0_cdinf`                          | 2                          | RGB   | 512×512   | `lattice`: 0.073; `grid128`: 0.143; `balanced`: 0.268; `spread`: 0.284; `hierarchy`: 0.668                                            |
| `jitter_a2_a_q0_cj0.01`                         | 2                          | RGB   | 512×512   | `grid128`: 0.390; `octree128`: 0.654; `balanced`: 0.729; `hierarchy`: 2.181; `spread`: 0.794                                          |
| `jitter_a2_a_q0_cj1.0`                          | 2                          | RGB   | 512×512   | `grid128`: 0.411; `octree128`: 0.595; `balanced`: 0.726; `hierarchy`: 3.417; `spread`: 0.736                                          |
| `metric_a2_a_q1_cd1`                            | 2                          | Oklab | 512×512   | `grid128`: 0.405; `balanced`: 0.776; `spread`: 0.770; `hierarchy`: 2.595                                                              |
| `metric_a2_a_q1_cdinf`                          | 2                          | Oklab | 512×512   | `grid128`: 0.322; `balanced`: 0.675; `spread`: 0.671; `hierarchy`: 2.083                                                              |
| `jitter_a2_a_q1_cj0.01`                         | 2                          | Oklab | 512×512   | `grid128`: 0.336; `octree128`: 0.534; `balanced`: 0.713; `hierarchy`: 1.886; `spread`: 0.713                                          |
| `jitter_a2_a_q1_cj1.0`                          | 2                          | Oklab | 512×512   | `grid128`: 0.310; `octree128`: 0.590; `balanced`: 0.713; `hierarchy`: 2.576; `spread`: 0.737                                          |
| `supp_a0_q0_allrgb_shuffle_fcp_minusinf`        | 0                          | RGB   | 1024×2048 | `grid64`: 1.427; `tight`: 3.478; `balanced`: 10.714; `hierarchy`: 8.276; `adaptive128_32`: 3.781                                      |
| `supp_a0_q1_allrgb_shuffle_fcp_minusinf`        | 0                          | Oklab | 1024×2048 | `grid128`: 1.258; `tight`: 3.667; `balanced`: 11.263; `hierarchy`: 6.434; `adaptive128_32`: 3.378                                     |
| `supp_a0_q0_allrgb_hue_stride24_fcp_minusinf`   | 0                          | RGB   | 1024×2048 | `grid64`: 1.235; `tight`: 3.915; `balanced`: 8.969; `hierarchy`: 11.738; `adaptive128_32`: 3.333                                      |
| `supp_a0_q1_rare_outliers_shuffle_fcp_minusinf` | 0                          | Oklab | 1024×2048 | `grid128`: cap 180; `tight`: 3.672; `balanced`: 11.332; `hierarchy`: 7.415; `adaptive128_32`: 8.177                                   |
| `supp_a0_q0_sheet_axis_fcp_minusinf`            | 0                          | RGB   | 1024×2048 | `grid64`: 137.520; `tight`: 36.660; `balanced`: 7.007; `hierarchy`: 3.744; `adaptive128_32`: 1.842                                    |
| `supp_a0_q0_allrgb_shuffle_fcp_0`               | 0                          | RGB   | 1024×2048 | `grid64`: 1.444; `tight`: 3.468; `balanced`: 10.801; `hierarchy`: 9.213; `adaptive128_32`: 3.804                                      |
