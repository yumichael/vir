# Allrgb strategy: selected-path timing tables

Generated from the frozen ledgers by [summarize_allrgb_strategy.py](experiments/summarize_allrgb_strategy.py). See the [research report](allrgb_strategy.md) for the proposal, interpretation, and earlier development comparisons.

All images are 4096x4096 allrgb with 24 starts. Times are seconds, using the median when repetitions exist. Hot growth includes index construction and migration; palette preparation and saving are excluded. First call includes compilation plus a small growth/verification call. Template setup is separate. Peak RSS is the largest whole-worker measurement across repetitions, including preparation and compilation.

Each case lists its expected repetitions and every declared candidate. A missing hot time stays missing; caps and unfinished attempts are reported as outcomes rather than substituted into timing medians. Incumbent and proposed may resolve to the same implementation, especially for usual algorithm-2 cases.

## Original usual-case confirmations

[Input and candidate manifest](results/allrgb_strategy_selected_usual_cases.json): 72 of 72 attempts finished; outcomes: {"completed": 72}.

### Usual: a=0, RGB: chroma

`allrgb_strategy_selected_usual_chroma_a0_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |   Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | ----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 8.805 |      6.231 |          0.161 |          4.698 | 1 completed |
| `incumbent` | 8.338 |      6.217 |              — |          4.900 | 1 completed |

### Usual: a=0, RGB: corners

`allrgb_strategy_selected_usual_corners_a0_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 11.481 |      6.569 |          0.163 |          9.031 | 1 completed |
| `incumbent` | 11.420 |      6.519 |              — |          9.220 | 1 completed |

### Usual: a=0, RGB: hue

`allrgb_strategy_selected_usual_hue_a0_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  |  8.859 |      6.382 |          0.157 |          5.087 | 1 completed |
| `incumbent` | 13.014 |      6.356 |              — |          5.165 | 1 completed |

### Usual: a=0, RGB: hue31

`allrgb_strategy_selected_usual_hue31_a0_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  |  9.880 |      6.582 |          0.163 |          4.698 | 1 completed |
| `incumbent` | 16.528 |      6.533 |              — |          4.704 | 1 completed |

### Usual: a=0, RGB: hue48 blocks

`allrgb_strategy_selected_usual_hue48_blocks_a0_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |   Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | ----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 6.572 |      6.246 |          0.156 |          4.392 | 1 completed |
| `incumbent` | 8.054 |      6.211 |              — |          4.367 | 1 completed |

### Usual: a=0, RGB: shuffle

`allrgb_strategy_selected_usual_shuffle_a0_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |   Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | ----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 9.091 |      6.282 |          0.157 |          3.866 | 1 completed |
| `incumbent` | 9.943 |      6.289 |              — |          3.844 | 1 completed |

### Usual: a=0, Oklab: chroma

`allrgb_strategy_selected_usual_chroma_a0_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |   Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | ----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 8.150 |      6.418 |          0.157 |          4.700 | 1 completed |
| `incumbent` | 9.251 |      6.644 |              — |          4.601 | 1 completed |

### Usual: a=0, Oklab: corners

`allrgb_strategy_selected_usual_corners_a0_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  |  9.887 |      6.262 |          0.157 |          9.064 | 1 completed |
| `incumbent` | 12.092 |      6.766 |              — |          9.329 | 1 completed |

### Usual: a=0, Oklab: hue

`allrgb_strategy_selected_usual_hue_a0_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |   Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | ----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 8.696 |      6.323 |          0.162 |          4.700 | 1 completed |
| `incumbent` | 8.072 |      6.247 |              — |          5.080 | 1 completed |

### Usual: a=0, Oklab: hue31

`allrgb_strategy_selected_usual_hue31_a0_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  |  8.194 |      6.244 |          0.156 |          4.821 | 1 completed |
| `incumbent` | 13.211 |      6.276 |              — |          4.737 | 1 completed |

### Usual: a=0, Oklab: hue48 blocks

`allrgb_strategy_selected_usual_hue48_blocks_a0_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |   Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | ----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 7.191 |      6.410 |          0.157 |          4.626 | 1 completed |
| `incumbent` | 9.399 |      6.492 |              — |          4.581 | 1 completed |

### Usual: a=0, Oklab: shuffle

`allrgb_strategy_selected_usual_shuffle_a0_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  |  8.426 |      6.237 |          0.157 |          4.247 | 1 completed |
| `incumbent` | 10.311 |      6.269 |              — |          4.224 | 1 completed |

### Usual: a=1, RGB, mean: chroma

`allrgb_strategy_selected_usual_chroma_a_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 12.643 |      5.826 |          0.157 |          5.063 | 1 completed |
| `incumbent` | 13.494 |      5.825 |              — |          4.429 | 1 completed |

### Usual: a=1, RGB, mean: corners

`allrgb_strategy_selected_usual_corners_a_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 25.377 |      6.087 |          0.159 |          8.779 | 1 completed |
| `incumbent` | 26.859 |      6.065 |              — |          8.835 | 1 completed |

### Usual: a=1, RGB, mean: hue

`allrgb_strategy_selected_usual_hue_a_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 21.164 |      5.854 |          0.157 |          5.061 | 1 completed |
| `incumbent` | 24.967 |      5.840 |              — |          5.061 | 1 completed |

### Usual: a=1, RGB, mean: shuffle

`allrgb_strategy_selected_usual_shuffle_a_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  |  9.764 |      5.805 |          0.158 |          3.991 | 1 completed |
| `incumbent` | 13.473 |      5.829 |              — |          3.970 | 1 completed |

