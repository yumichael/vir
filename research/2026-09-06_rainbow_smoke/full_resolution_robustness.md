# Full-resolution worst-case observations

[Study and scope](full_resolution.md). [All timings and raw evidence](full_resolution_timing_tables.md).

Generated at 2026-09-08T23:23:06.060542+00:00. These are observed tails in a deliberately challenging sample, not a guarantee for arbitrary permutations or an estimate of their frequency in normal use.

The shared-workload tables compare the competitive candidates on exactly the same attempted inputs. Input aliases count once. Core covers the six anchor orders per configuration; all_main includes those anchors and completed comparisons from the broader four-neighbor, seed-zero cohort. Other seeds and eight-neighbor controls remain in the full timing tables.

Median, interpolated 95th percentile, maximum, and slowdown use completed measurements only. A candidate with unresolved timeouts has an unknown tail beyond its completed measurements and cannot be ranked as robust from those statistics. A later completed follow-up resolves the missing runtime but retains the earlier timeout in the evidence. Slowdown compares each candidate with the fastest completed candidate on that same input.

Each workload contributes the median of its independent completed process runs. Repeat ranges are in the full timing tables. The small core cohort makes its percentile close to its maximum; neither is a population estimate.

## a0_a_q0: core

6 shared workloads; every listed index was attempted on each.

| Index    | Completed | Median s | P95 s | Maximum s | Maximum slowdown | Unresolved workloads |
| -------- | --------: | -------: | ----: | --------: | ---------------: | -------------------: |
| grid64   |       6/6 |    17.41 | 25.27 |     25.60 |             2.07 |                    0 |
| grid128  |       6/6 |    19.06 | 25.17 |     25.69 |             1.75 |                    0 |
| lattice  |       6/6 |    22.18 | 74.91 |     77.79 |             5.31 |                    0 |
| octree64 |       6/6 |    28.29 | 30.08 |     30.12 |             2.38 |                    0 |

## a0_a_q0: all_main

12 shared workloads; every listed index was attempted on each.

| Index    | Completed | Median s | P95 s | Maximum s | Maximum slowdown | Unresolved workloads |
| -------- | --------: | -------: | ----: | --------: | ---------------: | -------------------: |
| grid64   |     12/12 |    14.75 | 24.88 |     25.60 |             2.07 |                    0 |
| grid128  |     12/12 |    19.06 | 25.83 |     25.97 |             1.77 |                    0 |
| lattice  |     12/12 |    23.10 | 77.99 |     78.24 |             5.35 |                    0 |
| octree64 |     12/12 |    28.29 | 30.39 |     30.68 |             2.38 |                    0 |

## a0_a_q1: core

6 shared workloads; every listed index was attempted on each.

| Index     | Completed | Median s | P95 s | Maximum s | Maximum slowdown | Unresolved workloads |
| --------- | --------: | -------: | ----: | --------: | ---------------: | -------------------: |
| grid128   |       6/6 |    17.37 | 26.56 |     27.41 |             1.70 |                    0 |
| grid256   |       6/6 |    15.71 | 21.50 |     21.99 |             1.42 |                    0 |
| octree128 |       6/6 |    27.35 | 30.55 |     30.60 |             2.06 |                    0 |

## a0_a_q1: all_main

12 shared workloads; every listed index was attempted on each.

| Index     | Completed | Median s | P95 s | Maximum s | Maximum slowdown | Unresolved workloads |
| --------- | --------: | -------: | ----: | --------: | ---------------: | -------------------: |
| grid128   |     12/12 |    15.24 | 25.53 |     27.41 |             1.70 |                    0 |
| grid256   |     12/12 |    18.12 | 22.07 |     22.16 |             1.47 |                    0 |
| octree128 |     12/12 |    29.30 | 30.97 |     31.43 |             2.10 |                    0 |

## a1_a_q0: core

6 shared workloads; every listed index was attempted on each.

| Index     | Completed | Median s |  P95 s | Maximum s | Maximum slowdown | Unresolved workloads |
| --------- | --------: | -------: | -----: | --------: | ---------------: | -------------------: |
| octree128 |       6/6 |    34.48 |  40.86 |     42.50 |             2.25 |                    0 |
| grid64    |       4/6 |    21.26 | 115.92 |    131.76 |             3.93 |                    2 |
| tight     |       6/6 |    69.55 | 142.14 |    148.56 |             4.69 |                    0 |

