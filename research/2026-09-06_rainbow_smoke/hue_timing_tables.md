# Hue-band and octree timing tables

Part of the [hue-band and octree study](hue_bands_and_octrees.md). All values are seconds for construction plus complete growth after JIT warmup. Bold identifies the fastest displayed candidate in that row; a dash means unmeasured or ineligible. Different tables can contain different candidates. These are deliberately chosen workloads, not estimates of user-order frequencies.

## 512×512

[Raw records](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/hue_screen_512.jsonl"). Repetitions per candidate: 1. Values are medians; with one repetition they are individual observations. When counts differ, a dagger marks a single observation. Named aliases remain visible here; aggregate analyses merge identical inputs.

### 512×512: a=0, q=0

| Order                                                       | baseline | tight | balanced |   lattice | grid16 |    grid32 | grid64 | grid128 | grid256 | octree64 | heap64 |
| ----------------------------------------------------------- | -------: | ----: | -------: | --------: | -----: | --------: | -----: | ------: | ------: | -------: | -----: |
| center away                                                 |    0.324 | 0.359 |    0.372 | **0.082** |  0.154 |     0.113 |  0.105 |   0.199 |       — |    0.263 |  0.367 |
| corner0 away                                                |    0.279 | 0.312 |    0.291 | **0.052** |  0.128 |     0.096 |  0.091 |   0.157 |       — |    0.226 |  0.329 |
| corner7 toward                                              |    0.322 | 0.338 |    0.288 | **0.058** |  0.138 |     0.105 |  0.099 |   0.166 |       — |    0.244 |  0.374 |
| corners nearest away binary                                 |    0.360 | 0.376 |    0.368 | **0.063** |  0.165 |     0.120 |  0.111 |   0.194 |   1.154 |    0.283 |  0.395 |
| corners nearest toward opposites                            |    0.323 | 0.355 |    0.344 | **0.061** |  0.145 |     0.111 |  0.109 |   0.208 |       — |    0.268 |  0.382 |
| corners rankings away binary                                |    0.350 | 0.375 |    0.353 | **0.061** |  0.180 |     0.120 |  0.112 |   0.189 |       — |    0.288 |  0.394 |
| corners rankings toward binary                              |    0.315 | 0.333 |    0.354 | **0.058** |  0.147 |     0.112 |  0.099 |   0.178 |   1.086 |    0.289 |  0.392 |
| hsv B16 population ascending interleave; both shuffled      |    0.334 | 0.359 |    0.561 |     0.159 |  0.128 | **0.121** |  0.258 |   1.119 |       — |    0.333 |  0.474 |
| hsv B32 population ascending interleave; ordered            |    0.328 | 0.348 |    0.504 |     0.115 |  0.127 | **0.107** |  0.203 |   0.841 |       — |    0.311 |  0.432 |
| hsv B32 population descending interleave; bands shuffled    |    0.330 | 0.354 |    0.543 | **0.102** |  0.131 |     0.125 |  0.182 |   0.757 |       — |    0.331 |  0.417 |
| hsv B3 angle ascending interleave; ordered                  |    0.346 | 0.388 |    0.313 | **0.063** |  0.201 |     0.118 |  0.113 |   0.227 |       — |    0.336 |  0.400 |
| hsv B8 angle descending interleave; both shuffled           |    0.339 | 0.352 |    0.682 |     0.120 |  0.128 | **0.116** |  0.226 |   1.071 |       — |    0.357 |  0.494 |
| hsv B8 population ascending interleave; ordered             |    0.348 | 0.342 |    0.377 | **0.087** |  0.125 |     0.101 |  0.135 |   0.410 |   2.391 |    0.269 |  0.378 |
| hsv B8 population ascending interleave; bands shuffled      |    0.337 | 0.359 |    0.410 | **0.080** |  0.126 |     0.105 |  0.136 |   0.389 |       — |    0.268 |  0.362 |
| hsv B8 population ascending interleave; contents shuffled   |    0.345 | 0.355 |    0.542 |     0.133 |  0.129 | **0.118** |  0.240 |   1.048 |       — |    0.348 |  0.474 |
| hsv hue                                                     |    0.468 | 0.470 |    0.291 | **0.108** |  0.220 |     0.147 |  0.151 |   0.240 |   0.847 |    0.258 |  0.396 |
| hsv stride8 ascending                                       |    0.417 | 0.436 |    0.360 | **0.068** |  0.144 |     0.113 |  0.137 |   0.262 |       — |    0.296 |  0.429 |
| interior toward                                             |    0.334 | 0.370 |    0.310 | **0.058** |  0.136 |     0.104 |  0.102 |   0.192 |       — |    0.247 |  0.356 |
| oklab B12 angle descending interleave; bands shuffled       |    0.330 | 0.364 |    0.376 | **0.066** |  0.124 |     0.094 |  0.115 |   0.310 |       — |    0.280 |  0.341 |
| oklab B16 population descending concat; bands shuffled      |    0.400 | 0.382 |    0.264 | **0.068** |  0.121 |     0.100 |  0.110 |   0.249 |       — |    0.231 |  0.313 |
| oklab B32 population ascending interleave; ordered          |    0.322 | 0.382 |    0.507 |     0.118 |  0.128 | **0.108** |  0.205 |   0.834 |       — |    0.304 |  0.419 |
| oklab B3 angle ascending interleave; ordered                |    0.381 | 0.405 |    0.316 | **0.071** |  0.154 |     0.117 |  0.123 |   0.252 |       — |    0.260 |  0.355 |
| oklab B8 angle descending interleave; both shuffled         |    0.342 | 0.376 |    0.558 | **0.100** |  0.134 |     0.113 |  0.198 |   0.898 |   6.343 |    0.327 |  0.472 |
| oklab B8 population ascending interleave; ordered           |    0.319 | 0.340 |    0.376 | **0.078** |  0.121 |     0.099 |  0.133 |   0.387 |       — |    0.257 |  0.336 |
| oklab B8 population ascending interleave; bands shuffled    |    0.321 | 0.339 |    0.375 | **0.075** |  0.130 |     0.104 |  0.128 |   0.392 |       — |    0.259 |  0.337 |
| oklab B8 population ascending interleave; contents shuffled |    0.333 | 0.411 |    0.587 |     0.127 |  0.133 | **0.122** |  0.239 |   1.084 |       — |    0.331 |  0.471 |
| oklab hue                                                   |    0.509 | 0.457 |    0.284 | **0.116** |  0.192 |     0.150 |  0.173 |   0.294 |   0.915 |    0.257 |  0.376 |
| oklab stride8 ascending                                     |    0.385 | 0.408 |    0.339 | **0.067** |  0.142 |     0.108 |  0.121 |   0.260 |       — |    0.308 |  0.411 |
| shuffle                                                     |    0.338 | 0.360 |    0.600 |     0.155 |  0.151 | **0.121** |  0.232 |   1.074 |   7.004 |    0.342 |  0.518 |

### 512×512: a=0, q=1

| Order                                                       | baseline | tight | balanced | grid32 |    grid64 |   grid128 | grid256 | octree64 | heap64 |
| ----------------------------------------------------------- | -------: | ----: | -------: | -----: | --------: | --------: | ------: | -------: | -----: |
| center away                                                 |    0.303 | 0.326 |    0.448 |  0.144 |     0.120 | **0.092** |       — |    0.211 |  0.266 |
| corner0 away                                                |    0.289 | 0.310 |    0.282 |  0.139 |     0.102 | **0.096** |       — |    0.189 |  0.232 |
| corner2 toward                                              |    0.334 | 0.327 |    0.300 |  0.146 |     0.109 | **0.091** |       — |    0.208 |  0.256 |
| corner7 toward                                              |    0.304 | 0.324 |    0.322 |  0.136 |     0.102 | **0.088** |       — |    0.210 |  0.298 |
| corners concat away binary                                  |    0.383 | 0.365 |    0.260 |  0.117 |     0.091 | **0.082** |       — |    0.172 |  0.218 |
| corners nearest away binary                                 |    0.318 | 0.331 |    0.361 |  0.148 |     0.125 | **0.091** |   0.166 |    0.215 |  0.276 |
| corners nearest toward opposites                            |    0.304 | 0.340 |    0.348 |  0.137 |     0.105 | **0.094** |       — |    0.210 |  0.285 |
| corners rankings away binary                                |    0.313 | 0.359 |    0.353 |  0.145 |     0.111 | **0.092** |       — |    0.214 |  0.274 |
| corners rankings toward binary                              |    0.314 | 0.336 |    0.367 |  0.150 |     0.110 | **0.096** |   0.255 |    0.246 |  0.295 |
| hsv B12 angle ascending interleave; bands shuffled          |    0.334 | 0.359 |    0.457 |  0.136 | **0.101** |     0.120 |       — |    0.269 |  0.421 |
| hsv B32 population ascending interleave; ordered            |    0.368 | 0.430 |    0.543 |  0.162 | **0.125** |     0.166 |       — |    0.309 |  0.383 |
| hsv B3 angle ascending interleave; ordered                  |    0.370 | 0.362 |    0.307 |  0.151 |     0.109 | **0.098** |       — |    0.208 |  0.272 |
| hsv B6 population descending interleave; contents shuffled  |    0.353 | 0.411 |    0.553 |  0.158 | **0.155** |     0.199 |       — |    0.340 |  0.497 |
| hsv B8 angle descending interleave; both shuffled           |    0.368 | 0.365 |    0.674 |  0.152 | **0.112** |     0.185 |       — |    0.303 |  0.418 |
| hsv B8 population ascending interleave; ordered             |    0.327 | 0.345 |    0.420 |  0.137 | **0.105** |     0.120 |   0.391 |    0.240 |  0.306 |
| hsv B8 population ascending interleave; bands shuffled      |    0.347 | 0.347 |    0.386 |  0.144 | **0.106** |     0.119 |       — |    0.265 |  0.305 |
| hsv B8 population ascending interleave; contents shuffled   |    0.343 | 0.361 |    0.653 |  0.171 | **0.111** |     0.159 |       — |    0.317 |  0.442 |
| hsv hue                                                     |    0.361 | 0.381 |    0.257 |  0.150 |     0.105 | **0.094** |   0.151 |    0.182 |  0.223 |
| hsv stride8 ascending                                       |    0.385 | 0.402 |    0.368 |  0.158 |     0.112 | **0.103** |       — |    0.264 |  0.339 |
| interior toward                                             |    0.298 | 0.323 |    0.313 |  0.141 |     0.104 | **0.092** |       — |    0.202 |  0.279 |
| oklab B16 population descending interleave; both shuffled   |    0.360 | 0.362 |    0.532 |  0.150 | **0.109** |     0.160 |       — |    0.300 |  0.424 |
| oklab B32 angle descending interleave; ordered              |    0.336 | 0.361 |    0.474 |  0.169 | **0.100** |     0.113 |       — |    0.263 |  0.341 |
| oklab B32 population ascending interleave; ordered          |    0.334 | 0.359 |    0.480 |  0.168 | **0.104** |     0.142 |       — |    0.276 |  0.362 |
| oklab B32 population descending interleave; ordered         |    0.353 | 0.353 |    0.464 |  0.147 | **0.100** |     0.141 |       — |    0.294 |  0.366 |
| oklab B3 angle ascending interleave; ordered                |    0.368 | 0.376 |    0.307 |  0.161 | **0.117** |     0.128 |       — |    0.198 |  0.241 |
| oklab B6 angle ascending interleave; both shuffled          |    0.347 | 0.372 |    0.548 |  0.174 | **0.108** |     0.141 |       — |    0.302 |  0.436 |
| oklab B8 angle descending interleave; ordered               |    0.339 | 0.349 |    0.354 |  0.135 |     0.102 | **0.100** |       — |    0.221 |  0.291 |
| oklab B8 angle descending interleave; both shuffled         |    0.360 | 0.368 |    0.560 |  0.156 | **0.107** |     0.134 |   0.567 |    0.307 |  0.452 |
| oklab B8 population ascending interleave; ordered           |    0.321 | 0.367 |    0.358 |  0.131 | **0.101** |     0.118 |       — |    0.220 |  0.299 |
| oklab B8 population ascending interleave; bands shuffled    |    0.337 | 0.394 |    0.374 |  0.140 | **0.112** |     0.114 |       — |    0.230 |  0.298 |
| oklab B8 population ascending interleave; contents shuffled |    0.367 | 0.369 |    0.567 |  0.148 | **0.109** |     0.160 |       — |    0.304 |  0.429 |
| oklab hue                                                   |    0.396 | 0.369 |    0.267 |  0.155 |     0.105 | **0.096** |   0.177 |    0.177 |  0.213 |
| oklab stride8 ascending                                     |    0.385 | 0.408 |    0.363 |  0.171 |     0.114 | **0.104** |       — |    0.257 |  0.323 |
| shuffle                                                     |    0.342 | 0.383 |    0.557 |  0.154 | **0.111** |     0.155 |   0.776 |    0.312 |  0.452 |

### 512×512: a=1, q=0, nra=a

| Order                                                       | tight |    grid16 |    grid32 | grid64 | grid128 | grid256 |  octree64 | heap64 |
| ----------------------------------------------------------- | ----: | --------: | --------: | -----: | ------: | ------: | --------: | -----: |
| corners nearest away binary                                 | 0.677 | **0.307** |     0.376 |  0.653 |   0.951 |   2.709 |     0.367 |  0.535 |
| corners rankings toward binary                              | 0.612 | **0.212** |     0.214 |  0.233 |   0.311 |   1.159 |     0.327 |  0.478 |
| hsv B32 population descending interleave; bands shuffled    | 0.537 |     0.173 | **0.145** |  0.216 |   0.862 |       — |     0.337 |  0.483 |
| hsv B8 angle descending interleave; both shuffled           | 0.504 |     0.164 | **0.133** |  0.232 |   1.049 |       — |     0.349 |  0.522 |
| hsv B8 population ascending interleave; ordered             | 0.544 |     0.201 | **0.176** |  0.238 |   0.693 |   2.794 |     0.315 |  0.423 |
| hsv B8 population ascending interleave; bands shuffled      | 0.547 |     0.194 | **0.167** |  0.234 |   0.609 |       — |     0.310 |  0.414 |
| hsv B8 population ascending interleave; contents shuffled   | 0.504 |     0.165 | **0.133** |  0.238 |   1.069 |       — |     0.353 |  0.520 |
| hsv hue                                                     | 0.775 |     0.661 |     1.415 |  2.290 |   2.909 |   4.164 | **0.380** |  0.685 |
| oklab B32 population ascending interleave; both shuffled    | 0.497 |     0.162 | **0.132** |  0.236 |   1.069 |       — |     0.348 |  0.503 |
| oklab B3 angle ascending concat; bands shuffled             | 0.708 |     0.501 |     0.948 |  1.355 |   1.683 |       — | **0.342** |  0.586 |
| oklab B4 population ascending concat; contents shuffled     | 0.574 | **0.209** |     0.221 |  0.301 |   0.689 |       — |     0.330 |  0.492 |
| oklab B6 angle descending concat; bands shuffled            | 0.724 |     0.478 |     0.957 |  1.321 |   1.589 |       — | **0.337** |  0.557 |
| oklab B8 angle descending concat; contents shuffled         | 0.587 | **0.241** |     0.272 |  0.345 |   0.666 |       — |     0.328 |  0.493 |
| oklab B8 angle descending interleave; both shuffled         | 0.511 |     0.175 | **0.153** |  0.249 |   0.857 |   6.317 |     0.352 |  0.506 |
| oklab B8 population ascending interleave; ordered           | 0.586 |     0.225 | **0.176** |  0.244 |   0.838 |       — |     0.325 |  0.464 |
| oklab B8 population ascending interleave; bands shuffled    | 0.628 |     0.210 | **0.182** |  0.254 |   0.790 |       — |     0.319 |  0.433 |
| oklab B8 population ascending interleave; contents shuffled | 0.500 |     0.163 | **0.159** |  0.238 |   1.005 |       — |     0.350 |  0.526 |
| oklab hue                                                   | 0.770 |     0.519 |     1.069 |  1.777 |   2.218 |   3.752 | **0.345** |  0.575 |
| shuffle                                                     | 0.504 |     0.170 | **0.135** |  0.238 |   1.033 |   6.695 |     0.347 |  0.507 |

### 512×512: a=1, q=1, nra=a

| Order                                                       | tight | grid32 |    grid64 | grid128 | grid256 |  octree64 | heap64 |
| ----------------------------------------------------------- | ----: | -----: | --------: | ------: | ------: | --------: | -----: |
| corner6 away                                                | 0.600 |  0.560 |     0.703 |   0.754 |       — | **0.244** |  0.331 |
| corners nearest away binary                                 | 0.708 |  0.416 |     0.431 |   0.717 |   1.281 | **0.304** |  0.424 |
| corners rankings toward binary                              | 0.544 |  0.265 | **0.223** |   0.249 |   0.422 |     0.285 |  0.350 |
| hsv B32 population descending interleave; contents shuffled | 0.505 |  0.191 | **0.135** |   0.191 |       — |     0.319 |  0.438 |
| hsv B8 angle descending interleave; both shuffled           | 0.532 |  0.189 | **0.129** |   0.164 |       — |     0.344 |  0.510 |
| hsv B8 population ascending interleave; ordered             | 0.579 |  0.257 | **0.187** |   0.239 |   0.645 |     0.318 |  0.365 |
| hsv B8 population ascending interleave; bands shuffled      | 0.581 |  0.254 | **0.182** |   0.208 |       — |     0.309 |  0.364 |
| hsv B8 population ascending interleave; contents shuffled   | 0.513 |  0.192 | **0.128** |   0.165 |       — |     0.330 |  0.465 |
| hsv hue                                                     | 0.678 |  0.509 |     0.723 |   1.366 |   1.968 | **0.270** |  0.411 |
| oklab B16 population ascending concat; contents shuffled    | 0.626 |  0.353 |     0.367 |   0.486 |       — | **0.284** |  0.393 |
| oklab B32 population ascending interleave; both shuffled    | 0.504 |  0.193 | **0.128** |   0.156 |       — |     0.319 |  0.437 |
| oklab B32 population descending interleave; ordered         | 0.548 |  0.215 | **0.141** |   0.160 |       — |     0.334 |  0.414 |
| oklab B4 population ascending concat; bands shuffled        | 0.706 |  0.676 |     1.066 |   1.554 |       — | **0.247** |  0.382 |
| oklab B8 angle descending interleave; both shuffled         | 0.523 |  0.227 | **0.156** |   0.186 |   0.660 |     0.324 |  0.449 |
| oklab B8 population ascending interleave; ordered           | 0.616 |  0.311 | **0.252** |   0.271 |       — |     0.283 |  0.383 |
| oklab B8 population ascending interleave; bands shuffled    | 0.651 |  0.331 | **0.242** |   0.284 |       — |     0.289 |  0.367 |
| oklab B8 population ascending interleave; contents shuffled | 0.510 |  0.203 | **0.126** |   0.159 |       — |     0.314 |  0.461 |
| oklab B8 population descending interleave; both shuffled    | 0.505 |  0.214 | **0.129** |   0.163 |       — |     0.316 |  0.436 |
| oklab hue                                                   | 0.726 |  0.609 |     0.894 |   1.693 |   2.524 | **0.253** |  0.379 |
| oklab stride12 descending                                   | 0.565 |  0.210 | **0.178** |   0.199 |       — |     0.304 |  0.397 |
| shuffle                                                     | 0.510 |  0.189 | **0.129** |   0.160 |   0.716 |     0.325 |  0.444 |

### 512×512: a=1, q=0, nra=mn

| Order                                                       | tight |   lattice |    grid16 |    grid32 | grid64 | grid128 | grid256 |  octree64 | heap64 |
| ----------------------------------------------------------- | ----: | --------: | --------: | --------: | -----: | ------: | ------: | --------: | -----: |
| corner0 toward                                              | 0.568 | **0.128** |     0.261 |     0.208 |  0.210 |   0.285 |       — |     0.336 |  0.494 |
| corner7 away                                                | 0.540 | **0.118** |     0.317 |     0.192 |  0.183 |   0.297 |       — |     0.341 |  0.445 |
| corner7 toward                                              | 1.210 |     4.500 |     2.077 |     3.407 |  4.920 |   6.006 |       — | **0.866** |  2.202 |
| corners concat toward binary                                | 0.698 |     1.056 |     0.725 |     0.949 |  1.168 |   1.391 |       — | **0.379** |  0.792 |
| corners nearest away binary                                 | 0.768 |     0.952 |     0.545 |     0.739 |  1.094 |   1.544 |   3.620 | **0.476** |  0.874 |
| corners rankings toward binary                              | 0.766 |     1.019 |     0.640 |     0.900 |  1.136 |   1.482 |   3.674 | **0.537** |  1.042 |
| hsv B16 population descending interleave; ordered           | 0.584 | **0.154** |     0.206 |     0.175 |  0.235 |   0.711 |       — |     0.346 |  0.463 |
| hsv B8 angle descending interleave; both shuffled           | 0.549 |     0.178 |     0.199 | **0.167** |  0.290 |   1.240 |       — |     0.384 |  0.526 |
| hsv B8 population ascending interleave; ordered             | 0.574 | **0.240** |     0.279 |     0.253 |  0.320 |   0.785 |   3.163 |     0.351 |  0.474 |
| hsv B8 population ascending interleave; bands shuffled      | 0.577 | **0.233** |     0.246 |     0.237 |  0.320 |   0.694 |       — |     0.342 |  0.466 |
| hsv B8 population ascending interleave; contents shuffled   | 0.554 | **0.154** |     0.198 |     0.166 |  0.260 |   0.971 |       — |     0.383 |  0.546 |
| hsv hue                                                     | 0.759 |     1.556 |     0.837 |     1.383 |  1.682 |   1.970 |   3.262 | **0.466** |  1.011 |
| oklab B32 population ascending interleave; both shuffled    | 0.547 | **0.161** |     0.198 |     0.165 |  0.265 |   1.068 |       — |     0.402 |  0.530 |
| oklab B8 angle descending interleave; both shuffled         | 0.563 | **0.198** |     0.237 |     0.224 |  0.319 |   0.933 |   6.143 |     0.385 |  0.557 |
| oklab B8 population ascending concat; contents shuffled     | 0.619 |     0.356 | **0.338** |     0.374 |  0.440 |   0.812 |       — |     0.359 |  0.581 |
| oklab B8 population ascending interleave; ordered           | 0.589 | **0.216** |     0.242 |     0.234 |  0.308 |   0.680 |       — |     0.334 |  0.439 |
| oklab B8 population ascending interleave; bands shuffled    | 0.581 | **0.240** |     0.254 |     0.267 |  0.332 |   0.846 |       — |     0.339 |  0.456 |
| oklab B8 population ascending interleave; contents shuffled | 0.531 | **0.154** |     0.207 |     0.159 |  0.325 |   1.158 |       — |     0.402 |  0.527 |
| oklab hue                                                   | 0.745 |     1.608 |     0.955 |     1.424 |  1.720 |   2.003 |   3.532 | **0.484** |  1.056 |
| shuffle                                                     | 0.549 |     0.217 |     0.204 | **0.172** |  0.275 |   1.148 |   7.414 |     0.421 |  0.587 |

### 512×512: a=1, q=1, nra=mn

| Order                                                       | tight | grid32 |    grid64 | grid128 | grid256 |  octree64 | heap64 |
| ----------------------------------------------------------- | ----: | -----: | --------: | ------: | ------: | --------: | -----: |
| corner1 away                                                | 1.395 |  2.467 |     3.017 |   4.544 |       — | **0.544** |  1.166 |
| corner3 toward                                              | 0.667 |  0.607 |     0.681 |   0.700 |       — | **0.342** |  0.546 |
| corners concat away binary                                  | 0.940 |  1.300 |     1.677 |   2.680 |       — | **0.378** |  0.745 |
| corners nearest away binary                                 | 0.779 |  0.637 |     0.675 |   1.004 |   1.976 | **0.414** |  0.581 |
| corners rankings toward binary                              | 0.807 |  0.610 |     0.650 |   1.073 |   1.633 | **0.397** |  0.629 |
| hsv B32 population descending interleave; both shuffled     | 0.707 |  0.320 | **0.244** |   0.340 |       — |     0.402 |  0.548 |
| hsv B3 population descending interleave; ordered            | 0.810 |  0.511 |     0.536 |   0.910 |       — | **0.342** |  0.493 |
| hsv B8 angle descending interleave; both shuffled           | 0.675 |  0.323 | **0.263** |   0.343 |       — |     0.416 |  0.547 |
| hsv B8 population ascending interleave; ordered             | 0.836 |  0.505 |     0.405 |   0.487 |   1.269 | **0.383** |  0.541 |
| hsv B8 population ascending interleave; bands shuffled      | 0.861 |  0.460 |     0.411 |   0.486 |       — | **0.384** |  0.548 |
| hsv B8 population ascending interleave; contents shuffled   | 0.676 |  0.367 | **0.298** |   0.470 |       — |     0.448 |  0.632 |
| hsv hue                                                     | 0.840 |  0.841 |     1.064 |   1.767 |   2.475 | **0.407** |  0.785 |
| oklab B8 angle descending interleave; both shuffled         | 0.688 |  0.389 | **0.350** |   0.397 |   1.162 |     0.416 |  0.585 |
| oklab B8 population ascending interleave; ordered           | 0.824 |  0.563 |     0.411 |   0.599 |       — | **0.368** |  0.505 |
| oklab B8 population ascending interleave; bands shuffled    | 0.775 |  0.484 |     0.403 |   0.568 |       — | **0.353** |  0.536 |
| oklab B8 population ascending interleave; contents shuffled | 0.632 |  0.339 | **0.259** |   0.319 |       — |     0.399 |  0.538 |
| oklab hue                                                   | 0.787 |  0.720 |     0.882 |   1.375 |   2.656 | **0.332** |  0.569 |
| oklab stride32 ascending                                    | 0.566 |  0.304 | **0.285** |   0.353 |       — |     0.355 |  0.489 |
| shuffle                                                     | 0.647 |  0.300 | **0.250** |   0.328 |   1.241 |     0.392 |  0.556 |

### 512×512: a=2, q=0

| Order                                                       | balanced |   lattice | grid32 | grid64 | grid128 | grid256 | octree64 | heap64 |
| ----------------------------------------------------------- | -------: | --------: | -----: | -----: | ------: | ------: | -------: | -----: |
| center away                                                 |    0.603 | **0.275** |  0.440 |  0.344 |   0.404 |       — |    0.562 |  0.716 |
| corner0 away                                                |    0.499 | **0.261** |  0.376 |  0.310 |   0.351 |       — |    0.499 |  0.671 |
| corner7 toward                                              |    0.493 | **0.263** |  0.371 |  0.322 |   0.345 |       — |    0.514 |  0.701 |
| corners nearest away binary                                 |    0.628 | **0.312** |  0.476 |  0.409 |   0.438 |   1.053 |    0.655 |  0.817 |
| corners nearest toward opposites                            |    0.618 | **0.280** |  0.431 |  0.344 |   0.407 |       — |    0.573 |  0.757 |
| corners rankings away binary                                |    0.623 | **0.318** |  0.470 |  0.382 |   0.470 |       — |    0.633 |  0.841 |
| corners rankings toward binary                              |    0.673 | **0.328** |  0.447 |  0.369 |   0.443 |   1.001 |    0.641 |  0.834 |
| hsv B16 population ascending interleave; ordered            |    0.787 | **0.333** |  0.455 |  0.381 |   0.496 |       — |    0.670 |  0.875 |
| hsv B16 population ascending interleave; bands shuffled     |    0.788 | **0.324** |  0.483 |  0.424 |   0.524 |       — |    0.668 |  0.919 |
| hsv B32 population ascending interleave; ordered            |    0.854 | **0.334** |  0.513 |  0.448 |   0.554 |       — |    0.727 |  0.945 |
| hsv B3 angle ascending interleave; ordered                  |    0.611 | **0.305** |  0.430 |  0.377 |   0.424 |       — |    0.594 |  0.801 |
| hsv B3 angle descending interleave; bands shuffled          |    0.528 | **0.260** |  0.363 |  0.305 |   0.385 |       — |    0.514 |  0.727 |
| hsv B8 angle descending interleave; both shuffled           |    0.955 | **0.373** |  0.561 |  0.463 |   0.609 |       — |    0.789 |  1.053 |
| hsv B8 population ascending interleave; ordered             |    0.704 | **0.305** |  0.437 |  0.370 |   0.457 |   1.151 |    0.639 |  0.864 |
| hsv B8 population ascending interleave; bands shuffled      |    0.734 | **0.313** |  0.447 |  0.377 |   0.478 |       — |    0.669 |  0.858 |
| hsv B8 population ascending interleave; contents shuffled   |    0.968 | **0.395** |  0.553 |  0.505 |   0.638 |       — |    0.787 |  1.070 |
| hsv hue                                                     |    0.556 | **0.311** |  0.435 |  0.372 |   0.436 |   0.793 |    0.574 |  0.736 |
| hsv stride8 ascending                                       |    0.618 | **0.330** |  0.515 |  0.442 |   0.456 |       — |    0.689 |  0.871 |
| interior toward                                             |    0.559 | **0.271** |  0.398 |  0.328 |   0.390 |       — |    0.552 |  0.781 |
| oklab B32 population ascending interleave; ordered          |    0.854 | **0.348** |  0.514 |  0.414 |   0.566 |       — |    0.713 |  0.941 |
| oklab B32 population ascending interleave; both shuffled    |    0.936 | **0.406** |  0.542 |  0.455 |   0.603 |       — |    0.785 |  1.150 |
| oklab B3 angle ascending interleave; ordered                |    0.620 | **0.319** |  0.426 |  0.413 |   0.459 |       — |    0.595 |  0.804 |
| oklab B8 angle descending interleave; both shuffled         |    0.912 | **0.388** |  0.558 |  0.474 |   0.617 |   1.576 |    0.777 |  1.030 |
| oklab B8 population ascending interleave; ordered           |    0.700 | **0.321** |  0.462 |  0.366 |   0.507 |       — |    0.638 |  0.832 |
| oklab B8 population ascending interleave; bands shuffled    |    0.670 | **0.316** |  0.459 |  0.371 |   0.496 |       — |    0.624 |  0.849 |
| oklab B8 population ascending interleave; contents shuffled |    0.943 | **0.358** |  0.552 |  0.471 |   0.639 |       — |    0.768 |  1.044 |
| oklab hue                                                   |    0.577 | **0.325** |  0.410 |  0.390 |   0.401 |   0.815 |    0.575 |  0.749 |
| oklab stride8 ascending                                     |    0.626 | **0.356** |  0.513 |  0.453 |   0.523 |       — |    0.726 |  0.952 |
| oklab stride8 descending                                    |    0.655 | **0.355** |  0.517 |  0.450 |   0.493 |       — |    0.716 |  0.920 |
| shuffle                                                     |    0.957 | **0.405** |  0.579 |  0.485 |   0.653 |   1.631 |    0.822 |  1.114 |

### 512×512: a=2, q=1

| Order                                                        | balanced | grid32 | grid64 |   grid128 |   grid256 | octree64 | heap64 |
| ------------------------------------------------------------ | -------: | -----: | -----: | --------: | --------: | -------: | -----: |
| center away                                                  |    0.661 |  1.612 |  0.589 | **0.384** |         — |    0.497 |  0.553 |
| corner0 away                                                 |    0.536 |  1.320 |  0.524 | **0.373** |         — |    0.468 |  0.522 |
| corner7 toward                                               |    0.598 |  1.642 |  0.603 | **0.377** |         — |    0.517 |  0.550 |
| corners nearest away binary                                  |    0.758 |  1.477 |  0.570 |     0.412 | **0.378** |    0.536 |  0.587 |
| corners nearest toward opposites                             |    0.610 |  1.929 |  0.619 | **0.424** |         — |    0.530 |  0.545 |
| corners rankings away binary                                 |    0.659 |  1.393 |  0.575 | **0.409** |         — |    0.541 |  0.583 |
| corners rankings toward binary                               |    0.631 |  1.539 |  0.583 |     0.396 | **0.371** |    0.530 |  0.577 |
| hsv B16 population ascending concat; bands shuffled          |    0.590 |  1.571 |  0.615 | **0.410** |         — |    0.563 |  0.537 |
| hsv B32 population ascending interleave; ordered             |    0.865 |  1.794 |  0.732 | **0.469** |         — |    0.677 |  0.757 |
| hsv B32 population descending interleave; ordered            |    0.841 |  1.766 |  0.731 | **0.465** |         — |    0.626 |  0.682 |
| hsv B3 angle ascending interleave; ordered                   |    0.630 |  1.431 |  0.589 | **0.424** |         — |    0.549 |  0.584 |
| hsv B8 angle descending interleave; contents shuffled        |    0.964 |  1.917 |  0.762 | **0.502** |         — |    0.678 |  0.753 |
| hsv B8 angle descending interleave; both shuffled            |    0.963 |  1.965 |  0.759 | **0.534** |         — |    0.678 |  0.773 |
| hsv B8 population ascending interleave; ordered              |    0.731 |  1.595 |  0.639 |     0.434 | **0.418** |    0.574 |  0.625 |
| hsv B8 population ascending interleave; bands shuffled       |    0.691 |  1.637 |  0.630 | **0.434** |         — |    0.578 |  0.624 |
| hsv B8 population ascending interleave; contents shuffled    |    0.990 |  1.999 |  0.782 | **0.490** |         — |    0.667 |  0.731 |
| hsv hue                                                      |    0.544 |  1.265 |  0.539 |     0.412 | **0.394** |    0.536 |  0.575 |
| hsv stride8 ascending                                        |    0.638 |  1.457 |  0.612 | **0.439** |         — |    0.587 |  0.628 |
| interior toward                                              |    0.585 |  1.360 |  0.557 | **0.381** |         — |    0.495 |  0.542 |
| oklab B32 population ascending interleave; ordered           |    0.869 |  1.657 |  0.695 | **0.464** |         — |    0.635 |  0.705 |
| oklab B3 angle ascending interleave; ordered                 |    0.620 |  1.369 |  0.574 | **0.429** |         — |    0.547 |  0.609 |
| oklab B4 population descending interleave; contents shuffled |    0.993 |  1.895 |  0.752 | **0.488** |         — |    0.671 |  0.736 |
| oklab B6 angle ascending concat; contents shuffled           |    0.680 |  1.475 |  0.642 | **0.464** |         — |    0.600 |  0.648 |
| oklab B6 population ascending concat; contents shuffled      |    0.653 |  1.544 |  0.616 | **0.460** |         — |    0.574 |  0.645 |
| oklab B8 angle descending interleave; both shuffled          |    0.981 |  1.891 |  0.819 | **0.491** |     0.517 |    0.673 |  0.744 |
| oklab B8 population ascending interleave; ordered            |    0.720 |  1.567 |  0.641 | **0.464** |         — |    0.598 |  0.645 |
| oklab B8 population ascending interleave; bands shuffled     |    0.701 |  1.531 |  0.654 | **0.442** |         — |    0.601 |  0.625 |
| oklab B8 population ascending interleave; contents shuffled  |    1.006 |  1.896 |  0.785 | **0.499** |         — |    0.700 |  0.775 |
| oklab hue                                                    |    0.574 |  1.300 |  0.573 |     0.422 | **0.406** |    0.541 |  0.556 |
| oklab stride8 ascending                                      |    0.669 |  1.489 |  0.635 | **0.464** |         — |    0.613 |  0.656 |
| oklab stride8 descending                                     |    0.593 |  1.342 |  0.547 | **0.410** |         — |    0.555 |  0.599 |
| shuffle                                                      |    0.960 |  2.011 |  0.796 |     0.538 | **0.537** |    0.702 |  0.778 |

### Octree resolution and traversal at 512×512

The following compares only the octree family. It does not identify the overall winner.

#### Octrees at 512×512: a=0, q=0

| Order                                                       |  octree32 |  octree64 | octree128 | octree256 | heap32 | heap64 | heap128 | heap256 |
| ----------------------------------------------------------- | --------: | --------: | --------: | --------: | -----: | -----: | ------: | ------: |
| corners rankings toward binary                              | **0.242** |     0.289 |     0.297 |         — |  0.307 |  0.392 |   0.473 |       — |
| oklab B8 population ascending interleave; contents shuffled | **0.300** |     0.331 |     0.379 |         — |  0.405 |  0.471 |   0.555 |       — |
| oklab hue                                                   | **0.227** |     0.257 |     0.278 |     0.314 |  0.285 |  0.376 |   0.455 |   0.518 |
| shuffle                                                     |     0.360 | **0.342** |     0.391 |     0.482 |  0.406 |  0.518 |   0.584 |   0.621 |

#### Octrees at 512×512: a=0, q=1

| Order                                                       |  octree32 | octree64 | octree128 | octree256 | heap32 | heap64 | heap128 | heap256 |
| ----------------------------------------------------------- | --------: | -------: | --------: | --------: | -----: | -----: | ------: | ------: |
| corners rankings toward binary                              | **0.199** |    0.246 |     0.249 |         — |  0.243 |  0.295 |   0.345 |       — |
| oklab B8 population ascending interleave; contents shuffled | **0.287** |    0.304 |     0.336 |         — |  0.331 |  0.429 |   0.553 |       — |
| oklab hue                                                   | **0.161** |    0.177 |     0.193 |     0.215 |  0.178 |  0.213 |   0.271 |   0.293 |
| shuffle                                                     | **0.275** |    0.312 |     0.332 |     0.392 |  0.334 |  0.452 |   0.493 |   0.552 |

#### Octrees at 512×512: a=1, q=0, nra=a

| Order                                                       |  octree32 | octree64 | octree128 | octree256 | heap32 | heap64 | heap128 | heap256 |
| ----------------------------------------------------------- | --------: | -------: | --------: | --------: | -----: | -----: | ------: | ------: |
| corners rankings toward binary                              | **0.303** |    0.327 |     0.358 |         — |  0.373 |  0.478 |   0.525 |       — |
| oklab B8 population ascending interleave; contents shuffled | **0.310** |    0.350 |     0.394 |         — |  0.442 |  0.526 |   0.568 |       — |
| oklab hue                                                   | **0.301** |    0.345 |     0.371 |     0.409 |  0.478 |  0.575 |   0.669 |   0.731 |
| shuffle                                                     | **0.312** |    0.347 |     0.391 |     0.431 |  0.424 |  0.507 |   0.567 |   0.625 |

#### Octrees at 512×512: a=1, q=1, nra=a

| Order                                                       |  octree32 | octree64 | octree128 | octree256 | heap32 | heap64 | heap128 | heap256 |
| ----------------------------------------------------------- | --------: | -------: | --------: | --------: | -----: | -----: | ------: | ------: |
| corners rankings toward binary                              | **0.241** |    0.285 |     0.318 |         — |  0.274 |  0.350 |   0.424 |       — |
| oklab B8 population ascending interleave; contents shuffled | **0.275** |    0.314 |     0.349 |         — |  0.369 |  0.461 |   0.519 |       — |
| oklab hue                                                   | **0.247** |    0.253 |     0.279 |     0.310 |  0.317 |  0.379 |   0.462 |   0.530 |
| shuffle                                                     | **0.301** |    0.325 |     0.359 |     0.402 |  0.347 |  0.444 |   0.532 |   0.618 |

#### Octrees at 512×512: a=1, q=0, nra=mn

| Order                                                       |  octree32 |  octree64 | octree128 | octree256 | heap32 | heap64 | heap128 | heap256 |
| ----------------------------------------------------------- | --------: | --------: | --------: | --------: | -----: | -----: | ------: | ------: |
| corners rankings toward binary                              | **0.437** |     0.537 |     0.585 |         — |  0.818 |  1.042 |   1.233 |       — |
| oklab B8 population ascending interleave; contents shuffled | **0.335** |     0.402 |     0.413 |         — |  0.462 |  0.527 |   0.613 |       — |
| oklab hue                                                   | **0.422** |     0.484 |     0.515 |     0.559 |  0.805 |  1.056 |   1.200 |   1.283 |
| shuffle                                                     |     0.439 | **0.421** |     0.597 |     0.559 |  0.728 |  0.587 |   0.772 |   0.846 |

#### Octrees at 512×512: a=1, q=1, nra=mn

| Order                                                       |  octree32 |  octree64 | octree128 | octree256 | heap32 | heap64 | heap128 | heap256 |
| ----------------------------------------------------------- | --------: | --------: | --------: | --------: | -----: | -----: | ------: | ------: |
| corners rankings toward binary                              |     0.423 | **0.397** |     0.463 |         — |  0.498 |  0.629 |   0.785 |       — |
| oklab B8 population ascending interleave; contents shuffled |     0.447 | **0.399** |     0.444 |         — |  0.456 |  0.538 |   0.623 |       — |
| oklab hue                                                   |     0.345 | **0.332** |     0.369 |     0.412 |  0.468 |  0.569 |   0.723 |   0.795 |
| shuffle                                                     | **0.332** |     0.392 |     0.439 |     0.580 |  0.430 |  0.556 |   0.657 |   0.846 |

#### Octrees at 512×512: a=2, q=0

| Order                                                       |  octree32 | octree64 | octree128 | octree256 | heap32 | heap64 | heap128 | heap256 |
| ----------------------------------------------------------- | --------: | -------: | --------: | --------: | -----: | -----: | ------: | ------: |
| corners rankings toward binary                              | **0.553** |    0.641 |     0.669 |         — |  0.625 |  0.834 |   1.270 |       — |
| oklab B8 population ascending interleave; contents shuffled | **0.684** |    0.768 |     0.886 |         — |  0.797 |  1.044 |   1.256 |       — |
| oklab hue                                                   | **0.538** |    0.575 |     0.611 |     0.670 |  0.595 |  0.749 |   0.944 |   1.073 |
| shuffle                                                     | **0.716** |    0.822 |     0.884 |     0.983 |  0.789 |  1.114 |   1.304 |   1.457 |

#### Octrees at 512×512: a=2, q=1

| Order                                                       | octree32 |  octree64 | octree128 | octree256 | heap32 | heap64 | heap128 | heap256 |
| ----------------------------------------------------------- | -------: | --------: | --------: | --------: | -----: | -----: | ------: | ------: |
| corners rankings toward binary                              |    0.662 | **0.530** |     0.555 |         — |  0.661 |  0.577 |   0.663 |       — |
| oklab B8 population ascending interleave; contents shuffled |    0.842 | **0.700** |     0.703 |         — |  0.858 |  0.775 |   0.863 |       — |
| oklab hue                                                   |    0.606 | **0.541** |     0.543 |     0.569 |  0.619 |  0.556 |   0.615 |   0.707 |
| shuffle                                                     |    0.858 | **0.702** |     0.723 |     0.806 |  0.860 |  0.778 |   0.895 |   1.009 |

## 1024×2048

[Raw records](results/hue_large_measurements.json). Repetitions per candidate: 1, 3. Values are medians; with one repetition they are individual observations. When counts differ, a dagger marks a single observation. Named aliases remain visible here; aggregate analyses merge identical inputs.

### 1024×2048: a=0, q=0

| Order                                               | baseline | balanced |    lattice |     grid32 | grid64 | grid128 | octree64 |
| --------------------------------------------------- | -------: | -------: | ---------: | ---------: | -----: | ------: | -------: |
| shuffle                                             |    3.331 |   11.145 |      2.978 |  **1.213** |  1.554 |   4.757 |    3.192 |
| oklab hue                                           |   5.501† |   3.180† | **1.234†** |     1.916† | 1.532† |  1.652† |   2.376† |
| hsv B8 population ascending interleave; ordered     |   2.969† |   5.014† | **1.003†** |     1.230† | 1.009† |  1.700† |   2.315† |
| oklab B8 angle descending interleave; both shuffled |   3.289† |  10.173† |     2.141† | **1.153†** | 1.325† |  3.738† |   2.995† |
| corners nearest away binary                         |   3.738† |   4.596† | **0.869†** |     1.927† | 1.335† |  1.356† |   2.757† |
| corners rankings toward binary                      |   3.450† |   5.409† | **0.926†** |     1.865† | 1.351† |  1.500† |   2.842† |

### 1024×2048: a=1, q=0, nra=a

| Order                                               |  tight | grid16 |     grid32 |     grid64 |  octree64 | heap64 |
| --------------------------------------------------- | -----: | -----: | ---------: | ---------: | --------: | -----: |
| shuffle                                             |  4.778 |  2.102 |  **1.451** |      1.609 |     3.429 |      — |
| oklab hue                                           |  9.592 | 13.744 |    32.485† |    80.222† | **3.296** | 5.580† |
| oklab B8 angle descending interleave; both shuffled | 4.698† | 2.183† | **1.454†** |     1.526† |    3.170† |      — |
| corners rankings toward binary                      | 5.927† | 4.855† |     2.875† | **2.685†** |    2.990† |      — |

### 1024×2048: a=1, q=0, nra=mn

| Order                                               |   tight |  grid16 |     grid32 |  grid64 |   octree64 | heap64 |
| --------------------------------------------------- | ------: | ------: | ---------: | ------: | ---------: | -----: |
| shuffle                                             |   5.300 |   2.734 |  **1.837** |   1.952 |      3.800 |      — |
| oklab hue                                           |  9.201† | 24.567† |    47.689† | 83.251† | **4.578†** | 9.818† |
| oklab B8 angle descending interleave; both shuffled |  5.091† |  2.825† | **1.849†** |  2.266† |     3.476† |      — |
| corners rankings toward binary                      | 10.468† | 29.244† |    26.117† | 45.396† | **6.789†** |      — |

### 1024×2048: a=2, q=0

| Order                                               | balanced |    lattice | grid32 | grid64 | grid128 | grid256 | octree64 |
| --------------------------------------------------- | -------: | ---------: | -----: | -----: | ------: | ------: | -------: |
| shuffle                                             |   12.852 |  **4.279** | 50.984 |  8.954 |   5.972 |   7.311 |    9.196 |
| oklab hue                                           |   6.402† | **3.329†** |      — |      — |  3.966† |  4.950† |        — |
| hsv B8 population ascending interleave; ordered     |   8.313† | **3.544†** |      — |      — |  4.210† |  5.356† |        — |
| oklab B8 angle descending interleave; both shuffled |  12.647† | **4.325†** |      — |      — |  6.179† |  7.181† |        — |
| corners nearest away binary                         |   8.112† | **3.432†** |      — |      — |  4.378† |  5.537† |        — |
| corners rankings toward binary                      |   7.916† | **3.271†** |      — |      — |  4.211† |  5.389† |        — |

### 1024×2048: a=0, q=1

| Order                                               | baseline | balanced | grid32 | grid64 |    grid128 | octree64 |
| --------------------------------------------------- | -------: | -------: | -----: | -----: | ---------: | -------: |
| shuffle                                             |    3.666 |   12.599 |  2.609 |  1.514 |  **1.479** |    3.100 |
| oklab hue                                           |   3.770† |   3.098† | 3.754† | 1.655† | **1.108†** |   1.651† |
| hsv B8 population ascending interleave; ordered     |   3.040† |    5.131 | 2.336† |  1.479 |  **1.168** |    2.500 |
| oklab B8 angle descending interleave; both shuffled |   3.372† |  10.660† | 2.509† | 1.823† | **1.452†** |   3.171† |
| corners nearest away binary                         |   3.179† |   5.235† | 2.942† | 1.901† | **1.245†** |   2.190† |
| corners rankings toward binary                      |   3.226† |   5.285† | 3.162† | 1.807† | **1.242†** |   2.212† |

### 1024×2048: a=1, q=1, nra=a

| Order                                               |  tight |  grid32 |     grid64 |   octree64 | heap64 |
| --------------------------------------------------- | -----: | ------: | ---------: | ---------: | -----: |
| shuffle                                             |  5.157 |   3.121 |  **1.885** |      3.285 |      — |
| oklab hue                                           | 9.272† | 15.301† |    13.801† | **2.411†** | 3.242† |
| oklab B8 angle descending interleave; both shuffled | 5.019† |  3.341† | **1.934†** |     2.924† |      — |
| corners rankings toward binary                      | 6.431† |  7.769† |     3.677† | **2.889†** |      — |

### 1024×2048: a=1, q=1, nra=mn

| Order                                               |   tight |  grid32 |    grid64 |   octree64 | heap64 |
| --------------------------------------------------- | ------: | ------: | --------: | ---------: | -----: |
| shuffle                                             |   7.717 |   7.864 | **3.830** |      4.101 |      — |
| oklab hue                                           |   9.758 |  24.642 |   20.484† |  **3.881** | 5.593† |
| oklab B8 angle descending interleave; both shuffled |  6.420† |  6.585† |    3.780† | **3.753†** |      — |
| corners rankings toward binary                      | 10.884† | 32.157† |   16.353† | **5.551†** |      — |

### 1024×2048: a=2, q=1

| Order                                               | balanced | grid128 |    grid256 | octree64 |
| --------------------------------------------------- | -------: | ------: | ---------: | -------: |
| shuffle                                             |  14.466† | 25.537† | **8.190†** |  26.314† |
| oklab hue                                           |   6.347† |  7.067† | **4.826†** |   7.172† |
| hsv B8 population ascending interleave; ordered     |   8.747† | 10.225† | **5.283†** |  10.281† |
| oklab B8 angle descending interleave; both shuffled |  13.448† | 22.101† | **8.124†** |  26.023† |
| corners nearest away binary                         |   9.431† |  9.633† | **4.424†** |   9.089† |
| corners rankings toward binary                      |    7.658 |   8.368 |  **4.514** |    8.449 |

### Octree resolution and traversal at 1024×2048

The following compares only the octree family. It does not identify the overall winner.

#### Octrees at 1024×2048: a=1, q=0, nra=a

| Order                                               |   octree32 | octree64 | octree128 | heap64 |
| --------------------------------------------------- | ---------: | -------: | --------: | -----: |
| shuffle                                             |  **2.984** |    3.429 |         — |      — |
| oklab hue                                           |  **2.946** |    3.296 |    3.619† | 5.580† |
| oklab B8 angle descending interleave; both shuffled | **2.903†** |   3.170† |         — |      — |
| corners rankings toward binary                      | **2.810†** |   2.990† |         — |      — |

#### Octrees at 1024×2048: a=1, q=0, nra=mn

| Order                                               |   octree32 |   octree64 | octree128 | heap64 |
| --------------------------------------------------- | ---------: | ---------: | --------: | -----: |
| shuffle                                             |  **3.383** |      3.800 |         — |      — |
| oklab hue                                           |     4.635† | **4.578†** |    5.187† | 9.818† |
| oklab B8 angle descending interleave; both shuffled | **3.226†** |     3.476† |         — |      — |
| corners rankings toward binary                      | **6.667†** |     6.789† |         — |      — |

#### Octrees at 1024×2048: a=1, q=1, nra=a

| Order                                               |   octree32 |   octree64 | octree128 | heap64 |
| --------------------------------------------------- | ---------: | ---------: | --------: | -----: |
| shuffle                                             |  **3.070** |      3.285 |         — |      — |
| oklab hue                                           |     4.107† | **2.411†** |    2.417† | 3.242† |
| oklab B8 angle descending interleave; both shuffled | **2.858†** |     2.924† |         — |      — |
| corners rankings toward binary                      |     3.329† | **2.889†** |         — |      — |

#### Octrees at 1024×2048: a=1, q=1, nra=mn

| Order                                               | octree32 |   octree64 |  octree128 | heap64 |
| --------------------------------------------------- | -------: | ---------: | ---------: | -----: |
| shuffle                                             |    4.695 |  **4.101** |          — |      — |
| oklab hue                                           |    7.881 |      3.881 | **3.444†** | 5.593† |
| oklab B8 angle descending interleave; both shuffled |   3.823† | **3.753†** |          — |      — |
| corners rankings toward binary                      |  10.153† | **5.551†** |          — |      — |