### Usual: a=1, RGB, minimum: chroma

`allrgb_strategy_selected_usual_chroma_mn_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 15.414 |      6.161 |          0.171 |          4.448 | 1 completed |
| `incumbent` | 16.090 |      6.180 |              — |          4.438 | 1 completed |

### Usual: a=1, RGB, minimum: corners

`allrgb_strategy_selected_usual_corners_mn_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 48.685 |      6.094 |          0.164 |          8.564 | 1 completed |
| `incumbent` | 50.326 |      6.098 |              — |          8.835 | 1 completed |

### Usual: a=1, RGB, minimum: hue

`allrgb_strategy_selected_usual_hue_mn_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 27.054 |      5.881 |          0.157 |          4.451 | 1 completed |
| `incumbent` | 27.758 |      5.915 |              — |          4.429 | 1 completed |

### Usual: a=1, RGB, minimum: shuffle

`allrgb_strategy_selected_usual_shuffle_mn_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 12.195 |      5.994 |          0.158 |          3.990 | 1 completed |
| `incumbent` | 13.685 |      6.053 |              — |          3.972 | 1 completed |

### Usual: a=1, RGB, maximum: chroma

`allrgb_strategy_selected_usual_chroma_mx_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 23.712 |      6.178 |          0.160 |          4.463 | 1 completed |
| `incumbent` | 24.639 |      6.179 |              — |          4.440 | 1 completed |

### Usual: a=1, RGB, maximum: corners

`allrgb_strategy_selected_usual_corners_mx_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 57.747 |      6.101 |          0.158 |          8.850 | 1 completed |
| `incumbent` | 58.385 |      6.111 |              — |          8.839 | 1 completed |

### Usual: a=1, RGB, maximum: hue

`allrgb_strategy_selected_usual_hue_mx_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 29.708 |      6.062 |          0.157 |          4.453 | 1 completed |
| `incumbent` | 33.301 |      6.104 |              — |          5.059 | 1 completed |

### Usual: a=1, RGB, maximum: shuffle

`allrgb_strategy_selected_usual_shuffle_mx_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 13.770 |      6.127 |          0.160 |          3.990 | 1 completed |
| `incumbent` | 15.589 |      6.147 |              — |          3.970 | 1 completed |

### Usual: a=1, Oklab, mean: chroma

`allrgb_strategy_selected_usual_chroma_a_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 14.225 |      5.871 |          0.157 |          4.625 | 1 completed |
| `incumbent` | 15.030 |      5.941 |              — |          4.561 | 1 completed |

### Usual: a=1, Oklab, mean: corners

`allrgb_strategy_selected_usual_corners_a_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 20.841 |      6.086 |          0.164 |          9.622 | 1 completed |
| `incumbent` | 21.634 |      6.102 |              — |          9.339 | 1 completed |

### Usual: a=1, Oklab, mean: hue

`allrgb_strategy_selected_usual_hue_a_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 16.776 |      5.873 |          0.157 |          4.636 | 1 completed |
| `incumbent` | 19.187 |      5.991 |              — |          5.266 | 1 completed |

### Usual: a=1, Oklab, mean: shuffle

`allrgb_strategy_selected_usual_shuffle_a_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  |  9.518 |      5.794 |          0.158 |          4.370 | 1 completed |
| `incumbent` | 11.427 |      5.870 |              — |          4.349 | 1 completed |

### Usual: a=1, Oklab, minimum: chroma

`allrgb_strategy_selected_usual_chroma_mn_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 26.148 |      6.195 |          0.159 |          4.563 | 1 completed |
| `incumbent` | 26.916 |      6.196 |              — |          4.543 | 1 completed |

### Usual: a=1, Oklab, minimum: corners

`allrgb_strategy_selected_usual_corners_mn_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 46.311 |      6.163 |          0.159 |          9.225 | 1 completed |
| `incumbent` | 47.133 |      6.212 |              — |          9.220 | 1 completed |

### Usual: a=1, Oklab, minimum: hue

`allrgb_strategy_selected_usual_hue_mn_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 30.929 |      6.000 |          0.157 |          4.564 | 1 completed |
| `incumbent` | 30.966 |      6.073 |              — |          4.543 | 1 completed |

### Usual: a=1, Oklab, minimum: shuffle

`allrgb_strategy_selected_usual_shuffle_mn_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 16.690 |      6.062 |          0.156 |          4.854 | 1 completed |
| `incumbent` | 19.062 |      6.042 |              — |          4.844 | 1 completed |

### Usual: a=1, Oklab, maximum: chroma

`allrgb_strategy_selected_usual_chroma_mx_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 25.020 |      6.134 |          0.159 |          4.572 | 1 completed |
| `incumbent` | 25.888 |      6.144 |              — |          4.553 | 1 completed |

### Usual: a=1, Oklab, maximum: corners

`allrgb_strategy_selected_usual_corners_mx_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 37.197 |      6.319 |          0.158 |          8.374 | 1 completed |
| `incumbent` | 38.514 |      6.099 |              — |          9.538 | 1 completed |

### Usual: a=1, Oklab, maximum: hue

`allrgb_strategy_selected_usual_hue_mx_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 34.362 |      5.920 |          0.157 |          4.566 | 1 completed |
| `incumbent` | 37.781 |      5.952 |              — |          5.294 | 1 completed |

### Usual: a=1, Oklab, maximum: shuffle

`allrgb_strategy_selected_usual_shuffle_mx_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 4201; 1 repetition(s).