## a1_a_q0: all_main

9 shared workloads; every listed index was attempted on each.

| Index     | Completed | Median s |  P95 s | Maximum s | Maximum slowdown | Unresolved workloads |
| --------- | --------: | -------: | -----: | --------: | ---------------: | -------------------: |
| octree128 |       9/9 |    35.43 |  39.96 |     42.50 |             2.25 |                    0 |
| grid64    |       5/9 |    17.12 | 110.64 |    131.76 |             3.93 |                    4 |
| tight     |       9/9 |    74.87 | 146.55 |    148.56 |             4.69 |                    0 |

## a1_a_q1: core

6 shared workloads; every listed index was attempted on each.

| Index     | Completed | Median s |  P95 s | Maximum s | Maximum slowdown | Unresolved workloads |
| --------- | --------: | -------: | -----: | --------: | ---------------: | -------------------: |
| octree256 |       6/6 |    32.90 |  36.38 |     36.77 |             2.04 |                    0 |
| grid128   |       3/6 |    17.28 |  31.74 |     33.35 |             1.19 |                    3 |
| tight     |       6/6 |    75.40 | 143.11 |    151.60 |             6.25 |                    0 |

## a1_a_q1: all_main

9 shared workloads; every listed index was attempted on each.

| Index     | Completed | Median s |  P95 s | Maximum s | Maximum slowdown | Unresolved workloads |
| --------- | --------: | -------: | -----: | --------: | ---------------: | -------------------: |
| octree256 |       9/9 |    28.73 |  36.14 |     36.77 |             2.04 |                    0 |
| grid128   |       4/9 |    25.31 |  50.33 |     53.32 |             1.86 |                    5 |
| tight     |       9/9 |    85.48 | 157.08 |    160.73 |             6.25 |                    0 |

## a1_mn_q0: core

6 shared workloads; every listed index was attempted on each.

| Index     | Completed | Median s |  P95 s | Maximum s | Maximum slowdown | Unresolved workloads |
| --------- | --------: | -------: | -----: | --------: | ---------------: | -------------------: |
| octree128 |       6/6 |    39.71 |  87.36 |     91.73 |             2.01 |                    0 |
| grid64    |       3/6 |    19.89 |  30.55 |     31.74 |             1.07 |                    3 |
| tight     |       6/6 |   100.50 | 195.52 |    198.15 |             3.28 |                    0 |

## a1_mn_q0: all_main

9 shared workloads; every listed index was attempted on each.

| Index     | Completed | Median s |  P95 s | Maximum s | Maximum slowdown | Unresolved workloads |
| --------- | --------: | -------: | -----: | --------: | ---------------: | -------------------: |
| octree128 |       9/9 |    41.67 | 178.02 |    235.55 |             2.01 |                    0 |
| grid64    |       4/9 |    25.81 |  46.57 |     49.19 |             1.33 |                    5 |
| tight     |       9/9 |   117.29 | 438.93 |    599.45 |             3.28 |                    0 |

## a1_mn_q1: core

6 shared workloads; every listed index was attempted on each.

| Index     | Completed | Median s |  P95 s | Maximum s | Maximum slowdown | Unresolved workloads |
| --------- | --------: | -------: | -----: | --------: | ---------------: | -------------------: |
| octree256 |       6/6 |    46.34 |  65.65 |     65.91 |             1.00 |                    0 |
| grid128   |       2/6 |   105.28 | 108.15 |    108.47 |             2.63 |                    4 |
| tight     |       6/6 |   133.51 | 177.05 |    177.32 |             3.44 |                    0 |

## a1_mn_q1: all_main

9 shared workloads; every listed index was attempted on each.

| Index     | Completed | Median s |  P95 s | Maximum s | Maximum slowdown | Unresolved workloads |
| --------- | --------: | -------: | -----: | --------: | ---------------: | -------------------: |
| octree256 |       9/9 |    45.16 |  96.33 |    116.61 |             1.00 |                    0 |
| grid128   |       3/9 |   108.47 | 108.99 |    109.05 |             2.64 |                    6 |
| tight     |       9/9 |   111.62 | 265.60 |    324.45 |             3.44 |                    0 |

## a2_a_q0: core

6 shared workloads; every listed index was attempted on each.