| Candidate   |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ----------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`  | 15.158 |      6.112 |          0.158 |          4.753 | 1 completed |
| `incumbent` | 17.638 |      6.139 |              — |          4.734 | 1 completed |

## Prospective validation

[Input and candidate manifest](results/allrgb_strategy_validation_cases.json): 376 of 376 attempts finished; outcomes: {"completed": 376}.

### Validation: a=0, RGB: chroma blocks

`allrgb_strategy_validation_chroma_blocks_a0_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  8.914 |      6.204 |          0.156 |          4.668 | 2 completed |
| `incumbent`                  | 16.041 |      6.187 |              — |          4.517 | 2 completed |
| `adaptive128_32`             | 25.776 |      4.188 |              — |          4.403 | 2 completed |
| `template4_grid128_box_o128` | 15.728 |      6.218 |          0.157 |          4.538 | 2 completed |
| `template4_grid64_o128`      |  8.759 |      6.186 |          0.155 |          4.677 | 2 completed |

### Validation: a=0, RGB: complement16381

`allrgb_strategy_validation_complement16381_a0_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  8.205 |      6.283 |          0.155 |          5.148 | 2 completed |
| `incumbent`                  |  9.649 |      6.672 |              — |          5.197 | 2 completed |
| `adaptive128_32`             | 18.209 |      4.633 |              — |          4.548 | 2 completed |
| `template4_grid128_box_o128` |  8.146 |      6.791 |          0.162 |          5.186 | 2 completed |
| `template4_grid64_o128`      | 10.292 |      6.769 |          0.160 |          5.185 | 2 completed |

### Validation: a=0, RGB: corners inward

`allrgb_strategy_validation_corners_inward_a0_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 10.172 |      6.405 |          0.156 |          8.908 | 2 completed |
| `incumbent`                  | 11.225 |      6.348 |              — |          9.023 | 2 completed |
| `adaptive128_32`             | 20.426 |      4.296 |              — |          8.903 | 2 completed |
| `template4_grid128_box_o128` |  9.309 |      6.390 |          0.157 |          9.028 | 2 completed |
| `template4_grid64_o128`      | 10.849 |      6.340 |          0.157 |          8.978 | 2 completed |

### Validation: a=0, RGB: hsv hue

`allrgb_strategy_validation_hsv_hue_a0_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  8.977 |      6.236 |          0.157 |          4.763 | 2 completed |
| `incumbent`                  | 10.478 |      6.194 |              — |          4.796 | 2 completed |
| `adaptive128_32`             | 17.593 |      4.167 |              — |          4.194 | 2 completed |
| `template4_grid128_box_o128` |  7.704 |      6.256 |          0.157 |          4.773 | 2 completed |
| `template4_grid64_o128`      | 10.622 |      6.182 |          0.155 |          4.757 | 2 completed |

### Validation: a=0, RGB: hue53

`allrgb_strategy_validation_hue53_a0_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 10.136 |      6.301 |          0.157 |          4.562 | 2 completed |
| `incumbent`                  | 15.420 |      6.335 |              — |          4.545 | 2 completed |
| `adaptive128_32`             | 24.855 |      4.226 |              — |          4.563 | 2 completed |
| `template4_grid128_box_o128` | 13.392 |      6.379 |          0.157 |          4.566 | 2 completed |
| `template4_grid64_o128`      |  8.992 |      6.290 |          0.156 |          4.560 | 2 completed |

### Validation: a=0, RGB: hue72 blocks

`allrgb_strategy_validation_hue72_blocks_a0_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  6.802 |      6.821 |          0.166 |          4.935 | 2 completed |
| `incumbent`                  |  7.963 |      6.776 |              — |          4.801 | 2 completed |
| `adaptive128_32`             | 20.880 |      4.603 |              — |          4.678 | 2 completed |
| `template4_grid128_box_o128` |  7.080 |      6.808 |          0.166 |          4.951 | 2 completed |
| `template4_grid64_o128`      |  6.708 |      6.755 |          0.176 |          4.941 | 2 completed |

### Validation: a=0, RGB: shuffle

`allrgb_strategy_validation_shuffle_a0_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 3 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 10.619 |      6.820 |          0.168 |          3.868 | 3 completed |
| `incumbent`                  | 11.599 |      6.776 |              — |          3.844 | 3 completed |
| `adaptive128_32`             | 30.510 |      4.570 |              — |          3.736 | 3 completed |
| `template4_grid128_box_o128` | 20.112 |      6.819 |          0.168 |          4.256 | 3 completed |
| `template4_grid64_o128`      | 10.335 |      6.780 |          0.166 |          3.865 | 3 completed |

### Validation: a=0, RGB: spiral5

`allrgb_strategy_validation_spiral5_a0_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  9.330 |      6.312 |          0.156 |          4.495 | 2 completed |
| `incumbent`                  |  9.753 |      6.271 |              — |          4.647 | 2 completed |
| `adaptive128_32`             | 19.091 |      4.282 |              — |          4.240 | 2 completed |
| `template4_grid128_box_o128` |  9.386 |      6.302 |          0.156 |          4.498 | 2 completed |
| `template4_grid64_o128`      | 10.078 |      6.300 |          0.159 |          4.494 | 2 completed |

### Validation: a=0, Oklab: chroma blocks

`allrgb_strategy_validation_chroma_blocks_a0_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  8.759 |      6.446 |          0.161 |          5.043 | 2 completed |
| `incumbent`                  | 17.774 |      6.657 |              — |          5.021 | 2 completed |
| `adaptive256_32`             | 29.797 |      4.398 |              — |          5.028 | 2 completed |
| `template4_grid128_o128`     | 10.446 |      6.508 |          0.158 |          4.917 | 2 completed |
| `template4_grid256_box_o128` | 16.657 |      6.744 |          0.164 |          4.917 | 2 completed |