| Index    | Completed | Median s |  P95 s | Maximum s | Maximum slowdown | Unresolved workloads |
| -------- | --------: | -------: | -----: | --------: | ---------------: | -------------------: |
| lattice  |       6/6 |    38.45 |  46.63 |     46.86 |             1.00 |                    0 |
| grid256  |       6/6 |    48.99 |  61.82 |     61.95 |             1.40 |                    0 |
| balanced |       6/6 |    99.70 | 135.67 |    136.15 |             2.92 |                    0 |

## a2_a_q0: all_main

9 shared workloads; every listed index was attempted on each.

| Index    | Completed | Median s |  P95 s | Maximum s | Maximum slowdown | Unresolved workloads |
| -------- | --------: | -------: | -----: | --------: | ---------------: | -------------------: |
| lattice  |       9/9 |    44.88 |  48.24 |     48.75 |             1.00 |                    0 |
| grid256  |       9/9 |    61.01 |  63.44 |     64.28 |             1.40 |                    0 |
| balanced |       9/9 |   134.22 | 137.32 |    138.09 |             3.02 |                    0 |

## a2_a_q1: core

6 shared workloads; every listed index was attempted on each.

| Index    | Completed | Median s |  P95 s | Maximum s | Maximum slowdown | Unresolved workloads |
| -------- | --------: | -------: | -----: | --------: | ---------------: | -------------------: |
| grid256  |       6/6 |   205.74 | 412.01 |    414.17 |             4.45 |                    0 |
| grid512  |       6/6 |    78.36 |  94.15 |     95.15 |             1.00 |                    0 |
| balanced |       6/6 |   108.99 | 145.75 |    146.39 |             1.82 |                    0 |

## a2_a_q1: all_main

9 shared workloads; every listed index was attempted on each.

| Index    | Completed | Median s |  P95 s | Maximum s | Maximum slowdown | Unresolved workloads |
| -------- | --------: | -------: | -----: | --------: | ---------------: | -------------------: |
| grid256  |       9/9 |   399.28 | 416.12 |    417.43 |             4.45 |                    0 |
| grid512  |       9/9 |    91.18 |  96.21 |     96.77 |             1.00 |                    0 |
| balanced |       9/9 |   143.83 | 149.39 |    151.18 |             1.82 |                    0 |

## Slowest workloads with the fastest completed candidate

The three slowest distinct inputs per algorithm/representative/colorspace configuration are shown. The candidate set varies outside the core; this does not establish the fastest possible implementation.