### Validation: a=0, Oklab: complement16381

`allrgb_strategy_validation_complement16381_a0_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  8.222 |      6.284 |          0.156 |          5.023 | 2 completed |
| `incumbent`                  |  8.193 |      6.272 |              — |          5.542 | 2 completed |
| `adaptive256_32`             | 16.489 |      4.356 |              — |          5.026 | 2 completed |
| `template4_grid128_o128`     |  9.185 |      6.214 |          0.156 |          5.023 | 2 completed |
| `template4_grid256_box_o128` |  8.437 |      6.379 |          0.157 |          5.030 | 2 completed |

### Validation: a=0, Oklab: corners inward

`allrgb_strategy_validation_corners_inward_a0_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 10.833 |      6.462 |          0.160 |          9.264 | 2 completed |
| `incumbent`                  | 11.196 |      6.497 |              — |          9.135 | 2 completed |
| `adaptive256_32`             | 20.116 |      4.434 |              — |          9.469 | 2 completed |
| `template4_grid128_o128`     | 11.104 |      6.392 |          0.157 |          9.144 | 2 completed |
| `template4_grid256_box_o128` |  9.267 |      6.450 |          0.156 |          9.475 | 2 completed |

### Validation: a=0, Oklab: hsv hue

`allrgb_strategy_validation_hsv_hue_a0_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  7.797 |      6.267 |          0.157 |          4.703 | 2 completed |
| `incumbent`                  |  8.350 |      6.320 |              — |          4.726 | 2 completed |
| `adaptive256_32`             | 14.964 |      4.186 |              — |          4.730 | 2 completed |
| `template4_grid128_o128`     |  8.947 |      6.213 |          0.155 |          4.709 | 2 completed |
| `template4_grid256_box_o128` |  7.694 |      6.261 |          0.157 |          4.750 | 2 completed |

### Validation: a=0, Oklab: hue53

`allrgb_strategy_validation_hue53_a0_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  8.718 |      6.237 |          0.157 |          4.548 | 2 completed |
| `incumbent`                  | 14.515 |      6.280 |              — |          4.590 | 2 completed |
| `adaptive256_32`             | 23.631 |      4.147 |              — |          4.724 | 2 completed |
| `template4_grid128_o128`     |  8.652 |      6.171 |          0.155 |          4.690 | 2 completed |
| `template4_grid256_box_o128` | 12.669 |      6.225 |          0.157 |          4.608 | 2 completed |

### Validation: a=0, Oklab: hue72 blocks

`allrgb_strategy_validation_hue72_blocks_a0_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  6.958 |      6.293 |          0.156 |          4.808 | 2 completed |
| `incumbent`                  |  9.071 |      6.275 |              — |          4.794 | 2 completed |
| `adaptive256_32`             | 19.470 |      4.192 |              — |          4.791 | 2 completed |
| `template4_grid128_o128`     |  7.255 |      6.246 |          0.155 |          4.793 | 2 completed |
| `template4_grid256_box_o128` |  7.296 |      6.283 |          0.156 |          4.809 | 2 completed |

### Validation: a=0, Oklab: shuffle

`allrgb_strategy_validation_shuffle_a0_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 3 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  9.044 |      6.249 |          0.157 |          4.248 | 3 completed |
| `incumbent`                  | 10.874 |      6.246 |              — |          4.226 | 3 completed |
| `adaptive256_32`             | 26.222 |      4.192 |              — |          4.274 | 3 completed |
| `template4_grid128_o128`     |  9.349 |      6.190 |          0.155 |          4.244 | 3 completed |
| `template4_grid256_box_o128` | 14.214 |      6.244 |          0.157 |          4.500 | 3 completed |

### Validation: a=0, Oklab: spiral5

`allrgb_strategy_validation_spiral5_a0_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  9.234 |      6.276 |          0.157 |          4.875 | 2 completed |
| `incumbent`                  | 10.767 |      6.516 |              — |          4.727 | 2 completed |
| `adaptive256_32`             | 17.366 |      4.203 |              — |          4.853 | 2 completed |
| `template4_grid128_o128`     | 12.454 |      6.453 |          0.157 |          4.746 | 2 completed |
| `template4_grid256_box_o128` |  8.602 |      6.307 |          0.157 |          4.872 | 2 completed |

### Validation: a=1, RGB, mean: complement16381

`allrgb_strategy_validation_complement16381_a_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 18.443 |      5.887 |          0.156 |          4.803 | 2 completed |
| `incumbent`                  | 23.798 |      6.032 |              — |          5.295 | 2 completed |
| `adaptive128_32`             | 28.583 |      3.879 |              — |          4.671 | 2 completed |
| `phase4_grid64_box_guard`    | 17.974 |      5.931 |          0.157 |          5.300 | 2 completed |
| `template4_grid128_box_o128` | 17.211 |      5.861 |          0.156 |          5.308 | 2 completed |

### Validation: a=1, RGB, mean: hue72 blocks

`allrgb_strategy_validation_hue72_blocks_a_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  8.688 |      5.975 |          0.160 |          4.688 | 2 completed |
| `incumbent`                  | 22.799 |      5.951 |              — |          5.290 | 2 completed |
| `adaptive128_32`             | 22.717 |      3.855 |              — |          4.826 | 2 completed |
| `phase4_grid64_box_guard`    | 22.280 |      6.048 |          0.162 |          5.307 | 2 completed |
| `template4_grid128_box_o128` |  9.557 |      5.834 |          0.156 |          4.689 | 2 completed |

### Validation: a=1, RGB, mean: shuffle

`allrgb_strategy_validation_shuffle_a_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 3 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 10.562 |      5.922 |          0.157 |          3.991 | 3 completed |
| `incumbent`                  | 12.314 |      5.973 |              — |          3.973 | 3 completed |
| `adaptive128_32`             | 29.357 |      3.873 |              — |          3.860 | 3 completed |
| `phase4_grid64_box_guard`    | 10.561 |      5.957 |          0.158 |          3.993 | 3 completed |
| `template4_grid128_box_o128` | 18.260 |      5.924 |          0.158 |          4.211 | 3 completed |

### Validation: a=1, RGB, minimum: chroma blocks

`allrgb_strategy_validation_chroma_blocks_mn_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 12.921 |      5.965 |          0.157 |          4.804 | 2 completed |
| `incumbent`                  | 15.448 |      6.113 |              — |          4.393 | 2 completed |
| `adaptive128_32`             | 30.049 |      3.907 |              — |          4.526 | 2 completed |
| `phase4_grid64_box_guard`    | 13.677 |      6.132 |          0.159 |          4.820 | 2 completed |
| `template4_grid128_box_o128` | 18.158 |      5.903 |          0.158 |          4.436 | 2 completed |

### Validation: a=1, RGB, minimum: hsv hue

`allrgb_strategy_validation_hsv_hue_mn_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 37.257 |      5.911 |          0.156 |          4.838 | 2 completed |
| `incumbent`                  | 42.494 |      6.157 |              — |          4.826 | 2 completed |
| `adaptive128_32`             | 44.414 |      3.849 |              — |          4.316 | 2 completed |
| `phase4_grid64_box_guard`    | 40.794 |      5.946 |          0.157 |          4.846 | 2 completed |
| `template4_grid128_box_o128` | 40.067 |      5.962 |          0.157 |          4.857 | 2 completed |

### Validation: a=1, RGB, minimum: spiral5

`allrgb_strategy_validation_spiral5_mn_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 41.464 |      5.954 |          0.157 |          4.868 | 2 completed |
| `incumbent`                  | 37.670 |      5.973 |              — |          4.850 | 2 completed |
| `adaptive128_32`             | 42.731 |      3.863 |              — |          4.348 | 2 completed |
| `phase4_grid64_box_guard`    | 35.325 |      5.968 |          0.157 |          4.871 | 2 completed |
| `template4_grid128_box_o128` | 35.856 |      6.048 |          0.158 |          4.872 | 2 completed |

### Validation: a=1, RGB, maximum: corners inward

`allrgb_strategy_validation_corners_inward_mx_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 31.017 |      5.968 |          0.156 |          8.850 | 2 completed |
| `incumbent`                  | 32.214 |      6.016 |              — |          9.376 | 2 completed |
| `adaptive128_32`             | 39.685 |      3.948 |              — |          9.089 | 2 completed |
| `phase4_grid64_box_guard`    | 31.543 |      6.327 |          0.163 |          8.850 | 2 completed |
| `template4_grid128_box_o128` | 27.539 |      5.952 |          0.156 |          8.845 | 2 completed |

### Validation: a=1, RGB, maximum: hue53

`allrgb_strategy_validation_hue53_mx_a1_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 13.748 |      6.025 |          0.158 |          4.745 | 2 completed |
| `incumbent`                  | 15.133 |      6.040 |              — |          4.729 | 2 completed |
| `adaptive128_32`             | 30.271 |      3.952 |              — |          4.749 | 2 completed |
| `phase4_grid64_box_guard`    | 13.595 |      6.037 |          0.158 |          4.748 | 2 completed |
| `template4_grid128_box_o128` | 17.161 |      6.030 |          0.157 |          4.501 | 2 completed |

### Validation: a=1, Oklab, mean: complement16381

`allrgb_strategy_validation_complement16381_a_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 17.386 |      6.016 |          0.156 |          5.320 | 2 completed |
| `incumbent`                  | 21.233 |      5.983 |              — |          5.873 | 2 completed |
| `adaptive256_32`             | 24.670 |      3.901 |              — |          4.955 | 2 completed |
| `phase4_grid128_box_guard`   | 16.844 |      6.010 |          0.157 |          5.085 | 2 completed |
| `template4_grid256_box_o128` | 15.406 |      5.989 |          0.157 |          5.861 | 2 completed |

### Validation: a=1, Oklab, mean: hue72 blocks

`allrgb_strategy_validation_hue72_blocks_a_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  8.853 |      5.999 |          0.157 |          4.791 | 2 completed |
| `incumbent`                  | 10.559 |      6.155 |              — |          5.000 | 2 completed |
| `adaptive256_32`             | 22.486 |      3.879 |              — |          4.943 | 2 completed |
| `phase4_grid128_box_guard`   |  8.679 |      6.039 |          0.158 |          4.794 | 2 completed |
| `template4_grid256_box_o128` |  9.087 |      6.031 |          0.159 |          4.790 | 2 completed |

### Validation: a=1, Oklab, mean: shuffle

`allrgb_strategy_validation_shuffle_a_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 3 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 10.409 |      5.898 |          0.157 |          4.371 | 3 completed |
| `incumbent`                  | 12.571 |      5.936 |              — |          4.349 | 3 completed |
| `adaptive256_32`             | 28.207 |      3.854 |              — |          4.396 | 3 completed |
| `phase4_grid128_box_guard`   | 10.348 |      5.940 |          0.158 |          4.372 | 3 completed |
| `template4_grid256_box_o128` | 14.947 |      5.907 |          0.157 |          4.417 | 3 completed |