| Configuration | Case                                                     | Fastest completed index | Seconds | Evidence                                                                                                                                                                                          |
| ------------- | -------------------------------------------------------- | ----------------------- | ------: | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| a1_mn_q0      | `a1_mn_q0_corner7_toward`                                | octree128               |  235.55 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q0_corner7_toward__octree128__r0.jsonl.gz")                              |
| a1_mn_q1      | `a1_mn_q1_corner1_away`                                  | octree256               |  116.61 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q1_corner1_away__octree256__r0.jsonl.gz")                                |
| a2_a_q1       | `a2_a_q1_hsv_b8_angle_descending_interleave_w1_b0`       | grid512                 |   96.77 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a2_a_q1_hsv_b8_angle_descending_interleave_w1_b0__grid512__r0.jsonl.gz")       |
| a2_a_q1       | `a2_a_q1_hsv_b8_angle_descending_interleave_w1_b1`       | grid512                 |   95.36 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a2_a_q1_hsv_b8_angle_descending_interleave_w1_b1__grid512__r0.jsonl.gz")       |
| a2_a_q1       | `a2_a_q1_shuffle`                                        | grid512                 |   95.15 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a2_a_q1_shuffle__grid512__r0.jsonl.gz")                                        |
| a1_mn_q0      | `a1_mn_q0_corners_rankings_toward_binary`                | octree128               |   91.73 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q0_corners_rankings_toward_binary__octree128__r0.jsonl.gz")              |
| a1_mn_q0      | `a1_mn_q0_corners_nearest_away_binary`                   | octree128               |   74.23 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q0_corners_nearest_away_binary__octree128__r0.jsonl.gz")                 |
| a1_mn_q1      | `a1_mn_q1_corners_nearest_away_binary`                   | octree256               |   65.91 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q1_corners_nearest_away_binary__octree256__r0.jsonl.gz")                 |
| a1_mn_q1      | `a1_mn_q1_corners_rankings_toward_binary`                | octree256               |   64.88 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q1_corners_rankings_toward_binary__octree256__r0.jsonl.gz")              |
| a2_a_q0       | `a2_a_q0_hsv_b8_population_ascending_interleave_w1_b0`   | lattice                 |   48.75 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a2_a_q0_hsv_b8_population_ascending_interleave_w1_b0__lattice__r0.jsonl.gz")   |
| a2_a_q0       | `a2_a_q0_oklab_b8_population_ascending_interleave_w1_b0` | lattice                 |   47.46 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a2_a_q0_oklab_b8_population_ascending_interleave_w1_b0__lattice__r0.jsonl.gz") |
| a2_a_q0       | `a2_a_q0_oklab_b8_angle_descending_interleave_w1_b1`     | lattice                 |   46.86 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a2_a_q0_oklab_b8_angle_descending_interleave_w1_b1__lattice__r0.jsonl.gz")     |
| a1_a_q0       | `a1_a_q0_corners_nearest_away_binary`                    | octree128               |   42.50 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q0_corners_nearest_away_binary__octree128__r0.jsonl.gz")                  |
| a1_a_q1       | `a1_a_q1_corners_nearest_away_binary`                    | octree256               |   36.77 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q1_corners_nearest_away_binary__octree256__r0.jsonl.gz")                  |
| a1_a_q0       | `a1_a_q0_hsv_hue`                                        | octree128               |   35.69 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q0_hsv_hue__octree128__r0.jsonl.gz")                                      |
| a1_a_q0       | `a1_a_q0_oklab_b3_angle_ascending_concat_w0_b1`          | octree128               |   33.87 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q0_oklab_b3_angle_ascending_concat_w0_b1__octree128__r0.jsonl.gz")        |
| a1_a_q1       | `a1_a_q1_corners_rankings_toward_binary`                 | octree256               |   31.22 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q1_corners_rankings_toward_binary__octree256__r0.jsonl.gz")               |
| a1_a_q1       | `a1_a_q1_oklab_b16_population_ascending_concat_w1_b0`    | octree256               |   28.73 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q1_oklab_b16_population_ascending_concat_w1_b0__octree256__r0.jsonl.gz")  |
| a0_a_q0       | `a0_a_q0_oklab_hue`                                      | octree64                |   21.39 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a0_a_q0_oklab_hue__octree64__r0.jsonl.gz")                                     |
| a0_a_q1       | `a0_a_q1_corners_nearest_away_binary`                    | grid256                 |   16.17 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a0_a_q1_corners_nearest_away_binary__grid256__r0.jsonl.gz")                    |
| a0_a_q1       | `a0_a_q1_shuffle`                                        | grid128                 |   15.54 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a0_a_q1_shuffle__grid128__r0.jsonl.gz")                                        |
| a0_a_q1       | `a0_a_q1_corners_rankings_toward_binary`                 | grid256                 |   15.25 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a0_a_q1_corners_rankings_toward_binary__grid256__r0.jsonl.gz")                 |
| a0_a_q0       | `a0_a_q0_oklab_b8_population_ascending_interleave_w1_b0` | grid64                  |   14.86 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a0_a_q0_oklab_b8_population_ascending_interleave_w1_b0__grid64__r0.jsonl.gz")  |
| a0_a_q0       | `a0_a_q0_shuffle`                                        | grid64                  |   14.64 | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a0_a_q0_shuffle__grid64__r0.jsonl.gz")                                         |

## Largest completed regressions

The three largest measured slowdowns per configuration, including candidates outside the competitive shortlist. An unresolved timeout is not converted into a completed runtime or a slowdown ratio.