### Validation: a=1, Oklab, minimum: chroma blocks

`allrgb_strategy_validation_chroma_blocks_mn_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 18.118 |      5.987 |          0.156 |          4.915 | 2 completed |
| `incumbent`                  | 19.043 |      6.265 |              — |          5.652 | 2 completed |
| `adaptive256_32`             | 31.779 |      3.946 |              — |          5.027 | 2 completed |
| `phase4_grid128_box_guard`   | 16.218 |      6.094 |          0.158 |          4.916 | 2 completed |
| `template4_grid256_box_o128` | 18.555 |      6.010 |          0.157 |          4.916 | 2 completed |

### Validation: a=1, Oklab, minimum: hsv hue

`allrgb_strategy_validation_hsv_hue_mn_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 33.834 |      5.924 |          0.159 |          5.268 | 2 completed |
| `incumbent`                  | 35.209 |      5.957 |              — |          5.250 | 2 completed |
| `adaptive256_32`             | 39.368 |      3.870 |              — |          4.745 | 2 completed |
| `phase4_grid128_box_guard`   | 34.059 |      5.932 |          0.157 |          5.271 | 2 completed |
| `template4_grid256_box_o128` | 33.186 |      5.928 |          0.157 |          5.318 | 2 completed |

### Validation: a=1, Oklab, minimum: spiral5

`allrgb_strategy_validation_spiral5_mn_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 35.285 |      6.057 |          0.158 |          5.572 | 2 completed |
| `incumbent`                  | 32.508 |      5.957 |              — |          5.507 | 2 completed |
| `adaptive256_32`             | 39.064 |      3.946 |              — |          4.957 | 2 completed |
| `phase4_grid128_box_guard`   | 32.453 |      5.967 |          0.157 |          5.651 | 2 completed |
| `template4_grid256_box_o128` | 30.804 |      5.975 |          0.160 |          5.529 | 2 completed |

### Validation: a=1, Oklab, maximum: corners inward

`allrgb_strategy_validation_corners_inward_mx_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 33.993 |      5.927 |          0.159 |          9.558 | 2 completed |
| `incumbent`                  | 34.471 |      5.965 |              — |          9.147 | 2 completed |
| `adaptive256_32`             | 40.484 |      3.865 |              — |          9.283 | 2 completed |
| `phase4_grid128_box_guard`   | 33.339 |      5.969 |          0.156 |          9.158 | 2 completed |
| `template4_grid256_box_o128` | 29.575 |      5.970 |          0.160 |          9.286 | 2 completed |

### Validation: a=1, Oklab, maximum: hue53

`allrgb_strategy_validation_hue53_mx_a1_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 21.316 |      6.349 |          0.166 |          4.614 | 2 completed |
| `incumbent`                  | 24.049 |      6.470 |              — |          4.469 | 2 completed |
| `adaptive256_32`             | 34.164 |      4.132 |              — |          4.785 | 2 completed |
| `phase4_grid128_box_guard`   | 21.467 |      6.603 |          0.170 |          5.198 | 2 completed |
| `template4_grid256_box_o128` | 20.044 |      6.258 |          0.164 |          5.250 | 2 completed |

### Validation: a=2, RGB: hue53

`allrgb_strategy_validation_hue53_a2_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate    |     Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ------------ | ------: | ---------: | -------------: | -------------: | ----------- |
| `proposed`   |  25.561 |      2.843 |              — |          4.757 | 2 completed |
| `incumbent`  |  25.137 |      2.735 |              — |          4.757 | 2 completed |
| `grid128`    |  77.797 |      2.798 |              — |          4.887 | 2 completed |
| `spread_tie` | 108.499 |      3.237 |              — |          5.411 | 2 completed |

### Validation: a=2, RGB: shuffle

`allrgb_strategy_validation_shuffle_a2_q0`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 3 repetition(s).

| Candidate    |     Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ------------ | ------: | ---------: | -------------: | -------------: | ----------- |
| `proposed`   |  40.361 |      2.414 |              — |          3.873 | 3 completed |
| `incumbent`  |  40.293 |      2.409 |              — |          3.872 | 3 completed |
| `grid128`    |  91.036 |      2.476 |              — |          4.007 | 3 completed |
| `spread_tie` | 118.530 |      2.850 |              — |          4.709 | 3 completed |

### Validation: a=2, Oklab: corners inward

`allrgb_strategy_validation_corners_inward_a2_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate        |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`       | 16.970 |      6.777 |              — |          9.134 | 2 completed |
| `incumbent`      | 16.972 |      6.806 |              — |          9.132 | 2 completed |
| `adaptive256_32` | 35.626 |      5.006 |              — |          9.370 | 2 completed |
| `grid256`        | 84.914 |      2.575 |              — |          9.332 | 2 completed |

### Validation: a=2, Oklab: spiral5

`allrgb_strategy_validation_spiral5_a2_q1`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate        |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`       | 12.878 |      6.831 |              — |          5.184 | 2 completed |
| `incumbent`      | 13.683 |      7.155 |              — |          5.558 | 2 completed |
| `adaptive256_32` | 31.744 |      4.902 |              — |          6.422 | 2 completed |
| `grid256`        | 54.847 |      2.597 |              — |          5.031 | 2 completed |

## Additional parameter settings

[Input and candidate manifest](results/allrgb_strategy_selected_carryover_cases.json): 78 of 78 attempts finished; outcomes: {"completed": 78}.

### Carryover: a=0, RGB: neighborhood starts

`selected_carryover_allrgb_strategy_carryover_neighborhood_starts_a0_q0`; `cd=2, cj=1e-09, g=e, fcp=0, pd=2`; layout `diagonal`; seed 9001; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  9.334 |      6.331 |          0.156 |          5.199 | 2 completed |
| `incumbent`                  | 20.099 |      6.340 |              — |          5.185 | 2 completed |
| `template4_grid128_box_o128` | 21.807 |      6.386 |          0.156 |          5.580 | 2 completed |

### Carryover: a=0, RGB: zero jitter

`selected_carryover_zero_jitter_a0_q0_a`; `cd=2, cj=0, g=f, fcp=inf, pd=2`; layout `random`; seed 9001; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  9.184 |      6.367 |          0.157 |          3.866 | 2 completed |
| `incumbent`                  | 18.481 |      6.376 |              — |          3.853 | 2 completed |
| `template4_grid128_box_o128` | 19.118 |      6.371 |          0.157 |          4.270 | 2 completed |

### Carryover: a=0, Oklab: neighborhood starts

`selected_carryover_allrgb_strategy_carryover_neighborhood_starts_a0_q1`; `cd=2, cj=1e-09, g=f, fcp=-inf, pd=2`; layout `four_islands`; seed 9001; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  8.380 |      6.402 |          0.157 |          4.624 | 2 completed |
| `incumbent`                  | 16.043 |      6.409 |              — |          4.853 | 2 completed |
| `template4_grid256_box_o128` | 13.516 |      6.401 |          0.158 |          4.689 | 2 completed |

### Carryover: a=0, Oklab: zero jitter

`selected_carryover_zero_jitter_a0_q1_a`; `cd=2, cj=0, g=f, fcp=inf, pd=2`; layout `random`; seed 9001; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  8.704 |      6.354 |          0.157 |          4.248 | 2 completed |
| `incumbent`                  | 16.780 |      6.308 |              — |          4.271 | 2 completed |
| `template4_grid256_box_o128` | 13.162 |      6.291 |          0.156 |          4.518 | 2 completed |

### Carryover: a=1, RGB, minimum: zero jitter

`selected_carryover_zero_jitter_a1_q0_mn`; `cd=2, cj=0, g=f, fcp=inf, pd=2`; layout `random`; seed 9001; 2 repetition(s).

| Candidate        |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`       | 11.642 |      5.990 |          0.164 |          3.991 | 2 completed |
| `incumbent`      | 29.983 |      3.835 |              — |          3.861 | 2 completed |
| `adaptive128_32` | 30.773 |      3.923 |              — |          3.861 | 2 completed |

### Carryover: a=1, RGB, maximum: zero jitter

`selected_carryover_zero_jitter_a1_q0_mx`; `cd=2, cj=0, g=f, fcp=inf, pd=2`; layout `random`; seed 9001; 2 repetition(s).

| Candidate        |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`       | 11.866 |      6.031 |          0.159 |          3.991 | 2 completed |
| `incumbent`      | 32.204 |      3.957 |              — |          3.861 | 2 completed |
| `adaptive128_32` | 30.547 |      3.945 |              — |          3.861 | 2 completed |

### Carryover: a=1, Oklab, mean: zero jitter

`selected_carryover_zero_jitter_a1_q1_a`; `cd=2, cj=0, g=f, fcp=inf, pd=2`; layout `random`; seed 9001; 2 repetition(s).

| Candidate        |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`       |  9.985 |      5.910 |          0.157 |          4.369 | 2 completed |
| `incumbent`      | 11.871 |      5.965 |              — |          4.352 | 2 completed |
| `adaptive256_32` | 27.621 |      3.853 |              — |          4.397 | 2 completed |

### Carryover: a=1, Oklab, minimum: zero jitter

`selected_carryover_zero_jitter_a1_q1_mn`; `cd=2, cj=0, g=f, fcp=inf, pd=2`; layout `random`; seed 9001; 2 repetition(s).

| Candidate        |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`       | 18.775 |      6.136 |          0.158 |          4.864 | 2 completed |
| `incumbent`      | 32.850 |      3.928 |              — |          4.397 | 2 completed |
| `adaptive256_32` | 33.561 |      3.942 |              — |          4.397 | 2 completed |

### Carryover: a=1, Oklab, maximum: neighborhood starts

`selected_carryover_allrgb_strategy_carryover_neighborhood_starts_a1_q1`; `cd=2, cj=1e-09, g=e, fcp=inf, pd=2`; layout `two_rings`; seed 9001; 2 repetition(s).

| Candidate        |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`       | 25.888 |      6.153 |          0.162 |          5.743 | 2 completed |
| `incumbent`      | 28.160 |      6.187 |              — |          5.849 | 2 completed |
| `adaptive256_32` | 41.469 |      4.065 |              — |          5.165 | 2 completed |

### Carryover: a=1, Oklab, maximum: zero jitter

`selected_carryover_zero_jitter_a1_q1_mx`; `cd=2, cj=0, g=f, fcp=inf, pd=2`; layout `random`; seed 9001; 2 repetition(s).