| Configuration | Case                                                      | Index    | Seconds | Slowdown | Runs | Faster index | Evidence                                                                                                                                                                                            |
| ------------- | --------------------------------------------------------- | -------- | ------: | -------: | ---: | ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| a2_a_q1       | `a2_a_q1_shuffle`                                         | grid128  | 1724.84 |   18.13x |    1 | grid512      | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a2_a_q1_shuffle__grid128__r0.jsonl.gz")                                          |
| a2_a_q1       | `a2_a_q1_shuffle`                                         | octree64 | 1435.14 |   15.08x |    1 | grid512      | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a2_a_q1_shuffle__octree64__r0.jsonl.gz")                                         |
| a2_a_q1       | `a2_a_q1_hsv_b8_population_ascending_interleave_w0_b0`    | grid128  |  863.07 |   13.17x |    1 | grid512      | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a2_a_q1_hsv_b8_population_ascending_interleave_w0_b0__grid128__r0.jsonl.gz")     |
| a0_a_q0       | `a0_a_q0_shuffle`                                         | balanced |  131.40 |    8.97x |    3 | grid64       | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a0_a_q0_shuffle__balanced__r0.jsonl.gz")                                         |
| a0_a_q0       | `a0_a_q0_oklab_b8_angle_descending_interleave_w1_b1`      | balanced |  128.62 |    8.97x |    1 | grid64       | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a0_a_q0_oklab_b8_angle_descending_interleave_w1_b1__balanced__r0.jsonl.gz")      |
| a0_a_q1       | `a0_a_q1_oklab_b8_angle_descending_interleave_w1_b1`      | balanced |  131.39 |    8.90x |    1 | grid128      | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a0_a_q1_oklab_b8_angle_descending_interleave_w1_b1__balanced__r0.jsonl.gz")      |
| a0_a_q1       | `a0_a_q1_shuffle`                                         | balanced |  134.40 |    8.65x |    3 | grid128      | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a0_a_q1_shuffle__balanced__r0.jsonl.gz")                                         |
| a0_a_q0       | `a0_a_q0_shuffle`                                         | grid256  |  114.98 |    7.85x |    1 | grid64       | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a0_a_q0_shuffle__grid256__r0.jsonl.gz")                                          |
| a1_a_q1       | `a1_a_q1_oklab_hue`                                       | tight    |  151.60 |    6.25x |    3 | octree256    | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q1_oklab_hue__tight__r0.jsonl.gz")                                          |
| a1_mn_q1      | `a1_mn_q1_shuffle`                                        | grid64   |  241.35 |    5.86x |    1 | octree256    | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q1_shuffle__grid64__r0.jsonl.gz")                                          |
| a1_a_q1       | `a1_a_q1_oklab_b4_population_ascending_concat_w0_b1`      | tight    |  160.73 |    5.72x |    1 | octree256    | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q1_oklab_b4_population_ascending_concat_w0_b1__tight__r0.jsonl.gz")         |
| a0_a_q1       | `a0_a_q1_hsv_b8_population_ascending_interleave_w0_b0`    | balanced |   66.25 |    5.04x |    1 | grid256      | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a0_a_q1_hsv_b8_population_ascending_interleave_w0_b0__balanced__r0.jsonl.gz")    |
| a1_a_q1       | `a1_a_q1_corners_rankings_toward_binary`                  | grid64   |  155.02 |    4.97x |    1 | octree256    | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q1_corners_rankings_toward_binary__grid64__r0.jsonl.gz")                    |
| a1_mn_q0      | `a1_mn_q0_shuffle`                                        | lattice  |   89.62 |    4.81x |    1 | grid64       | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q0_shuffle__lattice__r0.jsonl.gz")                                         |
| a1_a_q0       | `a1_a_q0_oklab_hue`                                       | tight    |  148.56 |    4.79x |    3 | octree64     | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q0_oklab_hue__tight__r0.jsonl.gz")                                          |
| a1_mn_q1      | `a1_mn_q1_corners_rankings_toward_binary`                 | octree64 |  294.19 |    4.53x |    1 | octree256    | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q1_corners_rankings_toward_binary__octree64__r0.jsonl.gz")                 |
| a1_mn_q1      | `a1_mn_q1_corners_nearest_away_binary`                    | octree64 |  289.24 |    4.39x |    1 | octree256    | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q1_corners_nearest_away_binary__octree64__r0.jsonl.gz")                    |
| a1_a_q0       | `a1_a_q0_oklab_b3_angle_ascending_concat_w0_b1`           | tight    |  143.54 |    4.24x |    1 | octree128    | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q0_oklab_b3_angle_ascending_concat_w0_b1__tight__r0.jsonl.gz")              |
| a1_a_q0       | `a1_a_q0_corners_rankings_toward_binary`                  | grid64   |  131.76 |    3.93x |    3 | octree128    | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q0_corners_rankings_toward_binary__grid64__r0.jsonl.gz")                    |
| a1_mn_q0      | `a1_mn_q0_oklab_hue`                                      | tight    |  136.53 |    3.28x |    3 | octree128    | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q0_oklab_hue__tight__r0.jsonl.gz")                                         |
| a1_mn_q0      | `a1_mn_q0_corners_rankings_toward_binary`                 | octree32 |  290.96 |    3.17x |    1 | octree128    | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q0_corners_rankings_toward_binary__octree32__r0.jsonl.gz")                 |
| a2_a_q0       | `a2_a_q0_oklab_b32_population_ascending_interleave_w1_b1` | balanced |  135.31 |    3.02x |    1 | lattice      | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a2_a_q0_oklab_b32_population_ascending_interleave_w1_b1__balanced__r0.jsonl.gz") |
| a2_a_q0       | `a2_a_q0_shuffle`                                         | balanced |  134.22 |    2.92x |    3 | lattice      | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a2_a_q0_shuffle__balanced__r0.jsonl.gz")                                         |
| a2_a_q0       | `a2_a_q0_oklab_b8_angle_descending_interleave_w1_b1`      | balanced |  136.15 |    2.91x |    1 | lattice      | [log](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a2_a_q0_oklab_b8_angle_descending_interleave_w1_b1__balanced__r0.jsonl.gz")      |

## Unresolved censored comparisons

These cases have no completed runtime for the listed index. Limits apply to a worker phase, which also includes delivery and verification overhead.

| Case                                                    | Index    | Attempts                                        | Evidence                                                                                                                                                                                                                                                                                                                                 |
| ------------------------------------------------------- | -------- | ----------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `a0_a_q0_hsv_b3_angle_ascending_interleave_w0_b1`       | lattice  | study deadline during setup                     | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a0_a_q0_hsv_b3_angle_ascending_interleave_w0_b1__lattice__r0.jsonl.gz")                                                                                                                                             |
| `a1_a_q0_corners_nearest_away_binary`                   | grid32   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q0_corners_nearest_away_binary__grid32__r0.jsonl.gz")                                                                                                                                                          |
| `a1_a_q0_corners_nearest_away_binary`                   | grid64   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q0_corners_nearest_away_binary__grid64__r0.jsonl.gz")                                                                                                                                                          |
| `a1_a_q0_hsv_hue`                                       | grid64   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q0_hsv_hue__grid64__r0.jsonl.gz")                                                                                                                                                                              |
| `a1_a_q0_oklab_b3_angle_ascending_concat_w0_b1`         | grid64   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q0_oklab_b3_angle_ascending_concat_w0_b1__grid64__r0.jsonl.gz")                                                                                                                                                |
| `a1_a_q0_oklab_hue`                                     | grid32   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q0_oklab_hue__grid32__r0.jsonl.gz")                                                                                                                                                                            |
| `a1_a_q0_oklab_hue`                                     | grid64   | growth_timeout at 180s, growth_timeout at 1800s | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q0_oklab_hue__grid64__r0.jsonl.gz"), [log 2](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q0_oklab_hue__grid64__r1.jsonl.gz")             |
| `a1_a_q1_corners_nearest_away_binary`                   | grid128  | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q1_corners_nearest_away_binary__grid128__r0.jsonl.gz")                                                                                                                                                         |
| `a1_a_q1_corners_nearest_away_binary`                   | grid64   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q1_corners_nearest_away_binary__grid64__r0.jsonl.gz")                                                                                                                                                          |
| `a1_a_q1_corners_rankings_toward_binary`                | grid128  | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q1_corners_rankings_toward_binary__grid128__r0.jsonl.gz")                                                                                                                                                      |
| `a1_a_q1_hsv_hue`                                       | grid128  | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q1_hsv_hue__grid128__r0.jsonl.gz")                                                                                                                                                                             |
| `a1_a_q1_oklab_b4_population_ascending_concat_w0_b1`    | grid128  | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q1_oklab_b4_population_ascending_concat_w0_b1__grid128__r0.jsonl.gz")                                                                                                                                          |
| `a1_a_q1_oklab_hue`                                     | grid128  | growth_timeout at 180s, growth_timeout at 1800s | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q1_oklab_hue__grid128__r0.jsonl.gz"), [log 2](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q1_oklab_hue__grid128__r1.jsonl.gz")           |
| `a1_a_q1_oklab_hue`                                     | grid64   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_a_q1_oklab_hue__grid64__r0.jsonl.gz")                                                                                                                                                                            |
| `a1_mn_q0_corner7_toward`                               | grid64   | growth_timeout at 180s, growth_timeout at 1800s | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q0_corner7_toward__grid64__r0.jsonl.gz"), [log 2](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q0_corner7_toward__grid64__r1.jsonl.gz") |
| `a1_mn_q0_corner7_toward`                               | lattice  | growth_timeout at 300s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q0_corner7_toward__lattice__r0.jsonl.gz")                                                                                                                                                                     |
| `a1_mn_q0_corners_nearest_away_binary`                  | grid32   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q0_corners_nearest_away_binary__grid32__r0.jsonl.gz")                                                                                                                                                         |
| `a1_mn_q0_corners_nearest_away_binary`                  | grid64   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q0_corners_nearest_away_binary__grid64__r0.jsonl.gz")                                                                                                                                                         |
| `a1_mn_q0_corners_rankings_toward_binary`               | grid32   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q0_corners_rankings_toward_binary__grid32__r0.jsonl.gz")                                                                                                                                                      |
| `a1_mn_q0_corners_rankings_toward_binary`               | grid64   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q0_corners_rankings_toward_binary__grid64__r0.jsonl.gz")                                                                                                                                                      |
| `a1_mn_q0_hsv_hue`                                      | grid64   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q0_hsv_hue__grid64__r0.jsonl.gz")                                                                                                                                                                             |
| `a1_mn_q0_oklab_hue`                                    | grid32   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q0_oklab_hue__grid32__r0.jsonl.gz")                                                                                                                                                                           |
| `a1_mn_q0_oklab_hue`                                    | grid64   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q0_oklab_hue__grid64__r0.jsonl.gz")                                                                                                                                                                           |
| `a1_mn_q1_corner1_away`                                 | grid128  | growth_timeout at 180s, growth_timeout at 1800s | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q1_corner1_away__grid128__r0.jsonl.gz"), [log 2](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q1_corner1_away__grid128__r1.jsonl.gz")   |
| `a1_mn_q1_corners_nearest_away_binary`                  | grid128  | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q1_corners_nearest_away_binary__grid128__r0.jsonl.gz")                                                                                                                                                        |
| `a1_mn_q1_corners_nearest_away_binary`                  | grid64   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q1_corners_nearest_away_binary__grid64__r0.jsonl.gz")                                                                                                                                                         |
| `a1_mn_q1_corners_rankings_toward_binary`               | grid128  | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q1_corners_rankings_toward_binary__grid128__r0.jsonl.gz")                                                                                                                                                     |
| `a1_mn_q1_corners_rankings_toward_binary`               | grid64   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q1_corners_rankings_toward_binary__grid64__r0.jsonl.gz")                                                                                                                                                      |
| `a1_mn_q1_hsv_b8_population_ascending_interleave_w0_b0` | grid128  | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q1_hsv_b8_population_ascending_interleave_w0_b0__grid128__r0.jsonl.gz")                                                                                                                                       |
| `a1_mn_q1_hsv_b8_population_ascending_interleave_w0_b0` | grid64   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q1_hsv_b8_population_ascending_interleave_w0_b0__grid64__r0.jsonl.gz")                                                                                                                                        |
| `a1_mn_q1_hsv_hue`                                      | grid128  | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q1_hsv_hue__grid128__r0.jsonl.gz")                                                                                                                                                                            |
| `a1_mn_q1_oklab_hue`                                    | grid128  | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q1_oklab_hue__grid128__r0.jsonl.gz")                                                                                                                                                                          |
| `a1_mn_q1_oklab_hue`                                    | grid64   | growth_timeout at 180s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a1_mn_q1_oklab_hue__grid64__r0.jsonl.gz")                                                                                                                                                                           |
| `a2_a_q1_oklab_b8_angle_descending_interleave_w1_b1`    | grid128  | growth_timeout at 900s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a2_a_q1_oklab_b8_angle_descending_interleave_w1_b1__grid128__r0.jsonl.gz")                                                                                                                                          |
| `a2_a_q1_oklab_b8_angle_descending_interleave_w1_b1`    | octree64 | growth_timeout at 900s                          | [log 1](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_4096/a2_a_q1_oklab_b8_angle_descending_interleave_w1_b1__octree64__r0.jsonl.gz")                                                                                                                                         |