| Candidate        |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`       | 13.239 |      6.011 |          0.157 |          4.746 | 2 completed |
| `incumbent`      | 30.612 |      3.941 |              — |          4.397 | 2 completed |
| `adaptive256_32` | 30.548 |      3.942 |              — |          4.397 | 2 completed |

### Carryover: a=2, RGB: zero jitter cd1

`selected_carryover_allrgb_strategy_carryover_cd1_a2_q0`; `cd=1, cj=0, g=f, fcp=inf, pd=2`; layout `random`; seed 9001; 2 repetition(s).

| Candidate     |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`    | 18.878 |      2.421 |              — |          4.971 | 2 completed |
| `incumbent`   | 75.027 |      2.779 |              — |          5.493 | 2 completed |
| `grid128_box` | 32.054 |      2.522 |              — |          5.026 | 2 completed |

### Carryover: a=2, RGB: zero jitter cdinf

`selected_carryover_allrgb_strategy_carryover_cdinf_a2_q0`; `cd=inf, cj=0, g=f, fcp=inf, pd=2`; layout `random`; seed 9001; 2 repetition(s).

| Candidate     |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`    | 23.100 |      2.557 |              — |          4.708 | 2 completed |
| `incumbent`   | 99.880 |      2.918 |              — |          5.477 | 2 completed |
| `grid128_box` | 37.420 |      2.613 |              — |          5.044 | 2 completed |

### Carryover: a=2, RGB: jitter0

`selected_carryover_allrgb_strategy_carryover_jitter0_a2_q0`; `cd=2, cj=0, g=f, fcp=inf, pd=2`; layout `random`; seed 9001; 2 repetition(s).

| Candidate     |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`    | 34.595 |      2.397 |              — |          4.079 | 2 completed |
| `incumbent`   | 60.177 |      6.812 |              — |          4.811 | 2 completed |
| `grid128_box` | 56.751 |      2.527 |              — |          4.218 | 2 completed |

## Final edge cases

[Input and candidate manifest](results/allrgb_strategy_selected_edges_cases.json): 50 of 50 attempts finished; outcomes: {"completed": 50}.

### Edge: a=0, RGB: digital rotated camouflage

`selected_edges_digital_rotated_camouflage`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 104729; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  8.063 |      6.496 |          0.165 |          4.625 | 2 completed |
| `incumbent`                  | 14.513 |      6.352 |              — |          4.611 | 2 completed |
| `template4_grid128_box_o128` | 14.141 |      6.397 |          0.158 |          4.635 | 2 completed |

### Edge: a=0, Oklab: checker127

`selected_edges_checker127`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 104729; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  9.007 |      6.230 |          0.158 |          5.062 | 2 completed |
| `incumbent`                  | 10.210 |      6.252 |              — |          5.103 | 2 completed |
| `template4_grid256_box_o128` |  9.160 |      6.257 |          0.157 |          5.127 | 2 completed |

### Edge: a=0, Oklab: checker257

`selected_edges_checker257`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 104729; 2 repetition(s).

| Candidate                    |   Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | ----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 8.537 |      6.220 |          0.161 |          5.016 | 2 completed |
| `incumbent`                  | 9.760 |      6.247 |              — |          5.055 | 2 completed |
| `template4_grid256_box_o128` | 8.920 |      6.253 |          0.157 |          5.078 | 2 completed |

### Edge: a=0, Oklab: checker61 repeat

`selected_edges_checker61_repeat`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 7919; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   |  9.166 |      6.520 |          0.165 |          4.968 | 2 completed |
| `incumbent`                  | 10.163 |      6.348 |              — |          5.006 | 2 completed |
| `phase4_grid128_box_guard`   | 14.656 |      6.570 |          0.166 |          5.092 | 2 completed |
| `template4_grid256_box_o128` |  8.942 |      6.547 |          0.164 |          5.032 | 2 completed |

### Edge: a=1, RGB, maximum: hollow93 rgb max

`selected_edges_hollow93_rgb_max`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 104729; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 70.459 |      6.059 |          0.158 |          4.420 | 2 completed |
| `incumbent`                  | 73.553 |      6.142 |              — |          4.411 | 2 completed |
| `template4_grid128_box_o128` | 67.642 |      6.132 |          0.161 |          4.432 | 2 completed |

### Edge: a=1, Oklab, mean: late91 projection

`selected_edges_late91_projection`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 104729; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 10.010 |      6.165 |          0.164 |          4.377 | 2 completed |
| `incumbent`                  | 12.198 |      6.146 |              — |          4.353 | 2 completed |
| `template4_grid256_box_o128` | 15.038 |      5.942 |          0.156 |          4.422 | 2 completed |

### Edge: a=1, Oklab, minimum: hollow97 oklab min

`selected_edges_hollow97_oklab_min`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 104729; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 71.381 |      6.068 |          0.162 |          4.457 | 2 completed |
| `incumbent`                  | 70.566 |      5.971 |              — |          5.001 | 2 completed |
| `template4_grid256_box_o128` | 67.877 |      6.071 |          0.158 |          5.088 | 2 completed |

### Edge: a=1, Oklab, maximum: complement half

`selected_edges_complement_half`; `cd=2, cj=1e-09, g=f, fcp=inf, pd=2`; layout `random`; seed 104729; 2 repetition(s).

| Candidate                    |    Hot | First call | Template setup | Peak RSS (GiB) | Outcomes    |
| ---------------------------- | -----: | ---------: | -------------: | -------------: | ----------- |
| `proposed`                   | 28.645 |      6.072 |          0.163 |          5.722 | 2 completed |
| `incumbent`                  | 33.456 |      5.947 |              — |          5.179 | 2 completed |
| `template4_grid256_box_o128` | 25.932 |      5.942 |          0.156 |          5.207 | 2 completed |
