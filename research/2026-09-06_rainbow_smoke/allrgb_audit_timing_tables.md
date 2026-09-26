# Allrgb audit: measured candidate times

Generated from the frozen manifests and ledgers. Times are hot growth seconds, using medians where repetitions exist. A capped or unstarted choice has no completed runtime. Growth-phase limits also cover verification and hashing, so a timeout is not a strict lower bound on isolated hot growth. Candidate CPU diagnostics cover that same larger event interval.

| Input                                                      | Shape     | Candidate                    | Hot median |    Repeat range | Outcomes                                      |
| ---------------------------------------------------------- | --------- | ---------------------------- | ---------: | --------------: | --------------------------------------------- |
| `allrgb_audit_attack_gray_morton_a0_q0_cd2`                | 1024x2048 | `selected`                   |      0.740 |     0.740-0.740 | 1 completed                                   |
| `allrgb_audit_attack_gray_morton_a0_q0_cd2`                | 1024x2048 | `template4_grid128_box_o128` |      0.952 |     0.952-0.952 | 1 completed                                   |
| `allrgb_audit_attack_gray_morton_a0_q0_cd2`                | 1024x2048 | `adaptive128_32`             |      1.474 |     1.474-1.474 | 1 completed                                   |
| `allrgb_audit_attack_gray_morton_a1_q1_cd1`                | 1024x2048 | `selected`                   |      5.786 |     5.786-5.786 | 1 completed                                   |
| `allrgb_audit_attack_gray_morton_a1_q1_cd1`                | 1024x2048 | `audit_guard128_hierarchy`   |      6.297 |     6.297-6.297 | 1 completed                                   |
| `allrgb_audit_attack_gray_morton_a1_q1_cd1`                | 1024x2048 | `audit_guard128_tight`       |      5.422 |     5.422-5.422 | 1 completed                                   |
| `allrgb_audit_attack_gray_morton_a2_q0_cdinf`              | 1024x2048 | `selected`                   |      0.700 |     0.700-0.700 | 1 completed                                   |
| `allrgb_audit_attack_gray_morton_a2_q0_cdinf`              | 1024x2048 | `canvas_hybrid_scan128`      |      0.750 |     0.750-0.750 | 1 completed                                   |
| `allrgb_audit_attack_gray_morton_a2_q0_cdinf`              | 1024x2048 | `spread_tie`                 |      1.907 |     1.907-1.907 | 1 completed                                   |
| `allrgb_audit_attack_bit_reversal_a0_q1_cd1`               | 1024x2048 | `selected`                   |      4.787 |     4.787-4.787 | 1 completed                                   |
| `allrgb_audit_attack_bit_reversal_a0_q1_cd1`               | 1024x2048 | `audit_guard128_hierarchy`   |      0.845 |     0.845-0.845 | 1 completed                                   |
| `allrgb_audit_attack_bit_reversal_a0_q1_cd1`               | 1024x2048 | `audit_guard128_tight`       |      0.857 |     0.857-0.857 | 1 completed                                   |
| `allrgb_audit_attack_bit_reversal_a1_q0_cdinf`             | 1024x2048 | `selected`                   |      4.889 |     4.889-4.889 | 1 completed                                   |
| `allrgb_audit_attack_bit_reversal_a1_q0_cdinf`             | 1024x2048 | `audit_guard128_hierarchy`   |      5.264 |     5.264-5.264 | 1 completed                                   |
| `allrgb_audit_attack_bit_reversal_a1_q0_cdinf`             | 1024x2048 | `audit_guard128_tight`       |      4.330 |     4.330-4.330 | 1 completed                                   |
| `allrgb_audit_attack_bit_reversal_a2_q1_cd2`               | 1024x2048 | `selected`                   |      2.977 |     2.977-2.977 | 1 completed                                   |
| `allrgb_audit_attack_bit_reversal_a2_q1_cd2`               | 1024x2048 | `canvas_hybrid_scan128`      |      2.887 |     2.887-2.887 | 1 completed                                   |
| `allrgb_audit_attack_bit_reversal_a2_q1_cd2`               | 1024x2048 | `grid512_box`                |      2.840 |     2.840-2.840 | 1 completed                                   |
| `allrgb_audit_attack_checkerboard_a0_q0_cdinf`             | 1024x2048 | `selected`                   |      2.533 |     2.533-2.533 | 1 completed                                   |
| `allrgb_audit_attack_checkerboard_a0_q0_cdinf`             | 1024x2048 | `audit_guard128_hierarchy`   |      0.861 |     0.861-0.861 | 1 completed                                   |
| `allrgb_audit_attack_checkerboard_a0_q0_cdinf`             | 1024x2048 | `audit_guard128_tight`       |      0.872 |     0.872-0.872 | 1 completed                                   |
| `allrgb_audit_attack_checkerboard_a1_q1_cd2`               | 1024x2048 | `selected`                   |      2.744 |     2.744-2.744 | 1 completed                                   |
| `allrgb_audit_attack_checkerboard_a1_q1_cd2`               | 1024x2048 | `template4_grid256_box_o128` |      2.821 |     2.821-2.821 | 1 completed                                   |
| `allrgb_audit_attack_checkerboard_a1_q1_cd2`               | 1024x2048 | `adaptive256_32`             |      3.479 |     3.479-3.479 | 1 completed                                   |
| `allrgb_audit_attack_checkerboard_a2_q0_cd2`               | 1024x2048 | `selected`                   |      1.193 |     1.193-1.193 | 1 completed                                   |
| `allrgb_audit_attack_checkerboard_a2_q0_cd2`               | 1024x2048 | `canvas_hybrid_scan128`      |      1.034 |     1.034-1.034 | 1 completed                                   |
| `allrgb_audit_attack_checkerboard_a2_q0_cd2`               | 1024x2048 | `spread_tie`                 |      3.016 |     3.016-3.016 | 1 completed                                   |
| `allrgb_audit_attack_hollow_a0_q1_cd2`                     | 1024x2048 | `selected`                   |      0.770 |     0.770-0.770 | 1 completed                                   |
| `allrgb_audit_attack_hollow_a0_q1_cd2`                     | 1024x2048 | `template4_grid256_box_o128` |      1.366 |     1.366-1.366 | 1 completed                                   |
| `allrgb_audit_attack_hollow_a0_q1_cd2`                     | 1024x2048 | `adaptive256_32`             |      2.477 |     2.477-2.477 | 1 completed                                   |
| `allrgb_audit_attack_hollow_a1_q0_cd2`                     | 1024x2048 | `selected`                   |      1.877 |     1.877-1.877 | 1 completed                                   |
| `allrgb_audit_attack_hollow_a1_q0_cd2`                     | 1024x2048 | `template4_grid128_box_o128` |      3.289 |     3.289-3.289 | 1 completed                                   |
| `allrgb_audit_attack_hollow_a1_q0_cd2`                     | 1024x2048 | `adaptive128_32`             |      3.413 |     3.413-3.413 | 1 completed                                   |
| `allrgb_audit_attack_hollow_a2_q1_cd1`                     | 1024x2048 | `selected`                   |      7.233 |     7.233-7.233 | 1 completed                                   |
| `allrgb_audit_attack_hollow_a2_q1_cd1`                     | 1024x2048 | `canvas_hybrid_scan128`      |      7.577 |     7.577-7.577 | 1 completed                                   |
| `allrgb_audit_attack_hollow_a2_q1_cd1`                     | 1024x2048 | `grid512_box`                |      3.151 |     3.151-3.151 | 1 completed                                   |
| `allrgb_audit_attack_shell_zipper_a0_q0_cd2`               | 1024x2048 | `selected`                   |      1.093 |     1.093-1.093 | 1 completed                                   |
| `allrgb_audit_attack_shell_zipper_a0_q0_cd2`               | 1024x2048 | `template4_grid128_box_o128` |      1.787 |     1.787-1.787 | 1 completed                                   |
| `allrgb_audit_attack_shell_zipper_a0_q0_cd2`               | 1024x2048 | `adaptive128_32`             |      2.335 |     2.335-2.335 | 1 completed                                   |
| `allrgb_audit_attack_shell_zipper_a1_q1_cd1`               | 1024x2048 | `selected`                   |      5.364 |     5.364-5.364 | 1 completed                                   |
| `allrgb_audit_attack_shell_zipper_a1_q1_cd1`               | 1024x2048 | `audit_guard128_hierarchy`   |      1.395 |     1.395-1.395 | 1 completed                                   |
| `allrgb_audit_attack_shell_zipper_a1_q1_cd1`               | 1024x2048 | `audit_guard128_tight`       |      1.407 |     1.407-1.407 | 1 completed                                   |
| `allrgb_audit_attack_shell_zipper_a2_q0_cdinf`             | 1024x2048 | `selected`                   |      2.051 |     2.051-2.051 | 1 completed                                   |
| `allrgb_audit_attack_shell_zipper_a2_q0_cdinf`             | 1024x2048 | `canvas_hybrid_scan128`      |      1.680 |     1.680-1.680 | 1 completed                                   |
| `allrgb_audit_attack_shell_zipper_a2_q0_cdinf`             | 1024x2048 | `spread_tie`                 |      6.522 |     6.522-6.522 | 1 completed                                   |
| `allrgb_audit_attack_projection_a0_q1_cd1`                 | 1024x2048 | `selected`                   |      8.252 |     8.252-8.252 | 1 completed                                   |
| `allrgb_audit_attack_projection_a0_q1_cd1`                 | 1024x2048 | `audit_guard128_hierarchy`   |      1.122 |     1.122-1.122 | 1 completed                                   |
| `allrgb_audit_attack_projection_a0_q1_cd1`                 | 1024x2048 | `audit_guard128_tight`       |      1.126 |     1.126-1.126 | 1 completed                                   |
| `allrgb_audit_attack_projection_a1_q0_cdinf`               | 1024x2048 | `selected`                   |      5.867 |     5.867-5.867 | 1 completed                                   |
| `allrgb_audit_attack_projection_a1_q0_cdinf`               | 1024x2048 | `audit_guard128_hierarchy`   |      7.993 |     7.993-7.993 | 1 completed                                   |
| `allrgb_audit_attack_projection_a1_q0_cdinf`               | 1024x2048 | `audit_guard128_tight`       |      5.286 |     5.286-5.286 | 1 completed                                   |
| `allrgb_audit_attack_projection_a2_q1_cd2`                 | 1024x2048 | `selected`                   |      3.999 |     3.999-3.999 | 1 completed                                   |
| `allrgb_audit_attack_projection_a2_q1_cd2`                 | 1024x2048 | `canvas_hybrid_scan128`      |      4.284 |     4.284-4.284 | 1 completed                                   |
| `allrgb_audit_attack_projection_a2_q1_cd2`                 | 1024x2048 | `grid512_box`                |      3.861 |     3.861-3.861 | 1 completed                                   |
| `allrgb_audit_attack_late_projection_a0_q0_cdinf`          | 1024x2048 | `selected`                   |      6.378 |     6.378-6.378 | 1 completed                                   |
| `allrgb_audit_attack_late_projection_a0_q0_cdinf`          | 1024x2048 | `audit_guard128_hierarchy`   |      3.032 |     3.032-3.032 | 1 completed                                   |
| `allrgb_audit_attack_late_projection_a0_q0_cdinf`          | 1024x2048 | `audit_guard128_tight`       |      2.996 |     2.996-2.996 | 1 completed                                   |
| `allrgb_audit_attack_late_projection_a1_q1_cd2`            | 1024x2048 | `selected`                   |      1.056 |     1.056-1.056 | 1 completed                                   |
| `allrgb_audit_attack_late_projection_a1_q1_cd2`            | 1024x2048 | `template4_grid256_box_o128` |      2.514 |     2.514-2.514 | 1 completed                                   |
| `allrgb_audit_attack_late_projection_a1_q1_cd2`            | 1024x2048 | `adaptive256_32`             |      3.156 |     3.156-3.156 | 1 completed                                   |
| `allrgb_audit_attack_late_projection_a2_q0_cd2`            | 1024x2048 | `selected`                   |      2.700 |     2.700-2.700 | 1 completed                                   |
| `allrgb_audit_attack_late_projection_a2_q0_cd2`            | 1024x2048 | `canvas_hybrid_scan128`      |      2.783 |     2.783-2.783 | 1 completed                                   |
| `allrgb_audit_attack_late_projection_a2_q0_cd2`            | 1024x2048 | `spread_tie`                 |      8.811 |     8.811-8.811 | 1 completed                                   |
| `allrgb_audit_attack_late_bit_reversal_a0_q1_cd2`          | 1024x2048 | `selected`                   |      0.930 |     0.930-0.930 | 1 completed                                   |
| `allrgb_audit_attack_late_bit_reversal_a0_q1_cd2`          | 1024x2048 | `template4_grid256_box_o128` |      2.217 |     2.217-2.217 | 1 completed                                   |
| `allrgb_audit_attack_late_bit_reversal_a0_q1_cd2`          | 1024x2048 | `adaptive256_32`             |      2.637 |     2.637-2.637 | 1 completed                                   |
| `allrgb_audit_attack_late_bit_reversal_a1_q0_cd2`          | 1024x2048 | `selected`                   |      1.761 |     1.761-1.761 | 1 completed                                   |
| `allrgb_audit_attack_late_bit_reversal_a1_q0_cd2`          | 1024x2048 | `template4_grid128_box_o128` |      3.248 |     3.248-3.248 | 1 completed                                   |
| `allrgb_audit_attack_late_bit_reversal_a1_q0_cd2`          | 1024x2048 | `adaptive128_32`             |      3.239 |     3.239-3.239 | 1 completed                                   |
| `allrgb_audit_attack_late_bit_reversal_a2_q1_cd1`          | 1024x2048 | `selected`                   |      7.048 |     7.048-7.048 | 1 completed                                   |
| `allrgb_audit_attack_late_bit_reversal_a2_q1_cd1`          | 1024x2048 | `canvas_hybrid_scan128`      |      7.186 |     7.186-7.186 | 1 completed                                   |
| `allrgb_audit_attack_late_bit_reversal_a2_q1_cd1`          | 1024x2048 | `grid512_box`                |      3.599 |     3.599-3.599 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cd1_cj0`                      | 1024x2048 | `selected`                   |     10.467 |   10.467-10.467 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cd1_cj0`                      | 1024x2048 | `grid512_box`                |      4.413 |     4.413-4.413 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cd1_cj0`                      | 1024x2048 | `spread_tie`                 |     11.713 |   11.713-11.713 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cd1_cj1e-09`                  | 1024x2048 | `selected`                   |     11.539 |   11.539-11.539 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cd1_cj1e-09`                  | 1024x2048 | `grid512_box`                |      4.479 |     4.479-4.479 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cd1_cj1e-09`                  | 1024x2048 | `spread_tie`                 |     11.370 |   11.370-11.370 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cd2_cj0`                      | 1024x2048 | `selected`                   |      4.106 |     4.106-4.106 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cd2_cj0`                      | 1024x2048 | `grid512_box`                |      3.981 |     3.981-3.981 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cd2_cj0`                      | 1024x2048 | `spread_tie`                 |     10.335 |   10.335-10.335 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cd2_cj0`                      | 1024x2048 | `guard512_to256_p512_f64`    |      4.137 |     4.137-4.137 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cd2_cj1e-09`                  | 1024x2048 | `selected`                   |      4.101 |     4.101-4.101 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cd2_cj1e-09`                  | 1024x2048 | `grid512_box`                |      3.990 |     3.990-3.990 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cd2_cj1e-09`                  | 1024x2048 | `spread_tie`                 |     10.269 |   10.269-10.269 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cd2_cj1e-09`                  | 1024x2048 | `guard512_to256_p512_f64`    |      4.141 |     4.141-4.141 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cdinf_cj0`                    | 1024x2048 | `selected`                   |      9.850 |     9.850-9.850 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cdinf_cj0`                    | 1024x2048 | `grid512_box`                |      3.891 |     3.891-3.891 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cdinf_cj0`                    | 1024x2048 | `spread_tie`                 |      9.940 |     9.940-9.940 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cdinf_cj1e-09`                | 1024x2048 | `selected`                   |      9.857 |     9.857-9.857 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cdinf_cj1e-09`                | 1024x2048 | `grid512_box`                |      3.984 |     3.984-3.984 | 1 completed                                   |
| `allrgb_audit_boundary_a2_q1_cdinf_cj1e-09`                | 1024x2048 | `spread_tie`                 |      9.892 |     9.892-9.892 | 1 completed                                   |
| `allrgb_audit_higher_lp_cd4_a0`                            | 1024x2048 | `selected`                   |      3.988 |     3.988-3.988 | 1 completed                                   |
| `allrgb_audit_higher_lp_cd4_a0`                            | 1024x2048 | `tight`                      |      4.111 |     4.111-4.111 | 1 completed                                   |
| `allrgb_audit_higher_lp_cd4_a1`                            | 1024x2048 | `selected`                   |      7.674 |     7.674-7.674 | 1 completed                                   |
| `allrgb_audit_higher_lp_cd4_a1`                            | 1024x2048 | `rebuild`                    |      8.801 |     8.801-8.801 | 1 completed                                   |
| `allrgb_audit_higher_lp_cd4_a2`                            | 1024x2048 | `selected`                   |      8.552 |     8.552-8.552 | 1 completed                                   |
| `allrgb_audit_higher_lp_cd4_a2`                            | 1024x2048 | `tight`                      |     29.666 |   29.666-29.666 | 1 completed                                   |
| `allrgb_audit_higher_lp_cd8_a0`                            | 1024x2048 | `selected`                   |      9.465 |     9.465-9.465 | 1 completed                                   |
| `allrgb_audit_higher_lp_cd8_a0`                            | 1024x2048 | `tight`                      |      3.881 |     3.881-3.881 | 1 completed                                   |
| `allrgb_audit_higher_lp_cd8_a1`                            | 1024x2048 | `selected`                   |      6.461 |     6.461-6.461 | 1 completed                                   |
| `allrgb_audit_higher_lp_cd8_a1`                            | 1024x2048 | `rebuild`                    |      6.620 |     6.620-6.620 | 1 completed                                   |
| `allrgb_audit_higher_lp_cd8_a2`                            | 1024x2048 | `selected`                   |      3.920 |     3.920-3.920 | 1 completed                                   |
| `allrgb_audit_higher_lp_cd8_a2`                            | 1024x2048 | `tight`                      |     36.198 |   36.198-36.198 | 1 completed                                   |
| `allrgb_audit_finite_power_-2_q0`                          | 1024x2048 | `selected`                   |      1.141 |     1.141-1.141 | 1 completed                                   |
| `allrgb_audit_finite_power_-2_q0`                          | 1024x2048 | `template4_grid128_box_o128` |      1.173 |     1.173-1.173 | 1 completed                                   |
| `allrgb_audit_finite_power_-2_q1`                          | 1024x2048 | `selected`                   |      0.985 |     0.985-0.985 | 1 completed                                   |
| `allrgb_audit_finite_power_-2_q1`                          | 1024x2048 | `template4_grid256_box_o128` |      2.856 |     2.856-2.856 | 1 completed                                   |
| `allrgb_audit_finite_power_2_q0`                           | 1024x2048 | `selected`                   |      0.752 |     0.752-0.752 | 1 completed                                   |
| `allrgb_audit_finite_power_2_q0`                           | 1024x2048 | `template4_grid128_box_o128` |      1.446 |     1.446-1.446 | 1 completed                                   |
| `allrgb_audit_finite_power_2_q1`                           | 1024x2048 | `selected`                   |      0.904 |     0.904-0.904 | 1 completed                                   |
| `allrgb_audit_finite_power_2_q1`                           | 1024x2048 | `template4_grid256_box_o128` |      0.923 |     0.923-0.923 | 1 completed                                   |
| `allrgb_audit_color_a2_q1_cd2`                             | 1024x2048 | `selected`                   |      4.068 |     4.068-4.068 | 1 completed                                   |
| `allrgb_audit_color_a2_q1_cd2`                             | 1024x2048 | `grid128_box`                |      4.223 |     4.223-4.223 | 1 completed                                   |
| `allrgb_audit_color_a2_q1_cd2`                             | 1024x2048 | `grid512_box`                |      3.944 |     3.944-3.944 | 1 completed                                   |
| `allrgb_audit_color_a2_q1_cd2`                             | 1024x2048 | `spread_tie`                 |      9.667 |     9.667-9.667 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pdinf`                         | 1024x2048 | `selected`                   |      2.502 |     2.502-2.502 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pdinf`                         | 1024x2048 | `canvas_hybrid8`             |      2.455 |     2.455-2.455 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pdinf`                         | 1024x2048 | `canvas_hybrid_scan128`      |      2.688 |     2.688-2.688 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pdinf`                         | 1024x2048 | `canvas_aabb_int`            |      5.637 |     5.637-5.637 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cdinf_pd1`                         | 1024x2048 | `selected`                   |      0.939 |     0.939-0.939 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cdinf_pd1`                         | 1024x2048 | `canvas_hybrid8`             |      0.911 |     0.911-0.911 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cdinf_pd1`                         | 1024x2048 | `canvas_hybrid_scan128`      |      1.057 |     1.057-1.057 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cdinf_pd1`                         | 1024x2048 | `canvas_aabb_int`            |      2.373 |     2.373-2.373 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pd1`                           | 1024x2048 | `selected`                   |      1.440 |     1.440-1.440 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pd1`                           | 1024x2048 | `canvas_hybrid8`             |      1.423 |     1.423-1.423 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pd1`                           | 1024x2048 | `canvas_hybrid_scan128`      |      1.562 |     1.562-1.562 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pd1`                           | 1024x2048 | `canvas_aabb_int`            |      3.061 |     3.061-3.061 | 1 completed                                   |
| `allrgb_audit_color_a2_q0_cd1`                             | 1024x2048 | `selected`                   |      0.978 |     0.978-0.978 | 1 completed                                   |
| `allrgb_audit_color_a2_q0_cd1`                             | 1024x2048 | `grid128_box`                |      1.374 |     1.374-1.374 | 1 completed                                   |
| `allrgb_audit_color_a2_q0_cd1`                             | 1024x2048 | `grid512_box`                |      4.689 |     4.689-4.689 | 1 completed                                   |
| `allrgb_audit_color_a2_q0_cd1`                             | 1024x2048 | `spread_tie`                 |      4.670 |     4.670-4.670 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd1_pd1`                           | 1024x2048 | `selected`                   |      2.848 |     2.848-2.848 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd1_pd1`                           | 1024x2048 | `canvas_hybrid8`             |      2.939 |     2.939-2.939 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd1_pd1`                           | 1024x2048 | `canvas_hybrid_scan128`      |      3.001 |     3.001-3.001 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd1_pd1`                           | 1024x2048 | `canvas_aabb_int`            |      4.341 |     4.341-4.341 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pdinf`                         | 1024x2048 | `selected`                   |      0.877 |     0.877-0.877 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pdinf`                         | 1024x2048 | `canvas_hybrid8`             |      0.844 |     0.844-0.844 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pdinf`                         | 1024x2048 | `canvas_hybrid_scan128`      |      0.942 |     0.942-0.942 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pdinf`                         | 1024x2048 | `canvas_aabb_int`            |      3.150 |     3.150-3.150 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pd2`                           | 1024x2048 | `selected`                   |      4.014 |     4.014-4.014 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pd2`                           | 1024x2048 | `canvas_hybrid8`             |      3.902 |     3.902-3.902 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pd2`                           | 1024x2048 | `canvas_hybrid_scan128`      |      4.140 |     4.140-4.140 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pd2`                           | 1024x2048 | `canvas_aabb_int`            |      4.516 |     4.516-4.516 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cdinf_pd2`                         | 1024x2048 | `selected`                   |      3.025 |     3.025-3.025 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cdinf_pd2`                         | 1024x2048 | `canvas_hybrid8`             |      2.983 |     2.983-2.983 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cdinf_pd2`                         | 1024x2048 | `canvas_hybrid_scan128`      |      3.231 |     3.231-3.231 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cdinf_pd2`                         | 1024x2048 | `canvas_aabb_int`            |      4.672 |     4.672-4.672 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd1_pd1`                           | 1024x2048 | `selected`                   |      7.830 |     7.830-7.830 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd1_pd1`                           | 1024x2048 | `canvas_hybrid8`             |      7.990 |     7.990-7.990 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd1_pd1`                           | 1024x2048 | `canvas_hybrid_scan128`      |      8.041 |     8.041-8.041 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd1_pd1`                           | 1024x2048 | `canvas_aabb_int`            |      9.535 |     9.535-9.535 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cdinf_pdinf`                       | 1024x2048 | `selected`                   |      3.387 |     3.387-3.387 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cdinf_pdinf`                       | 1024x2048 | `canvas_hybrid8`             |      3.336 |     3.336-3.336 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cdinf_pdinf`                       | 1024x2048 | `canvas_hybrid_scan128`      |      3.458 |     3.458-3.458 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cdinf_pdinf`                       | 1024x2048 | `canvas_aabb_int`            |      5.588 |     5.588-5.588 | 1 completed                                   |
| `allrgb_audit_color_a2_q1_cd1`                             | 1024x2048 | `selected`                   |      3.598 |     3.598-3.598 | 1 completed                                   |
| `allrgb_audit_color_a2_q1_cd1`                             | 1024x2048 | `grid128_box`                |      1.753 |     1.753-1.753 | 1 completed                                   |
| `allrgb_audit_color_a2_q1_cd1`                             | 1024x2048 | `grid512_box`                |      1.538 |     1.538-1.538 | 1 completed                                   |
| `allrgb_audit_color_a2_q1_cd1`                             | 1024x2048 | `spread_tie`                 |      3.611 |     3.611-3.611 | 1 completed                                   |
| `allrgb_audit_color_a2_q0_cd2`                             | 1024x2048 | `selected`                   |      1.625 |     1.625-1.625 | 1 completed                                   |
| `allrgb_audit_color_a2_q0_cd2`                             | 1024x2048 | `grid128_box`                |      2.164 |     2.164-2.164 | 1 completed                                   |
| `allrgb_audit_color_a2_q0_cd2`                             | 1024x2048 | `grid512_box`                |      9.272 |     9.272-9.272 | 1 completed                                   |
| `allrgb_audit_color_a2_q0_cd2`                             | 1024x2048 | `spread_tie`                 |      6.744 |     6.744-6.744 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pd1`                           | 1024x2048 | `selected`                   |      3.209 |     3.209-3.209 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pd1`                           | 1024x2048 | `canvas_hybrid8`             |      4.190 |     4.190-4.190 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pd1`                           | 1024x2048 | `canvas_hybrid_scan128`      |      3.174 |     3.174-3.174 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pd1`                           | 1024x2048 | `canvas_aabb_int`            |      6.651 |     6.651-6.651 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd1_pd2`                           | 1024x2048 | `selected`                   |     10.204 |   10.204-10.204 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd1_pd2`                           | 1024x2048 | `canvas_hybrid8`             |     10.223 |   10.223-10.223 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd1_pd2`                           | 1024x2048 | `canvas_hybrid_scan128`      |     10.236 |   10.236-10.236 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd1_pd2`                           | 1024x2048 | `canvas_aabb_int`            |     10.820 |   10.820-10.820 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd1_pd2`                           | 1024x2048 | `selected`                   |      0.558 |     0.558-0.558 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd1_pd2`                           | 1024x2048 | `canvas_hybrid8`             |      0.535 |     0.535-0.535 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd1_pd2`                           | 1024x2048 | `canvas_hybrid_scan128`      |      0.580 |     0.580-0.580 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd1_pd2`                           | 1024x2048 | `canvas_aabb_int`            |      2.606 |     2.606-2.606 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pd2`                           | 1024x2048 | `selected`                   |      1.356 |     1.356-1.356 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pd2`                           | 1024x2048 | `canvas_hybrid8`             |      1.319 |     1.319-1.319 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pd2`                           | 1024x2048 | `canvas_hybrid_scan128`      |      1.583 |     1.583-1.583 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pd2`                           | 1024x2048 | `canvas_aabb_int`            |      2.919 |     2.919-2.919 | 1 completed                                   |
| `allrgb_audit_color_a2_q0_cd3`                             | 1024x2048 | `selected`                   |      3.831 |     3.831-3.831 | 1 completed                                   |
| `allrgb_audit_color_a2_q0_cd3`                             | 1024x2048 | `tight`                      |     28.980 |   28.980-28.980 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cdinf_pd2`                         | 1024x2048 | `selected`                   |      0.827 |     0.827-0.827 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cdinf_pd2`                         | 1024x2048 | `canvas_hybrid8`             |      0.798 |     0.798-0.798 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cdinf_pd2`                         | 1024x2048 | `canvas_hybrid_scan128`      |      0.934 |     0.934-0.934 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cdinf_pd2`                         | 1024x2048 | `canvas_aabb_int`            |      2.279 |     2.279-2.279 | 1 completed                                   |
| `allrgb_audit_color_a2_q1_cd3`                             | 1024x2048 | `selected`                   |      4.822 |     4.822-4.822 | 1 completed                                   |
| `allrgb_audit_color_a2_q1_cd3`                             | 1024x2048 | `tight`                      |          — |               — | 1 growth_timeout; phase limits 90.00-90.00s   |
| `allrgb_audit_canvas_q1_cdinf_pd1`                         | 1024x2048 | `selected`                   |      3.737 |     3.737-3.737 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cdinf_pd1`                         | 1024x2048 | `canvas_hybrid8`             |      3.713 |     3.713-3.713 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cdinf_pd1`                         | 1024x2048 | `canvas_hybrid_scan128`      |      3.900 |     3.900-3.900 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cdinf_pd1`                         | 1024x2048 | `canvas_aabb_int`            |      6.450 |     6.450-6.450 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd1_pdinf`                         | 1024x2048 | `selected`                   |      1.040 |     1.040-1.040 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd1_pdinf`                         | 1024x2048 | `canvas_hybrid8`             |      1.005 |     1.005-1.005 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd1_pdinf`                         | 1024x2048 | `canvas_hybrid_scan128`      |      1.180 |     1.180-1.180 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cd1_pdinf`                         | 1024x2048 | `canvas_aabb_int`            |      2.871 |     2.871-2.871 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cdinf_pdinf`                       | 1024x2048 | `selected`                   |      1.448 |     1.448-1.448 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cdinf_pdinf`                       | 1024x2048 | `canvas_hybrid8`             |      1.443 |     1.443-1.443 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cdinf_pdinf`                       | 1024x2048 | `canvas_hybrid_scan128`      |      1.656 |     1.656-1.656 | 1 completed                                   |
| `allrgb_audit_canvas_q0_cdinf_pdinf`                       | 1024x2048 | `canvas_aabb_int`            |      3.321 |     3.321-3.321 | 1 completed                                   |
| `allrgb_audit_color_a2_q0_cdinf`                           | 1024x2048 | `selected`                   |      3.164 |     3.164-3.164 | 1 completed                                   |
| `allrgb_audit_color_a2_q0_cdinf`                           | 1024x2048 | `grid128_box`                |      3.546 |     3.546-3.546 | 1 completed                                   |
| `allrgb_audit_color_a2_q0_cdinf`                           | 1024x2048 | `grid512_box`                |     14.250 |   14.250-14.250 | 1 completed                                   |
| `allrgb_audit_color_a2_q0_cdinf`                           | 1024x2048 | `spread_tie`                 |     10.360 |   10.360-10.360 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd1_pdinf`                         | 1024x2048 | `selected`                   |      2.959 |     2.959-2.959 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd1_pdinf`                         | 1024x2048 | `canvas_hybrid8`             |      2.911 |     2.911-2.911 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd1_pdinf`                         | 1024x2048 | `canvas_hybrid_scan128`      |      2.982 |     2.982-2.982 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd1_pdinf`                         | 1024x2048 | `canvas_aabb_int`            |      6.254 |     6.254-6.254 | 1 completed                                   |
| `allrgb_audit_color_a2_q1_cdinf`                           | 1024x2048 | `selected`                   |      4.077 |     4.077-4.077 | 1 completed                                   |
| `allrgb_audit_color_a2_q1_cdinf`                           | 1024x2048 | `grid128_box`                |      2.222 |     2.222-2.222 | 1 completed                                   |
| `allrgb_audit_color_a2_q1_cdinf`                           | 1024x2048 | `grid512_box`                |      2.307 |     2.307-2.307 | 1 completed                                   |
| `allrgb_audit_color_a2_q1_cdinf`                           | 1024x2048 | `spread_tie`                 |      4.101 |     4.101-4.101 | 1 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pdinf_full`                    | 4096x4096 | `selected`                   |     47.401 |   45.924-48.879 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pdinf_full`                    | 4096x4096 | `canvas_hybrid8`             |     46.171 |   44.391-47.951 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pdinf_full`                    | 4096x4096 | `canvas_hybrid_scan8`        |     49.320 |   49.260-49.380 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pdinf_full`                    | 4096x4096 | `canvas_hybrid_scan128`      |     50.816 |   50.363-51.270 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pd1_full`                      | 4096x4096 | `selected`                   |     16.406 |   16.204-16.609 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pd1_full`                      | 4096x4096 | `canvas_hybrid8`             |     15.217 |   15.068-15.366 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pd1_full`                      | 4096x4096 | `canvas_hybrid_scan8`        |     16.029 |   16.001-16.056 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pd1_full`                      | 4096x4096 | `canvas_hybrid_scan128`      |     16.175 |   16.016-16.335 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pdinf_full`                    | 4096x4096 | `selected`                   |      9.496 |     9.425-9.568 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pdinf_full`                    | 4096x4096 | `canvas_hybrid8`             |      8.667 |     8.382-8.953 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pdinf_full`                    | 4096x4096 | `canvas_hybrid_scan8`        |      9.196 |     9.169-9.223 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pdinf_full`                    | 4096x4096 | `canvas_hybrid_scan128`      |      9.740 |     9.729-9.751 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pd2_full`                      | 4096x4096 | `selected`                   |     51.341 |   50.101-52.580 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pd2_full`                      | 4096x4096 | `canvas_hybrid8`             |     49.003 |   48.976-49.029 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pd2_full`                      | 4096x4096 | `canvas_hybrid_scan8`        |     50.475 |   50.426-50.524 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cd2_pd2_full`                      | 4096x4096 | `canvas_hybrid_scan128`      |     52.822 |   52.707-52.938 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cdinf_pd2_full`                    | 4096x4096 | `selected`                   |     39.345 |   39.095-39.596 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cdinf_pd2_full`                    | 4096x4096 | `canvas_hybrid8`             |     40.325 |   38.171-42.478 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cdinf_pd2_full`                    | 4096x4096 | `canvas_hybrid_scan8`        |     44.113 |   44.022-44.203 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cdinf_pd2_full`                    | 4096x4096 | `canvas_hybrid_scan128`      |     43.767 |   43.275-44.259 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pd1_full`                      | 4096x4096 | `selected`                   |     51.756 |   51.236-52.277 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pd1_full`                      | 4096x4096 | `canvas_hybrid8`             |     64.059 |   63.425-64.693 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pd1_full`                      | 4096x4096 | `canvas_hybrid_scan8`        |     60.605 |   60.287-60.922 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pd1_full`                      | 4096x4096 | `canvas_hybrid_scan128`      |     53.515 |   53.469-53.562 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cd1_pd2_full`                      | 4096x4096 | `selected`                   |    129.042 | 129.014-129.070 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cd1_pd2_full`                      | 4096x4096 | `canvas_hybrid8`             |    130.319 | 129.110-131.528 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cd1_pd2_full`                      | 4096x4096 | `canvas_hybrid_scan8`        |    138.341 | 138.071-138.611 | 2 completed                                   |
| `allrgb_audit_canvas_q1_cd1_pd2_full`                      | 4096x4096 | `canvas_hybrid_scan128`      |    140.326 | 140.308-140.343 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cd1_pd2_full`                      | 4096x4096 | `selected`                   |      5.643 |     5.634-5.652 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cd1_pd2_full`                      | 4096x4096 | `canvas_hybrid8`             |      5.250 |     5.243-5.257 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cd1_pd2_full`                      | 4096x4096 | `canvas_hybrid_scan8`        |      5.680 |     5.672-5.688 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cd1_pd2_full`                      | 4096x4096 | `canvas_hybrid_scan128`      |      5.742 |     5.742-5.742 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pd2_full`                      | 4096x4096 | `selected`                   |     19.153 |   17.925-20.381 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pd2_full`                      | 4096x4096 | `canvas_hybrid8`             |     19.073 |   18.171-19.975 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pd2_full`                      | 4096x4096 | `canvas_hybrid_scan8`        |     19.401 |   17.986-20.817 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cd2_pd2_full`                      | 4096x4096 | `canvas_hybrid_scan128`      |     19.593 |   19.310-19.875 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cdinf_pd2_full`                    | 4096x4096 | `selected`                   |     12.544 |   12.069-13.019 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cdinf_pd2_full`                    | 4096x4096 | `canvas_hybrid8`             |     12.057 |   11.653-12.461 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cdinf_pd2_full`                    | 4096x4096 | `canvas_hybrid_scan8`        |     12.555 |   12.165-12.944 | 2 completed                                   |
| `allrgb_audit_canvas_q0_cdinf_pd2_full`                    | 4096x4096 | `canvas_hybrid_scan128`      |     12.676 |   12.657-12.694 | 2 completed                                   |
| `allrgb_audit_layout_four_islands_a0`                      | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_layout_four_islands_a0`                      | 1024x2048 | `adaptive128_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_pixel_lp1.5_q1`                              | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_pixel_lp1.5_q1`                              | 1024x2048 | `tight`                      |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k_a1_q1`                               | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k_a1_q1`                               | 1024x2048 | `adaptive256_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k_a0_q0`                               | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k_a0_q0`                               | 1024x2048 | `adaptive128_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k43_a1_q0`                             | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k43_a1_q0`                             | 1024x2048 | `adaptive128_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k43_a2_q1`                             | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k43_a2_q1`                             | 1024x2048 | `canvas_aabb_int`            |          — |               — | unstarted                                     |
| `allrgb_audit_graph_t_a1_q1`                               | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_t_a1_q1`                               | 1024x2048 | `adaptive256_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_pixel_lp1.5_q0`                              | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_pixel_lp1.5_q0`                              | 1024x2048 | `tight`                      |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k_a2_q0`                               | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k_a2_q0`                               | 1024x2048 | `canvas_aabb_int`            |          — |               — | unstarted                                     |
| `allrgb_audit_layout_diagonal_a0`                          | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_layout_diagonal_a0`                          | 1024x2048 | `adaptive128_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_layout_ring_a2`                              | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_layout_ring_a2`                              | 1024x2048 | `canvas_hybrid_scan128`      |          — |               — | unstarted                                     |
| `allrgb_audit_layout_ring_a0`                              | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_layout_ring_a0`                              | 1024x2048 | `adaptive128_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_graph_c_a0_q1`                               | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_c_a0_q1`                               | 1024x2048 | `adaptive256_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k43_a0_q1`                             | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k43_a0_q1`                             | 1024x2048 | `adaptive256_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_layout_diagonal_a2`                          | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_layout_diagonal_a2`                          | 1024x2048 | `canvas_hybrid_scan128`      |          — |               — | unstarted                                     |
| `allrgb_audit_layout_four_islands_a2`                      | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_layout_four_islands_a2`                      | 1024x2048 | `canvas_hybrid_scan128`      |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k52_a0_q0`                             | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k52_a0_q0`                             | 1024x2048 | `adaptive128_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_layout_four_islands_a1`                      | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_layout_four_islands_a1`                      | 1024x2048 | `adaptive256_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k32_a2_q1`                             | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k32_a2_q1`                             | 1024x2048 | `canvas_aabb_int`            |          — |               — | unstarted                                     |
| `allrgb_audit_layout_two_rings_a2`                         | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_layout_two_rings_a2`                         | 1024x2048 | `canvas_hybrid_scan128`      |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k54_a0_q1`                             | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k54_a0_q1`                             | 1024x2048 | `adaptive256_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k41_a1_q1`                             | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k41_a1_q1`                             | 1024x2048 | `adaptive256_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_graph_c_a1_q0`                               | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_c_a1_q0`                               | 1024x2048 | `adaptive128_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k52_a2_q0`                             | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k52_a2_q0`                             | 1024x2048 | `canvas_aabb_int`            |          — |               — | unstarted                                     |
| `allrgb_audit_layout_two_rings_a0`                         | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_layout_two_rings_a0`                         | 1024x2048 | `adaptive128_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_layout_diagonal_a1`                          | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_layout_diagonal_a1`                          | 1024x2048 | `adaptive256_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_layout_ring_a1`                              | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_layout_ring_a1`                              | 1024x2048 | `adaptive256_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_pixel_lp3_q0`                                | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_pixel_lp3_q0`                                | 1024x2048 | `tight`                      |          — |               — | unstarted                                     |
| `allrgb_audit_pixel_lp3_q1`                                | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_pixel_lp3_q1`                                | 1024x2048 | `tight`                      |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k54_a2_q1`                             | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k54_a2_q1`                             | 1024x2048 | `canvas_aabb_int`            |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k32_a0_q1`                             | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k32_a0_q1`                             | 1024x2048 | `adaptive256_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_graph_t_a0_q0`                               | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_t_a0_q0`                               | 1024x2048 | `adaptive128_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_graph_c_a2_q1`                               | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_c_a2_q1`                               | 1024x2048 | `canvas_aabb_int`            |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k41_a2_q0`                             | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k41_a2_q0`                             | 1024x2048 | `canvas_aabb_int`            |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k41_a0_q0`                             | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k41_a0_q0`                             | 1024x2048 | `adaptive128_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k52_a1_q1`                             | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k52_a1_q1`                             | 1024x2048 | `adaptive256_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_layout_two_rings_a1`                         | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_layout_two_rings_a1`                         | 1024x2048 | `adaptive256_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k32_a1_q0`                             | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k32_a1_q0`                             | 1024x2048 | `adaptive128_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_graph_t_a2_q0`                               | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_t_a2_q0`                               | 1024x2048 | `canvas_aabb_int`            |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k54_a1_q0`                             | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_graph_k54_a1_q0`                             | 1024x2048 | `adaptive128_32`             |          — |               — | unstarted                                     |
| `allrgb_audit_layout_four_islands_a0_warm512`              | 1024x2048 | `selected`                   |      0.721 |     0.721-0.721 | 1 completed                                   |
| `allrgb_audit_layout_four_islands_a0_warm512`              | 1024x2048 | `adaptive128_32`             |      1.994 |     1.994-1.994 | 1 completed                                   |
| `allrgb_audit_pixel_lp1.5_q1_warm512`                      | 1024x2048 | `selected`                   |      4.870 |     4.870-4.870 | 1 completed                                   |
| `allrgb_audit_pixel_lp1.5_q1_warm512`                      | 1024x2048 | `tight`                      |          — |               — | 1 growth_timeout; phase limits 90.00-90.00s   |
| `allrgb_audit_graph_k_a1_q1_warm512`                       | 1024x2048 | `selected`                   |     13.709 |   13.709-13.709 | 1 completed                                   |
| `allrgb_audit_graph_k_a1_q1_warm512`                       | 1024x2048 | `adaptive256_32`             |     14.068 |   14.068-14.068 | 1 completed                                   |
| `allrgb_audit_graph_k_a0_q0_warm512`                       | 1024x2048 | `selected`                   |      1.173 |     1.173-1.173 | 1 completed                                   |
| `allrgb_audit_graph_k_a0_q0_warm512`                       | 1024x2048 | `adaptive128_32`             |      3.157 |     3.157-3.157 | 1 completed                                   |
| `allrgb_audit_graph_k43_a1_q0_warm512`                     | 1024x2048 | `selected`                   |      5.041 |     5.041-5.041 | 1 completed                                   |
| `allrgb_audit_graph_k43_a1_q0_warm512`                     | 1024x2048 | `adaptive128_32`             |      6.313 |     6.313-6.313 | 1 completed                                   |
| `allrgb_audit_graph_k43_a2_q1_warm512`                     | 1024x2048 | `selected`                   |      1.614 |     1.614-1.614 | 1 completed                                   |
| `allrgb_audit_graph_k43_a2_q1_warm512`                     | 1024x2048 | `canvas_aabb_int`            |      3.586 |     3.586-3.586 | 1 completed                                   |
| `allrgb_audit_graph_t_a1_q1_warm512`                       | 1024x2048 | `selected`                   |      2.944 |     2.944-2.944 | 1 completed                                   |
| `allrgb_audit_graph_t_a1_q1_warm512`                       | 1024x2048 | `adaptive256_32`             |      4.256 |     4.256-4.256 | 1 completed                                   |
| `allrgb_audit_pixel_lp1.5_q0_warm512`                      | 1024x2048 | `selected`                   |      5.745 |     5.745-5.745 | 1 completed                                   |
| `allrgb_audit_pixel_lp1.5_q0_warm512`                      | 1024x2048 | `tight`                      |     13.942 |   13.942-13.942 | 1 completed                                   |
| `allrgb_audit_graph_k_a2_q0_warm512`                       | 1024x2048 | `selected`                   |      1.045 |     1.045-1.045 | 1 completed                                   |
| `allrgb_audit_graph_k_a2_q0_warm512`                       | 1024x2048 | `canvas_aabb_int`            |      2.705 |     2.705-2.705 | 1 completed                                   |
| `allrgb_audit_layout_diagonal_a0_warm512`                  | 1024x2048 | `selected`                   |      0.719 |     0.719-0.719 | 1 completed                                   |
| `allrgb_audit_layout_diagonal_a0_warm512`                  | 1024x2048 | `adaptive128_32`             |      2.258 |     2.258-2.258 | 1 completed                                   |
| `allrgb_audit_layout_ring_a2_warm512`                      | 1024x2048 | `selected`                   |      2.540 |     2.540-2.540 | 1 completed                                   |
| `allrgb_audit_layout_ring_a2_warm512`                      | 1024x2048 | `canvas_hybrid_scan128`      |      2.719 |     2.719-2.719 | 1 completed                                   |
| `allrgb_audit_layout_ring_a0_warm512`                      | 1024x2048 | `selected`                   |      0.770 |     0.770-0.770 | 1 completed                                   |
| `allrgb_audit_layout_ring_a0_warm512`                      | 1024x2048 | `adaptive128_32`             |      2.004 |     2.004-2.004 | 1 completed                                   |
| `allrgb_audit_graph_c_a0_q1_warm512`                       | 1024x2048 | `selected`                   |      0.991 |     0.991-0.991 | 1 completed                                   |
| `allrgb_audit_graph_c_a0_q1_warm512`                       | 1024x2048 | `adaptive256_32`             |      3.024 |     3.024-3.024 | 1 completed                                   |
| `allrgb_audit_graph_k43_a0_q1_warm512`                     | 1024x2048 | `selected`                   |      1.174 |     1.174-1.174 | 1 completed                                   |
| `allrgb_audit_graph_k43_a0_q1_warm512`                     | 1024x2048 | `adaptive256_32`             |      2.425 |     2.425-2.425 | 1 completed                                   |
| `allrgb_audit_layout_diagonal_a2_warm512`                  | 1024x2048 | `selected`                   |      0.699 |     0.699-0.699 | 1 completed                                   |
| `allrgb_audit_layout_diagonal_a2_warm512`                  | 1024x2048 | `canvas_hybrid_scan128`      |      0.835 |     0.835-0.835 | 1 completed                                   |
| `allrgb_audit_layout_four_islands_a2_warm512`              | 1024x2048 | `selected`                   |      1.463 |     1.463-1.463 | 1 completed                                   |
| `allrgb_audit_layout_four_islands_a2_warm512`              | 1024x2048 | `canvas_hybrid_scan128`      |      1.718 |     1.718-1.718 | 1 completed                                   |
| `allrgb_audit_graph_k52_a0_q0_warm512`                     | 1024x2048 | `selected`                   |      1.089 |     1.089-1.089 | 1 completed                                   |
| `allrgb_audit_graph_k52_a0_q0_warm512`                     | 1024x2048 | `adaptive128_32`             |      2.565 |     2.565-2.565 | 1 completed                                   |
| `allrgb_audit_layout_four_islands_a1_warm512`              | 1024x2048 | `selected`                   |      2.146 |     2.146-2.146 | 1 completed                                   |
| `allrgb_audit_layout_four_islands_a1_warm512`              | 1024x2048 | `adaptive256_32`             |      3.055 |     3.055-3.055 | 1 completed                                   |
| `allrgb_audit_graph_k32_a2_q1_warm512`                     | 1024x2048 | `selected`                   |      1.212 |     1.212-1.212 | 1 completed                                   |
| `allrgb_audit_graph_k32_a2_q1_warm512`                     | 1024x2048 | `canvas_aabb_int`            |      3.863 |     3.863-3.863 | 1 completed                                   |
| `allrgb_audit_layout_two_rings_a2_warm512`                 | 1024x2048 | `selected`                   |      2.531 |     2.531-2.531 | 1 completed                                   |
| `allrgb_audit_layout_two_rings_a2_warm512`                 | 1024x2048 | `canvas_hybrid_scan128`      |      2.629 |     2.629-2.629 | 1 completed                                   |
| `allrgb_audit_graph_k54_a0_q1_warm512`                     | 1024x2048 | `selected`                   |      1.215 |     1.215-1.215 | 1 completed                                   |
| `allrgb_audit_graph_k54_a0_q1_warm512`                     | 1024x2048 | `adaptive256_32`             |      2.193 |     2.193-2.193 | 1 completed                                   |
| `allrgb_audit_graph_k41_a1_q1_warm512`                     | 1024x2048 | `selected`                   |      3.606 |     3.606-3.606 | 1 completed                                   |
| `allrgb_audit_graph_k41_a1_q1_warm512`                     | 1024x2048 | `adaptive256_32`             |      5.539 |     5.539-5.539 | 1 completed                                   |
| `allrgb_audit_graph_c_a1_q0_warm512`                       | 1024x2048 | `selected`                   |      2.211 |     2.211-2.211 | 1 completed                                   |
| `allrgb_audit_graph_c_a1_q0_warm512`                       | 1024x2048 | `adaptive128_32`             |      3.732 |     3.732-3.732 | 1 completed                                   |
| `allrgb_audit_graph_k52_a2_q0_warm512`                     | 1024x2048 | `selected`                   |      3.224 |     3.224-3.224 | 1 completed                                   |
| `allrgb_audit_graph_k52_a2_q0_warm512`                     | 1024x2048 | `canvas_aabb_int`            |      4.694 |     4.694-4.694 | 1 completed                                   |
| `allrgb_audit_layout_two_rings_a0_warm512`                 | 1024x2048 | `selected`                   |      1.452 |     1.452-1.452 | 1 completed                                   |
| `allrgb_audit_layout_two_rings_a0_warm512`                 | 1024x2048 | `adaptive128_32`             |      2.145 |     2.145-2.145 | 1 completed                                   |
| `allrgb_audit_layout_diagonal_a1_warm512`                  | 1024x2048 | `selected`                   |      2.523 |     2.523-2.523 | 1 completed                                   |
| `allrgb_audit_layout_diagonal_a1_warm512`                  | 1024x2048 | `adaptive256_32`             |      3.820 |     3.820-3.820 | 1 completed                                   |
| `allrgb_audit_layout_ring_a1_warm512`                      | 1024x2048 | `selected`                   |      1.456 |     1.456-1.456 | 1 completed                                   |
| `allrgb_audit_layout_ring_a1_warm512`                      | 1024x2048 | `adaptive256_32`             |      3.228 |     3.228-3.228 | 1 completed                                   |
| `allrgb_audit_pixel_lp3_q0_warm512`                        | 1024x2048 | `selected`                   |      3.307 |     3.307-3.307 | 1 completed                                   |
| `allrgb_audit_pixel_lp3_q0_warm512`                        | 1024x2048 | `tight`                      |          — |               — | 1 growth_timeout; phase limits 90.00-90.00s   |
| `allrgb_audit_pixel_lp3_q1_warm512`                        | 1024x2048 | `selected`                   |      4.159 |     4.159-4.159 | 1 completed                                   |
| `allrgb_audit_pixel_lp3_q1_warm512`                        | 1024x2048 | `tight`                      |     66.108 |   66.108-66.108 | 1 completed                                   |
| `allrgb_audit_graph_k54_a2_q1_warm512`                     | 1024x2048 | `selected`                   |      4.752 |     4.752-4.752 | 1 completed                                   |
| `allrgb_audit_graph_k54_a2_q1_warm512`                     | 1024x2048 | `canvas_aabb_int`            |      6.971 |     6.971-6.971 | 1 completed                                   |
| `allrgb_audit_graph_k32_a0_q1_warm512`                     | 1024x2048 | `selected`                   |      1.130 |     1.130-1.130 | 1 completed                                   |
| `allrgb_audit_graph_k32_a0_q1_warm512`                     | 1024x2048 | `adaptive256_32`             |      3.129 |     3.129-3.129 | 1 completed                                   |
| `allrgb_audit_graph_t_a0_q0_warm512`                       | 1024x2048 | `selected`                   |      0.970 |     0.970-0.970 | 1 completed                                   |
| `allrgb_audit_graph_t_a0_q0_warm512`                       | 1024x2048 | `adaptive128_32`             |      2.440 |     2.440-2.440 | 1 completed                                   |
| `allrgb_audit_graph_c_a2_q1_warm512`                       | 1024x2048 | `selected`                   |      1.616 |     1.616-1.616 | 1 completed                                   |
| `allrgb_audit_graph_c_a2_q1_warm512`                       | 1024x2048 | `canvas_aabb_int`            |      3.580 |     3.580-3.580 | 1 completed                                   |
| `allrgb_audit_graph_k41_a2_q0_warm512`                     | 1024x2048 | `selected`                   |      1.618 |     1.618-1.618 | 1 completed                                   |
| `allrgb_audit_graph_k41_a2_q0_warm512`                     | 1024x2048 | `canvas_aabb_int`            |      5.260 |     5.260-5.260 | 1 completed                                   |
| `allrgb_audit_graph_k41_a0_q0_warm512`                     | 1024x2048 | `selected`                   |      0.984 |     0.984-0.984 | 1 completed                                   |
| `allrgb_audit_graph_k41_a0_q0_warm512`                     | 1024x2048 | `adaptive128_32`             |      2.445 |     2.445-2.445 | 1 completed                                   |
| `allrgb_audit_graph_k52_a1_q1_warm512`                     | 1024x2048 | `selected`                   |      5.246 |     5.246-5.246 | 1 completed                                   |
| `allrgb_audit_graph_k52_a1_q1_warm512`                     | 1024x2048 | `adaptive256_32`             |      6.831 |     6.831-6.831 | 1 completed                                   |
| `allrgb_audit_layout_two_rings_a1_warm512`                 | 1024x2048 | `selected`                   |      2.016 |     2.016-2.016 | 1 completed                                   |
| `allrgb_audit_layout_two_rings_a1_warm512`                 | 1024x2048 | `adaptive256_32`             |      3.083 |     3.083-3.083 | 1 completed                                   |
| `allrgb_audit_graph_k32_a1_q0_warm512`                     | 1024x2048 | `selected`                   |      3.531 |     3.531-3.531 | 1 completed                                   |
| `allrgb_audit_graph_k32_a1_q0_warm512`                     | 1024x2048 | `adaptive128_32`             |      5.775 |     5.775-5.775 | 1 completed                                   |
| `allrgb_audit_graph_t_a2_q0_warm512`                       | 1024x2048 | `selected`                   |      1.253 |     1.253-1.253 | 1 completed                                   |
| `allrgb_audit_graph_t_a2_q0_warm512`                       | 1024x2048 | `canvas_aabb_int`            |      2.978 |     2.978-2.978 | 1 completed                                   |
| `allrgb_audit_graph_k54_a1_q0_warm512`                     | 1024x2048 | `selected`                   |      6.727 |     6.727-6.727 | 1 completed                                   |
| `allrgb_audit_graph_k54_a1_q0_warm512`                     | 1024x2048 | `adaptive128_32`             |      7.610 |     7.610-7.610 | 1 completed                                   |
| `allrgb_audit_confirmation_cd2_a0_a_q0`                    | 4096x4096 | `audit_selected`             |      8.892 |     8.708-9.077 | 2 completed                                   |
| `allrgb_audit_confirmation_cd2_a0_a_q0`                    | 4096x4096 | `template4_grid128_box_o128` |      8.166 |     7.869-8.463 | 2 completed                                   |
| `allrgb_audit_confirmation_cd1_a1_mx_q0`                   | 4096x4096 | `audit_selected`             |     12.961 |   12.940-12.983 | 2 completed                                   |
| `allrgb_audit_confirmation_cd1_a1_mx_q0`                   | 4096x4096 | `audit_guard64_tight`        |     12.993 |   12.991-12.996 | 2 completed                                   |
| `allrgb_audit_confirmation_cd2_a1_mn_q1`                   | 4096x4096 | `audit_selected`             |     20.581 |   20.485-20.676 | 2 completed                                   |
| `allrgb_audit_confirmation_cd2_a1_mn_q1`                   | 4096x4096 | `template4_grid256_box_o128` |     16.415 |   16.407-16.424 | 2 completed                                   |
| `allrgb_audit_confirmation_cdinf_a0_a_q0`                  | 4096x4096 | `audit_selected`             |      7.405 |     7.395-7.416 | 2 completed                                   |
| `allrgb_audit_confirmation_cdinf_a0_a_q0`                  | 4096x4096 | `audit_guard128_adaptive`    |      7.220 |     7.177-7.264 | 2 completed                                   |
| `allrgb_audit_canvas_attack_full_checkerboard_a2_q0_cd2`   | 4096x4096 | `audit_selected`             |     12.002 |   11.988-12.015 | 2 completed                                   |
| `allrgb_audit_canvas_attack_full_checkerboard_a2_q0_cd2`   | 4096x4096 | `canvas_hybrid_scan128`      |     12.146 |   12.130-12.162 | 2 completed                                   |
| `allrgb_audit_canvas_attack_full_checkerboard_a2_q0_cd2`   | 4096x4096 | `audit_canvas_tree`          |     11.912 |   11.892-11.931 | 2 completed                                   |
| `allrgb_audit_canvas_attack_full_shell_zipper_a2_q0_cdinf` | 4096x4096 | `audit_selected`             |     29.162 |   29.096-29.228 | 2 completed                                   |
| `allrgb_audit_canvas_attack_full_shell_zipper_a2_q0_cdinf` | 4096x4096 | `canvas_hybrid_scan128`      |     30.120 |   29.705-30.535 | 2 completed                                   |
| `allrgb_audit_canvas_attack_full_shell_zipper_a2_q0_cdinf` | 4096x4096 | `audit_canvas_tree`          |     29.051 |   29.047-29.056 | 2 completed                                   |
| `allrgb_audit_euclid_a0_q0_gf_fcpinf`                      | 1024x2048 | `selected`                   |      1.135 |     1.135-1.135 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q0_gf_fcpinf`                      | 1024x2048 | `template4_grid128_box_o128` |      2.920 |     2.920-2.920 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q0_gf_fcpinf`                      | 1024x2048 | `adaptive128_32`             |      2.768 |     2.768-2.768 | 1 completed                                   |
| `allrgb_audit_euclid_a1_a_q0_ge`                           | 1024x2048 | `selected`                   |      1.761 |     1.761-1.761 | 1 completed                                   |
| `allrgb_audit_euclid_a1_a_q0_ge`                           | 1024x2048 | `template4_grid128_box_o128` |      1.997 |     1.997-1.997 | 1 completed                                   |
| `allrgb_audit_euclid_a1_a_q0_ge`                           | 1024x2048 | `adaptive128_32`             |      2.955 |     2.955-2.955 | 1 completed                                   |
| `allrgb_audit_euclid_a1_x_q0_gf`                           | 1024x2048 | `selected`                   |      1.422 |     1.422-1.422 | 1 completed                                   |
| `allrgb_audit_euclid_a1_x_q0_gf`                           | 1024x2048 | `template4_grid128_box_o128` |      1.685 |     1.685-1.685 | 1 completed                                   |
| `allrgb_audit_euclid_a1_x_q0_gf`                           | 1024x2048 | `adaptive128_32`             |      2.351 |     2.351-2.351 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mr_q1_gf`                          | 1024x2048 | `selected`                   |      1.850 |     1.850-1.850 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mr_q1_gf`                          | 1024x2048 | `template4_grid256_box_o128` |      1.928 |     1.928-1.928 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mr_q1_gf`                          | 1024x2048 | `adaptive256_32`             |      3.043 |     3.043-3.043 | 1 completed                                   |
| `allrgb_audit_euclid_a1_md_q0_gf`                          | 1024x2048 | `selected`                   |      1.869 |     1.869-1.869 | 1 completed                                   |
| `allrgb_audit_euclid_a1_md_q0_gf`                          | 1024x2048 | `template4_grid128_box_o128` |      1.965 |     1.965-1.965 | 1 completed                                   |
| `allrgb_audit_euclid_a1_md_q0_gf`                          | 1024x2048 | `adaptive128_32`             |      3.062 |     3.062-3.062 | 1 completed                                   |
| `allrgb_audit_euclid_a1_md_q0_ge`                          | 1024x2048 | `selected`                   |      5.289 |     5.289-5.289 | 1 completed                                   |
| `allrgb_audit_euclid_a1_md_q0_ge`                          | 1024x2048 | `template4_grid128_box_o128` |      5.231 |     5.231-5.231 | 1 completed                                   |
| `allrgb_audit_euclid_a1_md_q0_ge`                          | 1024x2048 | `adaptive128_32`             |      6.417 |     6.417-6.417 | 1 completed                                   |
| `allrgb_audit_euclid_a1_md_q1_ge`                          | 1024x2048 | `selected`                   |      2.985 |     2.985-2.985 | 1 completed                                   |
| `allrgb_audit_euclid_a1_md_q1_ge`                          | 1024x2048 | `template4_grid256_box_o128` |      4.337 |     4.337-4.337 | 1 completed                                   |
| `allrgb_audit_euclid_a1_md_q1_ge`                          | 1024x2048 | `adaptive256_32`             |      5.128 |     5.128-5.128 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mr_q0_ge`                          | 1024x2048 | `selected`                   |      2.643 |     2.643-2.643 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mr_q0_ge`                          | 1024x2048 | `template4_grid128_box_o128` |      2.672 |     2.672-2.672 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mr_q0_ge`                          | 1024x2048 | `adaptive128_32`             |      3.816 |     3.816-3.816 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mn_q0_gf`                          | 1024x2048 | `selected`                   |      1.573 |     1.573-1.573 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mn_q0_gf`                          | 1024x2048 | `template4_grid128_box_o128` |      2.423 |     2.423-2.423 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mn_q0_gf`                          | 1024x2048 | `adaptive128_32`             |      2.773 |     2.773-2.773 | 1 completed                                   |
| `allrgb_audit_euclid_a1_a_q0_gf`                           | 1024x2048 | `selected`                   |      1.218 |     1.218-1.218 | 1 completed                                   |
| `allrgb_audit_euclid_a1_a_q0_gf`                           | 1024x2048 | `template4_grid128_box_o128` |      3.076 |     3.076-3.076 | 1 completed                                   |
| `allrgb_audit_euclid_a1_a_q0_gf`                           | 1024x2048 | `adaptive128_32`             |      3.069 |     3.069-3.069 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mn_q1_gf`                          | 1024x2048 | `selected`                   |      1.821 |     1.821-1.821 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mn_q1_gf`                          | 1024x2048 | `template4_grid256_box_o128` |      2.046 |     2.046-2.046 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mn_q1_gf`                          | 1024x2048 | `adaptive256_32`             |      2.872 |     2.872-2.872 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q0_ge_fcp0`                        | 1024x2048 | `selected`                   |      1.261 |     1.261-1.261 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q0_ge_fcp0`                        | 1024x2048 | `template4_grid128_box_o128` |      3.102 |     3.102-3.102 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q0_ge_fcp0`                        | 1024x2048 | `adaptive128_32`             |      3.079 |     3.079-3.079 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mx_q0_gf`                          | 1024x2048 | `selected`                   |      3.858 |     3.858-3.858 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mx_q0_gf`                          | 1024x2048 | `template4_grid128_box_o128` |      4.116 |     4.116-4.116 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mx_q0_gf`                          | 1024x2048 | `adaptive128_32`             |      5.266 |     5.266-5.266 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q0_ge_fcp-inf`                     | 1024x2048 | `selected`                   |      1.709 |     1.709-1.709 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q0_ge_fcp-inf`                     | 1024x2048 | `template4_grid128_box_o128` |      1.603 |     1.603-1.603 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q0_ge_fcp-inf`                     | 1024x2048 | `adaptive128_32`             |      2.813 |     2.813-2.813 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mx_q0_ge`                          | 1024x2048 | `selected`                   |      2.117 |     2.117-2.117 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mx_q0_ge`                          | 1024x2048 | `template4_grid128_box_o128` |      3.198 |     3.198-3.198 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mx_q0_ge`                          | 1024x2048 | `adaptive128_32`             |      3.424 |     3.424-3.424 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mr_q0_gf`                          | 1024x2048 | `selected`                   |      1.653 |     1.653-1.653 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mr_q0_gf`                          | 1024x2048 | `template4_grid128_box_o128` |      1.581 |     1.581-1.581 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mr_q0_gf`                          | 1024x2048 | `adaptive128_32`             |      2.767 |     2.767-2.767 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mr_q1_ge`                          | 1024x2048 | `selected`                   |      2.323 |     2.323-2.323 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mr_q1_ge`                          | 1024x2048 | `template4_grid256_box_o128` |      2.478 |     2.478-2.478 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mr_q1_ge`                          | 1024x2048 | `adaptive256_32`             |      3.789 |     3.789-3.789 | 1 completed                                   |
| `allrgb_audit_euclid_a1_a_q1_gf`                           | 1024x2048 | `selected`                   |      1.529 |     1.529-1.529 | 1 completed                                   |
| `allrgb_audit_euclid_a1_a_q1_gf`                           | 1024x2048 | `template4_grid256_box_o128` |      1.966 |     1.966-1.966 | 1 completed                                   |
| `allrgb_audit_euclid_a1_a_q1_gf`                           | 1024x2048 | `adaptive256_32`             |      2.418 |     2.418-2.418 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mn_q1_ge`                          | 1024x2048 | `selected`                   |      4.514 |     4.514-4.514 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mn_q1_ge`                          | 1024x2048 | `template4_grid256_box_o128` |      4.611 |     4.611-4.611 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mn_q1_ge`                          | 1024x2048 | `adaptive256_32`             |      5.278 |     5.278-5.278 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mx_q1_gf`                          | 1024x2048 | `selected`                   |      1.753 |     1.753-1.753 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mx_q1_gf`                          | 1024x2048 | `template4_grid256_box_o128` |      2.804 |     2.804-2.804 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mx_q1_gf`                          | 1024x2048 | `adaptive256_32`             |      3.219 |     3.219-3.219 | 1 completed                                   |
| `allrgb_audit_euclid_a1_a_q1_ge`                           | 1024x2048 | `selected`                   |      1.589 |     1.589-1.589 | 1 completed                                   |
| `allrgb_audit_euclid_a1_a_q1_ge`                           | 1024x2048 | `template4_grid256_box_o128` |      2.865 |     2.865-2.865 | 1 completed                                   |
| `allrgb_audit_euclid_a1_a_q1_ge`                           | 1024x2048 | `adaptive256_32`             |      3.713 |     3.713-3.713 | 1 completed                                   |
| `allrgb_audit_euclid_a1_x_q1_ge`                           | 1024x2048 | `selected`                   |      2.434 |     2.434-2.434 | 1 completed                                   |
| `allrgb_audit_euclid_a1_x_q1_ge`                           | 1024x2048 | `template4_grid256_box_o128` |      2.647 |     2.647-2.647 | 1 completed                                   |
| `allrgb_audit_euclid_a1_x_q1_ge`                           | 1024x2048 | `adaptive256_32`             |      3.725 |     3.725-3.725 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_ge_fcpinf`                      | 1024x2048 | `selected`                   |      0.823 |     0.823-0.823 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_ge_fcpinf`                      | 1024x2048 | `template4_grid256_box_o128` |      0.873 |     0.873-0.873 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_ge_fcpinf`                      | 1024x2048 | `adaptive256_32`             |      2.110 |     2.110-2.110 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q0_gf_fcp-inf`                     | 1024x2048 | `selected`                   |      1.074 |     1.074-1.074 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q0_gf_fcp-inf`                     | 1024x2048 | `template4_grid128_box_o128` |      1.135 |     1.135-1.135 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q0_gf_fcp-inf`                     | 1024x2048 | `adaptive128_32`             |      2.066 |     2.066-2.066 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q0_gf_fcp0`                        | 1024x2048 | `selected`                   |      1.052 |     1.052-1.052 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q0_gf_fcp0`                        | 1024x2048 | `template4_grid128_box_o128` |      1.068 |     1.068-1.068 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q0_gf_fcp0`                        | 1024x2048 | `adaptive128_32`             |      2.189 |     2.189-2.189 | 1 completed                                   |
| `allrgb_audit_euclid_a1_md_q1_gf`                          | 1024x2048 | `selected`                   |      1.841 |     1.841-1.841 | 1 completed                                   |
| `allrgb_audit_euclid_a1_md_q1_gf`                          | 1024x2048 | `template4_grid256_box_o128` |      1.804 |     1.804-1.804 | 1 completed                                   |
| `allrgb_audit_euclid_a1_md_q1_gf`                          | 1024x2048 | `adaptive256_32`             |      3.167 |     3.167-3.167 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_gf_fcp0`                        | 1024x2048 | `selected`                   |      0.897 |     0.897-0.897 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_gf_fcp0`                        | 1024x2048 | `template4_grid256_box_o128` |      1.744 |     1.744-1.744 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_gf_fcp0`                        | 1024x2048 | `adaptive256_32`             |      2.485 |     2.485-2.485 | 1 completed                                   |
| `allrgb_audit_euclid_a1_x_q0_ge`                           | 1024x2048 | `selected`                   |      2.761 |     2.761-2.761 | 1 completed                                   |
| `allrgb_audit_euclid_a1_x_q0_ge`                           | 1024x2048 | `template4_grid128_box_o128` |      2.636 |     2.636-2.636 | 1 completed                                   |
| `allrgb_audit_euclid_a1_x_q0_ge`                           | 1024x2048 | `adaptive128_32`             |      3.755 |     3.755-3.755 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q0_ge_fcpinf`                      | 1024x2048 | `selected`                   |      1.069 |     1.069-1.069 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q0_ge_fcpinf`                      | 1024x2048 | `template4_grid128_box_o128` |      2.230 |     2.230-2.230 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q0_ge_fcpinf`                      | 1024x2048 | `adaptive128_32`             |      2.571 |     2.571-2.571 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_gf_fcpinf`                      | 1024x2048 | `selected`                   |      0.720 |     0.720-0.720 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_gf_fcpinf`                      | 1024x2048 | `template4_grid256_box_o128` |      1.124 |     1.124-1.124 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_gf_fcpinf`                      | 1024x2048 | `adaptive256_32`             |      1.815 |     1.815-1.815 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_gf_fcp-inf`                     | 1024x2048 | `selected`                   |      0.942 |     0.942-0.942 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_gf_fcp-inf`                     | 1024x2048 | `template4_grid256_box_o128` |      2.456 |     2.456-2.456 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_gf_fcp-inf`                     | 1024x2048 | `adaptive256_32`             |      3.019 |     3.019-3.019 | 1 completed                                   |
| `allrgb_audit_euclid_a1_x_q1_gf`                           | 1024x2048 | `selected`                   |      1.334 |     1.334-1.334 | 1 completed                                   |
| `allrgb_audit_euclid_a1_x_q1_gf`                           | 1024x2048 | `template4_grid256_box_o128` |      1.426 |     1.426-1.426 | 1 completed                                   |
| `allrgb_audit_euclid_a1_x_q1_gf`                           | 1024x2048 | `adaptive256_32`             |      2.151 |     2.151-2.151 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mn_q0_ge`                          | 1024x2048 | `selected`                   |      2.294 |     2.294-2.294 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mn_q0_ge`                          | 1024x2048 | `template4_grid128_box_o128` |      4.457 |     4.457-4.457 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mn_q0_ge`                          | 1024x2048 | `adaptive128_32`             |      4.490 |     4.490-4.490 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mx_q1_ge`                          | 1024x2048 | `selected`                   |      2.250 |     2.250-2.250 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mx_q1_ge`                          | 1024x2048 | `template4_grid256_box_o128` |      2.349 |     2.349-2.349 | 1 completed                                   |
| `allrgb_audit_euclid_a1_mx_q1_ge`                          | 1024x2048 | `adaptive256_32`             |      3.412 |     3.412-3.412 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_ge_fcp-inf`                     | 1024x2048 | `selected`                   |      0.950 |     0.950-0.950 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_ge_fcp-inf`                     | 1024x2048 | `template4_grid256_box_o128` |      1.764 |     1.764-1.764 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_ge_fcp-inf`                     | 1024x2048 | `adaptive256_32`             |      2.816 |     2.816-2.816 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_ge_fcp0`                        | 1024x2048 | `selected`                   |      1.012 |     1.012-1.012 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_ge_fcp0`                        | 1024x2048 | `template4_grid256_box_o128` |      1.429 |     1.429-1.429 | 1 completed                                   |
| `allrgb_audit_euclid_a0_q1_ge_fcp0`                        | 1024x2048 | `adaptive256_32`             |      2.228 |     2.228-2.228 | 1 completed                                   |
| `allrgb_audit_known_metricinf_shuffle`                     | 4096x4096 | `selected`                   |    118.962 | 112.564-125.360 | 2 completed                                   |
| `allrgb_audit_known_metricinf_shuffle`                     | 4096x4096 | `audit_guard64_hierarchy`    |     10.096 |    9.608-10.583 | 2 completed                                   |
| `allrgb_audit_known_metricinf_shuffle`                     | 4096x4096 | `audit_guard128_hierarchy`   |     26.843 |   25.797-27.888 | 2 completed                                   |
| `allrgb_audit_known_metricinf_shuffle`                     | 4096x4096 | `grid128_box`                |     17.009 |   16.072-17.946 | 2 completed                                   |
| `allrgb_audit_known_metric1_shuffle`                       | 4096x4096 | `selected`                   |    120.503 | 119.663-121.343 | 2 completed                                   |
| `allrgb_audit_known_metric1_shuffle`                       | 4096x4096 | `audit_guard64_hierarchy`    |     10.955 |   10.619-11.290 | 2 completed                                   |
| `allrgb_audit_known_metric1_shuffle`                       | 4096x4096 | `audit_guard128_hierarchy`   |     41.782 |   41.283-42.282 | 2 completed                                   |
| `allrgb_audit_known_metric1_shuffle`                       | 4096x4096 | `grid128_box`                |     22.210 |   21.167-23.253 | 2 completed                                   |
| `allrgb_audit_known_metricinf_hue`                         | 4096x4096 | `selected`                   |    115.335 | 113.465-117.205 | 2 completed                                   |
| `allrgb_audit_known_metricinf_hue`                         | 4096x4096 | `audit_guard64_hierarchy`    |     10.145 |    9.447-10.843 | 2 completed                                   |
| `allrgb_audit_known_metricinf_hue`                         | 4096x4096 | `audit_guard128_hierarchy`   |     32.325 |   31.738-32.912 | 2 completed                                   |
| `allrgb_audit_known_metricinf_hue`                         | 4096x4096 | `grid128_box`                |     17.359 |   17.293-17.426 | 2 completed                                   |
| `allrgb_audit_known_metric1_hue`                           | 4096x4096 | `selected`                   |    119.339 | 117.952-120.727 | 2 completed                                   |
| `allrgb_audit_known_metric1_hue`                           | 4096x4096 | `audit_guard64_hierarchy`    |     10.383 |   10.366-10.400 | 2 completed                                   |
| `allrgb_audit_known_metric1_hue`                           | 4096x4096 | `audit_guard128_hierarchy`   |     51.119 |   50.640-51.598 | 2 completed                                   |
| `allrgb_audit_known_metric1_hue`                           | 4096x4096 | `grid128_box`                |     18.314 |   18.249-18.378 | 2 completed                                   |
| `allrgb_audit_linf_fallback_a_0`                           | 1024x2048 | `audit_guard128_adaptive`    |      0.964 |     0.964-0.964 | 1 completed                                   |
| `allrgb_audit_linf_fallback_a_0`                           | 1024x2048 | `audit_guard128_tight`       |      0.951 |     0.951-0.951 | 1 completed                                   |
| `allrgb_audit_linf_fallback_a_1`                           | 1024x2048 | `audit_guard128_adaptive`    |      2.906 |     2.906-2.906 | 1 completed                                   |
| `allrgb_audit_linf_fallback_a_1`                           | 1024x2048 | `audit_guard128_tight`       |      4.600 |     4.600-4.600 | 1 completed                                   |
| `allrgb_audit_linf_fallback_mn_0`                          | 1024x2048 | `audit_guard128_adaptive`    |      2.060 |     2.060-2.060 | 1 completed                                   |
| `allrgb_audit_linf_fallback_mn_0`                          | 1024x2048 | `audit_guard128_tight`       |      1.796 |     1.796-1.796 | 1 completed                                   |
| `allrgb_audit_linf_fallback_mn_1`                          | 1024x2048 | `audit_guard128_adaptive`    |      2.664 |     2.664-2.664 | 1 completed                                   |
| `allrgb_audit_linf_fallback_mn_1`                          | 1024x2048 | `audit_guard128_tight`       |      2.492 |     2.492-2.492 | 1 completed                                   |
| `allrgb_audit_linf_fallback_mx_0`                          | 1024x2048 | `audit_guard128_adaptive`    |      1.527 |     1.527-1.527 | 1 completed                                   |
| `allrgb_audit_linf_fallback_mx_0`                          | 1024x2048 | `audit_guard128_tight`       |      1.455 |     1.455-1.455 | 1 completed                                   |
| `allrgb_audit_linf_fallback_mx_1`                          | 1024x2048 | `audit_guard128_adaptive`    |      5.961 |     5.961-5.961 | 1 completed                                   |
| `allrgb_audit_linf_fallback_mx_1`                          | 1024x2048 | `audit_guard128_tight`       |      4.039 |     4.039-4.039 | 1 completed                                   |
| `allrgb_audit_linf_fallback_md_0`                          | 1024x2048 | `audit_guard128_adaptive`    |      1.789 |     1.789-1.789 | 1 completed                                   |
| `allrgb_audit_linf_fallback_md_0`                          | 1024x2048 | `audit_guard128_tight`       |      1.780 |     1.780-1.780 | 1 completed                                   |
| `allrgb_audit_linf_fallback_md_1`                          | 1024x2048 | `audit_guard128_adaptive`    |      3.235 |     3.235-3.235 | 1 completed                                   |
| `allrgb_audit_linf_fallback_md_1`                          | 1024x2048 | `audit_guard128_tight`       |      3.031 |     3.031-3.031 | 1 completed                                   |
| `allrgb_audit_linf_fallback_mr_0`                          | 1024x2048 | `audit_guard128_adaptive`    |      1.863 |     1.863-1.863 | 1 completed                                   |
| `allrgb_audit_linf_fallback_mr_0`                          | 1024x2048 | `audit_guard128_tight`       |      2.026 |     2.026-2.026 | 1 completed                                   |
| `allrgb_audit_linf_fallback_mr_1`                          | 1024x2048 | `audit_guard128_adaptive`    |      2.158 |     2.158-2.158 | 1 completed                                   |
| `allrgb_audit_linf_fallback_mr_1`                          | 1024x2048 | `audit_guard128_tight`       |      2.166 |     2.166-2.166 | 1 completed                                   |
| `allrgb_audit_linf_fallback_x_0`                           | 1024x2048 | `audit_guard128_adaptive`    |      1.109 |     1.109-1.109 | 1 completed                                   |
| `allrgb_audit_linf_fallback_x_0`                           | 1024x2048 | `audit_guard128_tight`       |      1.101 |     1.101-1.101 | 1 completed                                   |
| `allrgb_audit_linf_fallback_x_1`                           | 1024x2048 | `audit_guard128_adaptive`    |      5.089 |     5.089-5.089 | 1 completed                                   |
| `allrgb_audit_linf_fallback_x_1`                           | 1024x2048 | `audit_guard128_tight`       |      3.190 |     3.190-3.190 | 1 completed                                   |
| `allrgb_audit_linf_fallback_mx_full`                       | 4096x4096 | `audit_guard128_adaptive`    |     12.876 |   12.863-12.888 | 2 completed                                   |
| `allrgb_audit_linf_fallback_mx_full`                       | 4096x4096 | `audit_guard128_tight`       |     13.250 |   12.880-13.620 | 2 completed                                   |
| `allrgb_audit_linf_fallback_a_full`                        | 4096x4096 | `audit_guard128_adaptive`    |     11.659 |   11.586-11.731 | 2 completed                                   |
| `allrgb_audit_linf_fallback_a_full`                        | 4096x4096 | `audit_guard128_tight`       |     11.190 |   11.151-11.228 | 2 completed                                   |
| `allrgb_audit_lp_full_a0_q0_cd1.5`                         | 4096x4096 | `selected`                   |    127.514 | 127.514-127.514 | 1 completed                                   |
| `allrgb_audit_lp_full_a0_q0_cd1.5`                         | 4096x4096 | `tight`                      |     41.545 |   41.545-41.545 | 1 completed                                   |
| `allrgb_audit_lp_full_a0_q0_cd1.5`                         | 4096x4096 | `rebuild`                    |     45.600 |   45.600-45.600 | 1 completed                                   |
| `allrgb_audit_lp_full_a0_q1_cd1.5`                         | 4096x4096 | `selected`                   |    125.674 | 125.674-125.674 | 1 completed                                   |
| `allrgb_audit_lp_full_a0_q1_cd1.5`                         | 4096x4096 | `tight`                      |     42.469 |   42.469-42.469 | 1 completed                                   |
| `allrgb_audit_lp_full_a0_q1_cd1.5`                         | 4096x4096 | `rebuild`                    |     42.757 |   42.757-42.757 | 1 completed                                   |
| `allrgb_audit_lp_full_a0_q0_cd3`                           | 4096x4096 | `selected`                   |    123.568 | 123.568-123.568 | 1 completed                                   |
| `allrgb_audit_lp_full_a0_q0_cd3`                           | 4096x4096 | `tight`                      |     39.912 |   39.912-39.912 | 1 completed                                   |
| `allrgb_audit_lp_full_a0_q0_cd3`                           | 4096x4096 | `rebuild`                    |     40.224 |   40.224-40.224 | 1 completed                                   |
| `allrgb_audit_lp_full_a0_q1_cd3`                           | 4096x4096 | `selected`                   |    122.117 | 122.117-122.117 | 1 completed                                   |
| `allrgb_audit_lp_full_a0_q1_cd3`                           | 4096x4096 | `tight`                      |     43.601 |   43.601-43.601 | 1 completed                                   |
| `allrgb_audit_lp_full_a0_q1_cd3`                           | 4096x4096 | `rebuild`                    |     43.890 |   43.890-43.890 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mr_q1`                 | 1024x2048 | `audit_guard128_tight`       |      1.436 |     1.436-1.436 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mr_q1`                 | 1024x2048 | `audit_guard128_adaptive`    |      1.424 |     1.424-1.424 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mr_q1`                 | 1024x2048 | `audit_guard256_adaptive`    |      1.452 |     1.452-1.452 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mr_q1`                 | 1024x2048 | `audit_adaptive256`          |      2.266 |     2.266-2.266 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mr_q1`                   | 1024x2048 | `audit_guard128_tight`       |      1.546 |     1.546-1.546 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mr_q1`                   | 1024x2048 | `audit_guard128_adaptive`    |      1.506 |     1.506-1.506 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mr_q1`                   | 1024x2048 | `audit_guard256_adaptive`    |      1.631 |     1.631-1.631 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mr_q1`                   | 1024x2048 | `audit_adaptive256`          |      2.699 |     2.699-2.699 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_md_q1`                   | 1024x2048 | `audit_guard128_tight`       |      7.818 |     7.818-7.818 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_md_q1`                   | 1024x2048 | `audit_guard128_adaptive`    |      4.493 |     4.493-4.493 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_md_q1`                   | 1024x2048 | `audit_guard256_adaptive`    |      4.888 |     4.888-4.888 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_md_q1`                   | 1024x2048 | `audit_adaptive256`          |      4.968 |     4.968-4.968 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_x_q1`                    | 1024x2048 | `audit_guard128_tight`       |      1.314 |     1.314-1.314 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_x_q1`                    | 1024x2048 | `audit_guard128_adaptive`    |      1.294 |     1.294-1.294 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_x_q1`                    | 1024x2048 | `audit_guard256_adaptive`    |      3.124 |     3.124-3.124 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_x_q1`                    | 1024x2048 | `audit_adaptive256`          |      3.513 |     3.513-3.513 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_x_q0`                    | 1024x2048 | `audit_guard128_tight`       |      1.597 |     1.597-1.597 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_x_q0`                    | 1024x2048 | `audit_guard128_adaptive`    |      1.638 |     1.638-1.638 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_x_q0`                    | 1024x2048 | `audit_guard64_adaptive`     |      1.600 |     1.600-1.600 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_x_q0`                    | 1024x2048 | `audit_adaptive128`          |      2.895 |     2.895-2.895 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a0_a_q1`                  | 1024x2048 | `audit_guard128_tight`       |      0.798 |     0.798-0.798 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a0_a_q1`                  | 1024x2048 | `audit_guard128_adaptive`    |      0.762 |     0.762-0.762 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a0_a_q1`                  | 1024x2048 | `audit_guard256_adaptive`    |      1.088 |     1.088-1.088 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a0_a_q1`                  | 1024x2048 | `audit_adaptive256`          |      1.635 |     1.635-1.635 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mr_q0`                 | 1024x2048 | `audit_guard128_tight`       |      5.156 |     5.156-5.156 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mr_q0`                 | 1024x2048 | `audit_guard128_adaptive`    |      3.661 |     3.661-3.661 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mr_q0`                 | 1024x2048 | `audit_guard64_adaptive`     |      2.332 |     2.332-2.332 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mr_q0`                 | 1024x2048 | `audit_adaptive128`          |      4.202 |     4.202-4.202 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mn_q1`                   | 1024x2048 | `audit_guard128_tight`       |      1.614 |     1.614-1.614 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mn_q1`                   | 1024x2048 | `audit_guard128_adaptive`    |      1.610 |     1.610-1.610 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mn_q1`                   | 1024x2048 | `audit_guard256_adaptive`    |      2.834 |     2.834-2.834 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mn_q1`                   | 1024x2048 | `audit_adaptive256`          |      3.764 |     3.764-3.764 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a0_a_q0`                  | 1024x2048 | `audit_guard128_tight`       |      1.609 |     1.609-1.609 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a0_a_q0`                  | 1024x2048 | `audit_guard128_adaptive`    |      1.404 |     1.404-1.404 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a0_a_q0`                  | 1024x2048 | `audit_guard64_adaptive`     |      0.740 |     0.740-0.740 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a0_a_q0`                  | 1024x2048 | `audit_adaptive128`          |      2.165 |     2.165-2.165 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a0_a_q0`                    | 1024x2048 | `audit_guard128_tight`       |      3.374 |     3.374-3.374 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a0_a_q0`                    | 1024x2048 | `audit_guard128_adaptive`    |      3.408 |     3.408-3.408 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a0_a_q0`                    | 1024x2048 | `audit_guard64_adaptive`     |      1.365 |     1.365-1.365 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a0_a_q0`                    | 1024x2048 | `audit_adaptive128`          |      3.331 |     3.331-3.331 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mx_q0`                 | 1024x2048 | `audit_guard128_tight`       |      1.521 |     1.521-1.521 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mx_q0`                 | 1024x2048 | `audit_guard128_adaptive`    |      1.435 |     1.435-1.435 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mx_q0`                 | 1024x2048 | `audit_guard64_adaptive`     |      1.397 |     1.397-1.397 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mx_q0`                 | 1024x2048 | `audit_adaptive128`          |      2.745 |     2.745-2.745 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_md_q0`                   | 1024x2048 | `audit_guard128_tight`       |      3.799 |     3.799-3.799 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_md_q0`                   | 1024x2048 | `audit_guard128_adaptive`    |      2.743 |     2.743-2.743 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_md_q0`                   | 1024x2048 | `audit_guard64_adaptive`     |      1.864 |     1.864-1.864 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_md_q0`                   | 1024x2048 | `audit_adaptive128`          |      3.314 |     3.314-3.314 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mn_q1`                 | 1024x2048 | `audit_guard128_tight`       |      2.440 |     2.440-2.440 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mn_q1`                 | 1024x2048 | `audit_guard128_adaptive`    |      2.597 |     2.597-2.597 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mn_q1`                 | 1024x2048 | `audit_guard256_adaptive`    |      3.597 |     3.597-3.597 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mn_q1`                 | 1024x2048 | `audit_adaptive256`          |      4.485 |     4.485-4.485 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_x_q1`                  | 1024x2048 | `audit_guard128_tight`       |      1.755 |     1.755-1.755 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_x_q1`                  | 1024x2048 | `audit_guard128_adaptive`    |      1.837 |     1.837-1.837 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_x_q1`                  | 1024x2048 | `audit_guard256_adaptive`    |      1.839 |     1.839-1.839 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_x_q1`                  | 1024x2048 | `audit_adaptive256`          |      2.885 |     2.885-2.885 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_a_q1`                  | 1024x2048 | `audit_guard128_tight`       |      1.751 |     1.751-1.751 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_a_q1`                  | 1024x2048 | `audit_guard128_adaptive`    |      1.447 |     1.447-1.447 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_a_q1`                  | 1024x2048 | `audit_guard256_adaptive`    |      1.476 |     1.476-1.476 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_a_q1`                  | 1024x2048 | `audit_adaptive256`          |      2.447 |     2.447-2.447 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mn_q0`                 | 1024x2048 | `audit_guard128_tight`       |      1.391 |     1.391-1.391 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mn_q0`                 | 1024x2048 | `audit_guard128_adaptive`    |      1.619 |     1.619-1.619 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mn_q0`                 | 1024x2048 | `audit_guard64_adaptive`     |      1.501 |     1.501-1.501 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mn_q0`                 | 1024x2048 | `audit_adaptive128`          |      2.710 |     2.710-2.710 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mx_q1`                 | 1024x2048 | `audit_guard128_tight`       |      1.352 |     1.352-1.352 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mx_q1`                 | 1024x2048 | `audit_guard128_adaptive`    |      1.502 |     1.502-1.502 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mx_q1`                 | 1024x2048 | `audit_guard256_adaptive`    |      1.842 |     1.842-1.842 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_mx_q1`                 | 1024x2048 | `audit_adaptive256`          |      2.856 |     2.856-2.856 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a0_a_q1`                    | 1024x2048 | `audit_guard128_tight`       |      0.880 |     0.880-0.880 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a0_a_q1`                    | 1024x2048 | `audit_guard128_adaptive`    |      0.874 |     0.874-0.874 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a0_a_q1`                    | 1024x2048 | `audit_guard256_adaptive`    |      0.925 |     0.925-0.925 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a0_a_q1`                    | 1024x2048 | `audit_adaptive256`          |      2.277 |     2.277-2.277 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_x_q0`                  | 1024x2048 | `audit_guard128_tight`       |      3.847 |     3.847-3.847 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_x_q0`                  | 1024x2048 | `audit_guard128_adaptive`    |      3.061 |     3.061-3.061 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_x_q0`                  | 1024x2048 | `audit_guard64_adaptive`     |      1.383 |     1.383-1.383 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_x_q0`                  | 1024x2048 | `audit_adaptive128`          |      2.910 |     2.910-2.910 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_a_q0`                  | 1024x2048 | `audit_guard128_tight`       |      2.183 |     2.183-2.183 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_a_q0`                  | 1024x2048 | `audit_guard128_adaptive`    |      2.051 |     2.051-2.051 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_a_q0`                  | 1024x2048 | `audit_guard64_adaptive`     |      2.110 |     2.110-2.110 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_a_q0`                  | 1024x2048 | `audit_adaptive128`          |      3.196 |     3.196-3.196 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mx_q0`                   | 1024x2048 | `audit_guard128_tight`       |      6.776 |     6.776-6.776 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mx_q0`                   | 1024x2048 | `audit_guard128_adaptive`    |      4.708 |     4.708-4.708 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mx_q0`                   | 1024x2048 | `audit_guard64_adaptive`     |      2.302 |     2.302-2.302 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mx_q0`                   | 1024x2048 | `audit_adaptive128`          |      4.451 |     4.451-4.451 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mx_q1`                   | 1024x2048 | `audit_guard128_tight`       |      1.631 |     1.631-1.631 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mx_q1`                   | 1024x2048 | `audit_guard128_adaptive`    |      1.652 |     1.652-1.652 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mx_q1`                   | 1024x2048 | `audit_guard256_adaptive`    |      3.390 |     3.390-3.390 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mx_q1`                   | 1024x2048 | `audit_adaptive256`          |      3.698 |     3.698-3.698 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_md_q0`                 | 1024x2048 | `audit_guard128_tight`       |      2.462 |     2.462-2.462 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_md_q0`                 | 1024x2048 | `audit_guard128_adaptive`    |      2.136 |     2.136-2.136 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_md_q0`                 | 1024x2048 | `audit_guard64_adaptive`     |      1.759 |     1.759-1.759 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_md_q0`                 | 1024x2048 | `audit_adaptive128`          |      2.876 |     2.876-2.876 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mr_q0`                   | 1024x2048 | `audit_guard128_tight`       |      5.480 |     5.480-5.480 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mr_q0`                   | 1024x2048 | `audit_guard128_adaptive`    |      3.664 |     3.664-3.664 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mr_q0`                   | 1024x2048 | `audit_guard64_adaptive`     |      3.447 |     3.447-3.447 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mr_q0`                   | 1024x2048 | `audit_adaptive128`          |      4.841 |     4.841-4.841 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_a_q1`                    | 1024x2048 | `audit_guard128_tight`       |      1.816 |     1.816-1.816 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_a_q1`                    | 1024x2048 | `audit_guard128_adaptive`    |      1.634 |     1.634-1.634 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_a_q1`                    | 1024x2048 | `audit_guard256_adaptive`    |      2.366 |     2.366-2.366 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_a_q1`                    | 1024x2048 | `audit_adaptive256`          |      2.655 |     2.655-2.655 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_md_q1`                 | 1024x2048 | `audit_guard128_tight`       |      2.111 |     2.111-2.111 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_md_q1`                 | 1024x2048 | `audit_guard128_adaptive`    |      2.413 |     2.413-2.413 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_md_q1`                 | 1024x2048 | `audit_guard256_adaptive`    |      2.199 |     2.199-2.199 | 1 completed                                   |
| `allrgb_audit_adaptive_metricinf_a1_md_q1`                 | 1024x2048 | `audit_adaptive256`          |      3.292 |     3.292-3.292 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_a_q0`                    | 1024x2048 | `audit_guard128_tight`       |      3.481 |     3.481-3.481 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_a_q0`                    | 1024x2048 | `audit_guard128_adaptive`    |      3.181 |     3.181-3.181 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_a_q0`                    | 1024x2048 | `audit_guard64_adaptive`     |      2.686 |     2.686-2.686 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_a_q0`                    | 1024x2048 | `audit_adaptive128`          |      3.982 |     3.982-3.982 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mn_q0`                   | 1024x2048 | `audit_guard128_tight`       |      2.961 |     2.961-2.961 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mn_q0`                   | 1024x2048 | `audit_guard128_adaptive`    |      2.199 |     2.199-2.199 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mn_q0`                   | 1024x2048 | `audit_guard64_adaptive`     |      1.609 |     1.609-1.609 | 1 completed                                   |
| `allrgb_audit_adaptive_metric1_a1_mn_q0`                   | 1024x2048 | `audit_adaptive128`          |      3.041 |     3.041-3.041 | 1 completed                                   |
| `allrgb_audit_additive_metric1_order0`                     | 1024x2048 | `selected`                   |     10.564 |   10.564-10.564 | 1 completed                                   |
| `allrgb_audit_additive_metric1_order0`                     | 1024x2048 | `grid512_box`                |      4.395 |     4.395-4.395 | 1 completed                                   |
| `allrgb_audit_additive_metric1_order0`                     | 1024x2048 | `audit_spreadguard128`       |      4.520 |     4.520-4.520 | 1 completed                                   |
| `allrgb_audit_additive_metric1_order0`                     | 1024x2048 | `audit_spreadguard512`       |      4.066 |     4.066-4.066 | 1 completed                                   |
| `allrgb_audit_additive_metric1_order1`                     | 1024x2048 | `selected`                   |      2.787 |     2.787-2.787 | 1 completed                                   |
| `allrgb_audit_additive_metric1_order1`                     | 1024x2048 | `grid512_box`                |      1.275 |     1.275-1.275 | 1 completed                                   |
| `allrgb_audit_additive_metric1_order1`                     | 1024x2048 | `audit_spreadguard128`       |      1.332 |     1.332-1.332 | 1 completed                                   |
| `allrgb_audit_additive_metric1_order1`                     | 1024x2048 | `audit_spreadguard512`       |      1.100 |     1.100-1.100 | 1 completed                                   |
| `allrgb_audit_additive_metric1_order2`                     | 1024x2048 | `selected`                   |     10.511 |   10.511-10.511 | 1 completed                                   |
| `allrgb_audit_additive_metric1_order2`                     | 1024x2048 | `grid512_box`                |      4.381 |     4.381-4.381 | 1 completed                                   |
| `allrgb_audit_additive_metric1_order2`                     | 1024x2048 | `audit_spreadguard128`       |      4.432 |     4.432-4.432 | 1 completed                                   |
| `allrgb_audit_additive_metric1_order2`                     | 1024x2048 | `audit_spreadguard512`       |      3.982 |     3.982-3.982 | 1 completed                                   |
| `allrgb_audit_additive_metric1_order3`                     | 1024x2048 | `selected`                   |      4.080 |     4.080-4.080 | 1 completed                                   |
| `allrgb_audit_additive_metric1_order3`                     | 1024x2048 | `grid512_box`                |      1.621 |     1.621-1.621 | 1 completed                                   |
| `allrgb_audit_additive_metric1_order3`                     | 1024x2048 | `audit_spreadguard128`       |      1.882 |     1.882-1.882 | 1 completed                                   |
| `allrgb_audit_additive_metric1_order3`                     | 1024x2048 | `audit_spreadguard512`       |      1.435 |     1.435-1.435 | 1 completed                                   |
| `allrgb_audit_additive_metricinf_order0`                   | 1024x2048 | `selected`                   |      9.156 |     9.156-9.156 | 1 completed                                   |
| `allrgb_audit_additive_metricinf_order0`                   | 1024x2048 | `grid512_box`                |      3.837 |     3.837-3.837 | 1 completed                                   |
| `allrgb_audit_additive_metricinf_order0`                   | 1024x2048 | `audit_spreadguard128`       |      4.100 |     4.100-4.100 | 1 completed                                   |
| `allrgb_audit_additive_metricinf_order0`                   | 1024x2048 | `audit_spreadguard512`       |      3.602 |     3.602-3.602 | 1 completed                                   |
| `allrgb_audit_additive_metricinf_order1`                   | 1024x2048 | `selected`                   |      2.682 |     2.682-2.682 | 1 completed                                   |
| `allrgb_audit_additive_metricinf_order1`                   | 1024x2048 | `grid512_box`                |      1.114 |     1.114-1.114 | 1 completed                                   |
| `allrgb_audit_additive_metricinf_order1`                   | 1024x2048 | `audit_spreadguard128`       |      1.152 |     1.152-1.152 | 1 completed                                   |
| `allrgb_audit_additive_metricinf_order1`                   | 1024x2048 | `audit_spreadguard512`       |      1.002 |     1.002-1.002 | 1 completed                                   |
| `allrgb_audit_additive_metricinf_order2`                   | 1024x2048 | `selected`                   |      9.969 |     9.969-9.969 | 1 completed                                   |
| `allrgb_audit_additive_metricinf_order2`                   | 1024x2048 | `grid512_box`                |      3.946 |     3.946-3.946 | 1 completed                                   |
| `allrgb_audit_additive_metricinf_order2`                   | 1024x2048 | `audit_spreadguard128`       |      4.616 |     4.616-4.616 | 1 completed                                   |
| `allrgb_audit_additive_metricinf_order2`                   | 1024x2048 | `audit_spreadguard512`       |      3.713 |     3.713-3.713 | 1 completed                                   |
| `allrgb_audit_additive_metricinf_order3`                   | 1024x2048 | `selected`                   |      3.993 |     3.993-3.993 | 1 completed                                   |
| `allrgb_audit_additive_metricinf_order3`                   | 1024x2048 | `grid512_box`                |      1.412 |     1.412-1.412 | 1 completed                                   |
| `allrgb_audit_additive_metricinf_order3`                   | 1024x2048 | `audit_spreadguard128`       |      1.641 |     1.641-1.641 | 1 completed                                   |
| `allrgb_audit_additive_metricinf_order3`                   | 1024x2048 | `audit_spreadguard512`       |      1.337 |     1.337-1.337 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a0_q0_order3`              | 4096x4096 | `audit_guard64_adaptive`     |      9.565 |     9.565-9.565 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a0_q0_order3`              | 4096x4096 | `audit_guard128_adaptive`    |     17.987 |   17.987-17.987 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a0_q0_order3`              | 4096x4096 | `audit_guard128_tight`       |     18.383 |   18.383-18.383 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a0_q0_order3`              | 4096x4096 | `grid128_box`                |     14.503 |   14.503-14.503 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a1_mn_q1`                    | 4096x4096 | `selected`                   |          — |               — | 1 growth_timeout; phase limits 360.00-360.00s |
| `allrgb_audit_metric_full_cd1_a1_mn_q1`                    | 4096x4096 | `audit_guard128_adaptive`    |    216.948 | 216.948-216.948 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a1_mn_q1`                    | 4096x4096 | `audit_guard256_adaptive`    |    208.156 | 208.156-208.156 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a1_mn_q1`                    | 4096x4096 | `audit_guard128_tight`       |    339.757 | 339.757-339.757 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a1_md_q1`                    | 4096x4096 | `selected`                   |     88.153 |   88.153-88.153 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a1_md_q1`                    | 4096x4096 | `audit_guard128_adaptive`    |     26.177 |   26.177-26.177 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a1_md_q1`                    | 4096x4096 | `audit_guard256_adaptive`    |     29.602 |   29.602-29.602 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a1_md_q1`                    | 4096x4096 | `audit_guard128_tight`       |     32.325 |   32.325-32.325 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a2_q1_j1e-09`              | 4096x4096 | `selected`                   |    113.421 | 113.421-113.421 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a2_q1_j1e-09`              | 4096x4096 | `grid512_box`                |     51.854 |   51.854-51.854 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a2_q1_j1e-09`              | 4096x4096 | `audit_spreadguard128`       |    299.881 | 299.881-299.881 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a2_q1_j1e-09`              | 4096x4096 | `audit_spreadguard512`       |     46.235 |   46.235-46.235 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a0_q1`                       | 4096x4096 | `selected`                   |    116.599 | 116.599-116.599 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a0_q1`                       | 4096x4096 | `audit_guard128_adaptive`    |      9.691 |     9.691-9.691 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a0_q1`                       | 4096x4096 | `audit_guard256_adaptive`    |     14.913 |   14.913-14.913 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a0_q1`                       | 4096x4096 | `audit_guard128_tight`       |      9.661 |     9.661-9.661 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a1_mx_q1`                  | 4096x4096 | `selected`                   |    109.026 | 109.026-109.026 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a1_mx_q1`                  | 4096x4096 | `audit_guard128_adaptive`    |    129.564 | 129.564-129.564 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a1_mx_q1`                  | 4096x4096 | `audit_guard256_adaptive`    |    132.194 | 132.194-132.194 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a1_mx_q1`                  | 4096x4096 | `audit_guard128_tight`       |     36.511 |   36.511-36.511 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a2_q1_j1e-09`                | 4096x4096 | `selected`                   |    126.794 | 126.794-126.794 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a2_q1_j1e-09`                | 4096x4096 | `grid512_box`                |     53.915 |   53.915-53.915 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a2_q1_j1e-09`                | 4096x4096 | `audit_spreadguard128`       |    345.020 | 345.020-345.020 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a2_q1_j1e-09`                | 4096x4096 | `audit_spreadguard512`       |     48.875 |   48.875-48.875 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a1_mx_q0`                    | 4096x4096 | `selected`                   |     41.092 |   41.092-41.092 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a1_mx_q0`                    | 4096x4096 | `audit_guard64_adaptive`     |     13.306 |   13.306-13.306 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a1_mx_q0`                    | 4096x4096 | `audit_guard128_adaptive`    |     24.604 |   24.604-24.604 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a1_mx_q0`                    | 4096x4096 | `audit_guard128_tight`       |     28.534 |   28.534-28.534 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a0_q1`                     | 4096x4096 | `selected`                   |    119.142 | 119.142-119.142 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a0_q1`                     | 4096x4096 | `audit_guard128_adaptive`    |      9.646 |     9.646-9.646 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a0_q1`                     | 4096x4096 | `audit_guard256_adaptive`    |     15.018 |   15.018-15.018 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a0_q1`                     | 4096x4096 | `audit_guard128_tight`       |      9.845 |     9.845-9.845 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a1_mn_q1`                  | 4096x4096 | `selected`                   |    145.245 | 145.245-145.245 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a1_mn_q1`                  | 4096x4096 | `audit_guard128_adaptive`    |    220.357 | 220.357-220.357 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a1_mn_q1`                  | 4096x4096 | `audit_guard256_adaptive`    |    207.513 | 207.513-207.513 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a1_mn_q1`                  | 4096x4096 | `audit_guard128_tight`       |     46.489 |   46.489-46.489 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a0_q0_order3`                | 4096x4096 | `audit_guard64_adaptive`     |     10.258 |   10.258-10.258 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a0_q0_order3`                | 4096x4096 | `audit_guard128_adaptive`    |     22.475 |   22.475-22.475 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a0_q0_order3`                | 4096x4096 | `audit_guard128_tight`       |     22.460 |   22.460-22.460 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a0_q0_order3`                | 4096x4096 | `grid128_box`                |     17.679 |   17.679-17.679 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a0_q0_order0`                | 4096x4096 | `audit_guard64_adaptive`     |     10.249 |   10.249-10.249 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a0_q0_order0`                | 4096x4096 | `audit_guard128_adaptive`    |     22.338 |   22.338-22.338 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a0_q0_order0`                | 4096x4096 | `audit_guard128_tight`       |     22.312 |   22.312-22.312 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a0_q0_order0`                | 4096x4096 | `grid128_box`                |     17.580 |   17.580-17.580 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a2_q1_j0`                    | 4096x4096 | `selected`                   |    127.394 | 127.394-127.394 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a2_q1_j0`                    | 4096x4096 | `grid512_box`                |     54.050 |   54.050-54.050 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a2_q1_j0`                    | 4096x4096 | `audit_spreadguard128`       |    355.332 | 355.332-355.332 | 1 completed                                   |
| `allrgb_audit_metric_full_cd1_a2_q1_j0`                    | 4096x4096 | `audit_spreadguard512`       |     51.262 |   51.262-51.262 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a1_x_q0`                   | 4096x4096 | `selected`                   |     37.415 |   37.415-37.415 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a1_x_q0`                   | 4096x4096 | `audit_guard64_adaptive`     |     11.639 |   11.639-11.639 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a1_x_q0`                   | 4096x4096 | `audit_guard128_adaptive`    |     20.850 |   20.850-20.850 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a1_x_q0`                   | 4096x4096 | `audit_guard128_tight`       |     24.087 |   24.087-24.087 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a0_q0_order0`              | 4096x4096 | `audit_guard64_adaptive`     |      9.186 |     9.186-9.186 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a0_q0_order0`              | 4096x4096 | `audit_guard128_adaptive`    |     17.874 |   17.874-17.874 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a0_q0_order0`              | 4096x4096 | `audit_guard128_tight`       |     18.217 |   18.217-18.217 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a0_q0_order0`              | 4096x4096 | `grid128_box`                |     14.450 |   14.450-14.450 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a2_q1_j0`                  | 4096x4096 | `selected`                   |    112.623 | 112.623-112.623 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a2_q1_j0`                  | 4096x4096 | `grid512_box`                |     49.412 |   49.412-49.412 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a2_q1_j0`                  | 4096x4096 | `audit_spreadguard128`       |    290.941 | 290.941-290.941 | 1 completed                                   |
| `allrgb_audit_metric_full_cdinf_a2_q1_j0`                  | 4096x4096 | `audit_spreadguard512`       |     48.795 |   48.795-48.795 | 1 completed                                   |
| `allrgb_audit_metric3_a0_a_q1`                             | 1024x2048 | `selected`                   |      4.375 |     4.375-4.375 | 1 completed                                   |
| `allrgb_audit_metric3_a0_a_q1`                             | 1024x2048 | `tight`                      |      3.736 |     3.736-3.736 | 1 completed                                   |
| `allrgb_audit_metric3_a1_mn_q0`                            | 1024x2048 | `selected`                   |      7.054 |     7.054-7.054 | 1 completed                                   |
| `allrgb_audit_metric3_a1_mn_q0`                            | 1024x2048 | `rebuild`                    |      7.030 |     7.030-7.030 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mr_q1`                          | 1024x2048 | `selected`                   |      4.843 |     4.843-4.843 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mr_q1`                          | 1024x2048 | `audit_guard128_hierarchy`   |      1.406 |     1.406-1.406 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mr_q1`                          | 1024x2048 | `audit_guard128_tight`       |      1.434 |     1.434-1.434 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mr_q1`                          | 1024x2048 | `grid128_box`                |      2.779 |     2.779-2.779 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mr_q1`                            | 1024x2048 | `selected`                   |      5.522 |     5.522-5.522 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mr_q1`                            | 1024x2048 | `audit_guard128_hierarchy`   |      1.547 |     1.547-1.547 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mr_q1`                            | 1024x2048 | `audit_guard128_tight`       |      1.546 |     1.546-1.546 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mr_q1`                            | 1024x2048 | `grid128_box`                |      4.618 |     4.618-4.618 | 1 completed                                   |
| `allrgb_audit_metric1_a1_md_q1`                            | 1024x2048 | `selected`                   |     13.136 |   13.136-13.136 | 1 completed                                   |
| `allrgb_audit_metric1_a1_md_q1`                            | 1024x2048 | `audit_guard128_hierarchy`   |      8.329 |     8.329-8.329 | 1 completed                                   |
| `allrgb_audit_metric1_a1_md_q1`                            | 1024x2048 | `audit_guard128_tight`       |      8.641 |     8.641-8.641 | 1 completed                                   |
| `allrgb_audit_metric1_a1_md_q1`                            | 1024x2048 | `grid128_box`                |     65.493 |   65.493-65.493 | 1 completed                                   |
| `allrgb_audit_metric1_a1_x_q1`                             | 1024x2048 | `selected`                   |      4.488 |     4.488-4.488 | 1 completed                                   |
| `allrgb_audit_metric1_a1_x_q1`                             | 1024x2048 | `audit_guard128_hierarchy`   |      1.335 |     1.335-1.335 | 1 completed                                   |
| `allrgb_audit_metric1_a1_x_q1`                             | 1024x2048 | `audit_guard128_tight`       |      1.350 |     1.350-1.350 | 1 completed                                   |
| `allrgb_audit_metric1_a1_x_q1`                             | 1024x2048 | `grid128_box`                |      1.464 |     1.464-1.464 | 1 completed                                   |
| `allrgb_audit_metric1.5_a1_a_q0`                           | 1024x2048 | `selected`                   |      5.650 |     5.650-5.650 | 1 completed                                   |
| `allrgb_audit_metric1.5_a1_a_q0`                           | 1024x2048 | `rebuild`                    |      5.862 |     5.862-5.862 | 1 completed                                   |
| `allrgb_audit_metric1.5_a1_a_q1`                           | 1024x2048 | `selected`                   |      7.518 |     7.518-7.518 | 1 completed                                   |
| `allrgb_audit_metric1.5_a1_a_q1`                           | 1024x2048 | `rebuild`                    |      7.580 |     7.580-7.580 | 1 completed                                   |
| `allrgb_audit_metric3_a1_a_q0`                             | 1024x2048 | `selected`                   |      9.215 |     9.215-9.215 | 1 completed                                   |
| `allrgb_audit_metric3_a1_a_q0`                             | 1024x2048 | `rebuild`                    |      8.941 |     8.941-8.941 | 1 completed                                   |
| `allrgb_audit_metric3_a1_a_q1`                             | 1024x2048 | `selected`                   |      8.532 |     8.532-8.532 | 1 completed                                   |
| `allrgb_audit_metric3_a1_a_q1`                             | 1024x2048 | `rebuild`                    |      8.515 |     8.515-8.515 | 1 completed                                   |
| `allrgb_audit_metric1_a1_x_q0`                             | 1024x2048 | `selected`                   |      5.142 |     5.142-5.142 | 1 completed                                   |
| `allrgb_audit_metric1_a1_x_q0`                             | 1024x2048 | `audit_guard128_hierarchy`   |      1.589 |     1.589-1.589 | 1 completed                                   |
| `allrgb_audit_metric1_a1_x_q0`                             | 1024x2048 | `audit_guard128_tight`       |      1.612 |     1.612-1.612 | 1 completed                                   |
| `allrgb_audit_metric1_a1_x_q0`                             | 1024x2048 | `grid128_box`                |      3.768 |     3.768-3.768 | 1 completed                                   |
| `allrgb_audit_metricinf_a0_a_q1`                           | 1024x2048 | `selected`                   |      2.747 |     2.747-2.747 | 1 completed                                   |
| `allrgb_audit_metricinf_a0_a_q1`                           | 1024x2048 | `audit_guard128_hierarchy`   |      0.758 |     0.758-0.758 | 1 completed                                   |
| `allrgb_audit_metricinf_a0_a_q1`                           | 1024x2048 | `audit_guard128_tight`       |      0.781 |     0.781-0.781 | 1 completed                                   |
| `allrgb_audit_metricinf_a0_a_q1`                           | 1024x2048 | `grid128_box`                |      0.742 |     0.742-0.742 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mr_q0`                          | 1024x2048 | `selected`                   |      7.358 |     7.358-7.358 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mr_q0`                          | 1024x2048 | `audit_guard128_hierarchy`   |      6.888 |     6.888-6.888 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mr_q0`                          | 1024x2048 | `audit_guard128_tight`       |      5.027 |     5.027-5.027 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mr_q0`                          | 1024x2048 | `grid128_box`                |      3.725 |     3.725-3.725 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mn_q1`                            | 1024x2048 | `selected`                   |      5.512 |     5.512-5.512 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mn_q1`                            | 1024x2048 | `audit_guard128_hierarchy`   |      1.727 |     1.727-1.727 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mn_q1`                            | 1024x2048 | `audit_guard128_tight`       |      1.663 |     1.663-1.663 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mn_q1`                            | 1024x2048 | `grid128_box`                |      1.931 |     1.931-1.931 | 1 completed                                   |
| `allrgb_audit_metricinf_a0_a_q0`                           | 1024x2048 | `selected`                   |      3.429 |     3.429-3.429 | 1 completed                                   |
| `allrgb_audit_metricinf_a0_a_q0`                           | 1024x2048 | `audit_guard128_hierarchy`   |      1.863 |     1.863-1.863 | 1 completed                                   |
| `allrgb_audit_metricinf_a0_a_q0`                           | 1024x2048 | `audit_guard128_tight`       |      1.628 |     1.628-1.628 | 1 completed                                   |
| `allrgb_audit_metricinf_a0_a_q0`                           | 1024x2048 | `grid128_box`                |      1.030 |     1.030-1.030 | 1 completed                                   |
| `allrgb_audit_metric1.5_a1_mn_q1`                          | 1024x2048 | `selected`                   |      7.601 |     7.601-7.601 | 1 completed                                   |
| `allrgb_audit_metric1.5_a1_mn_q1`                          | 1024x2048 | `rebuild`                    |      7.713 |     7.713-7.713 | 1 completed                                   |
| `allrgb_audit_metric1_a0_a_q0`                             | 1024x2048 | `selected`                   |      9.742 |     9.742-9.742 | 1 completed                                   |
| `allrgb_audit_metric1_a0_a_q0`                             | 1024x2048 | `audit_guard128_hierarchy`   |      4.115 |     4.115-4.115 | 1 completed                                   |
| `allrgb_audit_metric1_a0_a_q0`                             | 1024x2048 | `audit_guard128_tight`       |      3.310 |     3.310-3.310 | 1 completed                                   |
| `allrgb_audit_metric1_a0_a_q0`                             | 1024x2048 | `grid128_box`                |      4.023 |     4.023-4.023 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mx_q0`                          | 1024x2048 | `selected`                   |      4.789 |     4.789-4.789 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mx_q0`                          | 1024x2048 | `audit_guard128_hierarchy`   |      1.427 |     1.427-1.427 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mx_q0`                          | 1024x2048 | `audit_guard128_tight`       |      1.449 |     1.449-1.449 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mx_q0`                          | 1024x2048 | `grid128_box`                |      1.149 |     1.149-1.149 | 1 completed                                   |
| `allrgb_audit_metric3_a1_mn_q1`                            | 1024x2048 | `selected`                   |      7.337 |     7.337-7.337 | 1 completed                                   |
| `allrgb_audit_metric3_a1_mn_q1`                            | 1024x2048 | `rebuild`                    |      7.337 |     7.337-7.337 | 1 completed                                   |
| `allrgb_audit_metric1_a1_md_q0`                            | 1024x2048 | `selected`                   |      5.483 |     5.483-5.483 | 1 completed                                   |
| `allrgb_audit_metric1_a1_md_q0`                            | 1024x2048 | `audit_guard128_hierarchy`   |      5.090 |     5.090-5.090 | 1 completed                                   |
| `allrgb_audit_metric1_a1_md_q0`                            | 1024x2048 | `audit_guard128_tight`       |      3.880 |     3.880-3.880 | 1 completed                                   |
| `allrgb_audit_metric1_a1_md_q0`                            | 1024x2048 | `grid128_box`                |      2.675 |     2.675-2.675 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mn_q1`                          | 1024x2048 | `selected`                   |      8.786 |     8.786-8.786 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mn_q1`                          | 1024x2048 | `audit_guard128_hierarchy`   |      2.534 |     2.534-2.534 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mn_q1`                          | 1024x2048 | `audit_guard128_tight`       |      2.571 |     2.571-2.571 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mn_q1`                          | 1024x2048 | `grid128_box`                |      5.598 |     5.598-5.598 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_x_q1`                           | 1024x2048 | `selected`                   |      7.310 |     7.310-7.310 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_x_q1`                           | 1024x2048 | `audit_guard128_hierarchy`   |      1.690 |     1.690-1.690 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_x_q1`                           | 1024x2048 | `audit_guard128_tight`       |      1.740 |     1.740-1.740 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_x_q1`                           | 1024x2048 | `grid128_box`                |      4.180 |     4.180-4.180 | 1 completed                                   |
| `allrgb_audit_metric1.5_a0_a_q0`                           | 1024x2048 | `selected`                   |      4.745 |     4.745-4.745 | 1 completed                                   |
| `allrgb_audit_metric1.5_a0_a_q0`                           | 1024x2048 | `tight`                      |      4.007 |     4.007-4.007 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_a_q1`                           | 1024x2048 | `selected`                   |      4.754 |     4.754-4.754 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_a_q1`                           | 1024x2048 | `audit_guard128_hierarchy`   |      1.663 |     1.663-1.663 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_a_q1`                           | 1024x2048 | `audit_guard128_tight`       |      1.750 |     1.750-1.750 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_a_q1`                           | 1024x2048 | `grid128_box`                |      5.512 |     5.512-5.512 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mn_q0`                          | 1024x2048 | `selected`                   |      4.596 |     4.596-4.596 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mn_q0`                          | 1024x2048 | `audit_guard128_hierarchy`   |      1.356 |     1.356-1.356 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mn_q0`                          | 1024x2048 | `audit_guard128_tight`       |      1.386 |     1.386-1.386 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mn_q0`                          | 1024x2048 | `grid128_box`                |      2.695 |     2.695-2.695 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mx_q1`                          | 1024x2048 | `selected`                   |      5.462 |     5.462-5.462 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mx_q1`                          | 1024x2048 | `audit_guard128_hierarchy`   |      1.329 |     1.329-1.329 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mx_q1`                          | 1024x2048 | `audit_guard128_tight`       |      1.365 |     1.365-1.365 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_mx_q1`                          | 1024x2048 | `grid128_box`                |      3.934 |     3.934-3.934 | 1 completed                                   |
| `allrgb_audit_metric3_a0_a_q0`                             | 1024x2048 | `selected`                   |      4.149 |     4.149-4.149 | 1 completed                                   |
| `allrgb_audit_metric3_a0_a_q0`                             | 1024x2048 | `tight`                      |      4.489 |     4.489-4.489 | 1 completed                                   |
| `allrgb_audit_metric1_a0_a_q1`                             | 1024x2048 | `selected`                   |      3.716 |     3.716-3.716 | 1 completed                                   |
| `allrgb_audit_metric1_a0_a_q1`                             | 1024x2048 | `audit_guard128_hierarchy`   |      0.865 |     0.865-0.865 | 1 completed                                   |
| `allrgb_audit_metric1_a0_a_q1`                             | 1024x2048 | `audit_guard128_tight`       |      0.892 |     0.892-0.892 | 1 completed                                   |
| `allrgb_audit_metric1_a0_a_q1`                             | 1024x2048 | `grid128_box`                |      1.025 |     1.025-1.025 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_x_q0`                           | 1024x2048 | `selected`                   |      3.796 |     3.796-3.796 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_x_q0`                           | 1024x2048 | `audit_guard128_hierarchy`   |      7.166 |     7.166-7.166 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_x_q0`                           | 1024x2048 | `audit_guard128_tight`       |      3.819 |     3.819-3.819 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_x_q0`                           | 1024x2048 | `grid128_box`                |      3.258 |     3.258-3.258 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_a_q0`                           | 1024x2048 | `selected`                   |      8.573 |     8.573-8.573 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_a_q0`                           | 1024x2048 | `audit_guard128_hierarchy`   |      2.356 |     2.356-2.356 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_a_q0`                           | 1024x2048 | `audit_guard128_tight`       |      2.159 |     2.159-2.159 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_a_q0`                           | 1024x2048 | `grid128_box`                |     17.721 |   17.721-17.721 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mx_q0`                            | 1024x2048 | `selected`                   |      7.232 |     7.232-7.232 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mx_q0`                            | 1024x2048 | `audit_guard128_hierarchy`   |     14.557 |   14.557-14.557 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mx_q0`                            | 1024x2048 | `audit_guard128_tight`       |      6.762 |     6.762-6.762 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mx_q0`                            | 1024x2048 | `grid128_box`                |      4.455 |     4.455-4.455 | 1 completed                                   |
| `allrgb_audit_metric1.5_a0_a_q1`                           | 1024x2048 | `selected`                   |      3.407 |     3.407-3.407 | 1 completed                                   |
| `allrgb_audit_metric1.5_a0_a_q1`                           | 1024x2048 | `tight`                      |      4.435 |     4.435-4.435 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mx_q1`                            | 1024x2048 | `selected`                   |      4.982 |     4.982-4.982 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mx_q1`                            | 1024x2048 | `audit_guard128_hierarchy`   |      1.576 |     1.576-1.576 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mx_q1`                            | 1024x2048 | `audit_guard128_tight`       |      1.610 |     1.610-1.610 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mx_q1`                            | 1024x2048 | `grid128_box`                |      1.744 |     1.744-1.744 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_md_q0`                          | 1024x2048 | `selected`                   |      4.766 |     4.766-4.766 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_md_q0`                          | 1024x2048 | `audit_guard128_hierarchy`   |      2.913 |     2.913-2.913 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_md_q0`                          | 1024x2048 | `audit_guard128_tight`       |      2.467 |     2.467-2.467 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_md_q0`                          | 1024x2048 | `grid128_box`                |      2.265 |     2.265-2.265 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mr_q0`                            | 1024x2048 | `selected`                   |      8.045 |     8.045-8.045 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mr_q0`                            | 1024x2048 | `audit_guard128_hierarchy`   |      5.603 |     5.603-5.603 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mr_q0`                            | 1024x2048 | `audit_guard128_tight`       |      5.466 |     5.466-5.466 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mr_q0`                            | 1024x2048 | `grid128_box`                |     24.442 |   24.442-24.442 | 1 completed                                   |
| `allrgb_audit_metric1.5_a1_mn_q0`                          | 1024x2048 | `selected`                   |      5.664 |     5.664-5.664 | 1 completed                                   |
| `allrgb_audit_metric1.5_a1_mn_q0`                          | 1024x2048 | `rebuild`                    |      5.660 |     5.660-5.660 | 1 completed                                   |
| `allrgb_audit_metric1_a1_a_q1`                             | 1024x2048 | `selected`                   |      6.328 |     6.328-6.328 | 1 completed                                   |
| `allrgb_audit_metric1_a1_a_q1`                             | 1024x2048 | `audit_guard128_hierarchy`   |      1.842 |     1.842-1.842 | 1 completed                                   |
| `allrgb_audit_metric1_a1_a_q1`                             | 1024x2048 | `audit_guard128_tight`       |      1.835 |     1.835-1.835 | 1 completed                                   |
| `allrgb_audit_metric1_a1_a_q1`                             | 1024x2048 | `grid128_box`                |      8.305 |     8.305-8.305 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_md_q1`                          | 1024x2048 | `selected`                   |      6.101 |     6.101-6.101 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_md_q1`                          | 1024x2048 | `audit_guard128_hierarchy`   |      2.090 |     2.090-2.090 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_md_q1`                          | 1024x2048 | `audit_guard128_tight`       |      2.154 |     2.154-2.154 | 1 completed                                   |
| `allrgb_audit_metricinf_a1_md_q1`                          | 1024x2048 | `grid128_box`                |      8.370 |     8.370-8.370 | 1 completed                                   |
| `allrgb_audit_metric1_a1_a_q0`                             | 1024x2048 | `selected`                   |      8.212 |     8.212-8.212 | 1 completed                                   |
| `allrgb_audit_metric1_a1_a_q0`                             | 1024x2048 | `audit_guard128_hierarchy`   |      5.557 |     5.557-5.557 | 1 completed                                   |
| `allrgb_audit_metric1_a1_a_q0`                             | 1024x2048 | `audit_guard128_tight`       |      3.494 |     3.494-3.494 | 1 completed                                   |
| `allrgb_audit_metric1_a1_a_q0`                             | 1024x2048 | `grid128_box`                |     78.302 |   78.302-78.302 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mn_q0`                            | 1024x2048 | `selected`                   |      5.084 |     5.084-5.084 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mn_q0`                            | 1024x2048 | `audit_guard128_hierarchy`   |      3.363 |     3.363-3.363 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mn_q0`                            | 1024x2048 | `audit_guard128_tight`       |      2.762 |     2.762-2.762 | 1 completed                                   |
| `allrgb_audit_metric1_a1_mn_q0`                            | 1024x2048 | `grid128_box`                |      5.866 |     5.866-5.866 | 1 completed                                   |
| `allrgb_audit_pixel_l3_full_q0`                            | 4096x4096 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_pixel_l3_full_q0`                            | 4096x4096 | `canvas_l3_scan32`           |          — |               — | unstarted                                     |
| `allrgb_audit_pixel_l3_full_q0`                            | 4096x4096 | `canvas_l3_tree`             |          — |               — | unstarted                                     |
| `allrgb_audit_pixel_l3_full_q1`                            | 4096x4096 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_pixel_l3_full_q1`                            | 4096x4096 | `canvas_l3_scan32`           |          — |               — | unstarted                                     |
| `allrgb_audit_pixel_l3_full_q1`                            | 4096x4096 | `canvas_l3_tree`             |          — |               — | unstarted                                     |
| `allrgb_audit_pixel_l3_growth_full_q0`                     | 4096x4096 | `selected`                   |     34.396 |   33.563-35.230 | 2 completed                                   |
| `allrgb_audit_pixel_l3_growth_full_q0`                     | 4096x4096 | `canvas_l3_scan32`           |      6.224 |     6.222-6.225 | 2 completed                                   |
| `allrgb_audit_pixel_l3_growth_full_q0`                     | 4096x4096 | `canvas_l3_tree`             |      5.888 |     5.871-5.905 | 2 completed                                   |
| `allrgb_audit_pixel_l3_growth_full_q1`                     | 4096x4096 | `selected`                   |     50.511 |   50.440-50.581 | 2 completed                                   |
| `allrgb_audit_pixel_l3_growth_full_q1`                     | 4096x4096 | `canvas_l3_scan32`           |     14.700 |   14.582-14.817 | 2 completed                                   |
| `allrgb_audit_pixel_l3_growth_full_q1`                     | 4096x4096 | `canvas_l3_tree`             |     13.916 |   13.855-13.977 | 2 completed                                   |
| `allrgb_audit_starts_center_a0_q0`                         | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_starts_center_a0_q0`                         | 1024x2048 | `template4_grid128_box_o128` |          — |               — | unstarted                                     |
| `allrgb_audit_starts_center_a0_q1`                         | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_starts_center_a0_q1`                         | 1024x2048 | `template4_grid256_box_o128` |          — |               — | unstarted                                     |
| `allrgb_audit_starts_center_a1_q0`                         | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_starts_center_a1_q0`                         | 1024x2048 | `template4_grid128_box_o128` |          — |               — | unstarted                                     |
| `allrgb_audit_starts_center_a1_q1`                         | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_starts_center_a1_q1`                         | 1024x2048 | `template4_grid256_box_o128` |          — |               — | unstarted                                     |
| `allrgb_audit_starts_center_a2_q0`                         | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_starts_center_a2_q0`                         | 1024x2048 | `canvas_hybrid_scan128`      |          — |               — | unstarted                                     |
| `allrgb_audit_starts_center_a2_q1`                         | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_starts_center_a2_q1`                         | 1024x2048 | `canvas_hybrid_scan128`      |          — |               — | unstarted                                     |
| `allrgb_audit_starts_random25_a0_q0`                       | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_starts_random25_a0_q0`                       | 1024x2048 | `template4_grid128_box_o128` |          — |               — | unstarted                                     |
| `allrgb_audit_starts_random25_a0_q1`                       | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_starts_random25_a0_q1`                       | 1024x2048 | `template4_grid256_box_o128` |          — |               — | unstarted                                     |
| `allrgb_audit_starts_random25_a1_q0`                       | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_starts_random25_a1_q0`                       | 1024x2048 | `template4_grid128_box_o128` |          — |               — | unstarted                                     |
| `allrgb_audit_starts_random25_a1_q1`                       | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_starts_random25_a1_q1`                       | 1024x2048 | `template4_grid256_box_o128` |          — |               — | unstarted                                     |
| `allrgb_audit_starts_random25_a2_q0`                       | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_starts_random25_a2_q0`                       | 1024x2048 | `canvas_hybrid_scan128`      |          — |               — | unstarted                                     |
| `allrgb_audit_starts_random25_a2_q1`                       | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_starts_random25_a2_q1`                       | 1024x2048 | `canvas_hybrid_scan128`      |          — |               — | unstarted                                     |
| `allrgb_audit_hue_offset_a0_q0`                            | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_hue_offset_a0_q0`                            | 1024x2048 | `template4_grid128_box_o128` |          — |               — | unstarted                                     |
| `allrgb_audit_hue_offset_a0_q1`                            | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_hue_offset_a0_q1`                            | 1024x2048 | `template4_grid256_box_o128` |          — |               — | unstarted                                     |
| `allrgb_audit_hue_offset_a1_q0`                            | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_hue_offset_a1_q0`                            | 1024x2048 | `template4_grid128_box_o128` |          — |               — | unstarted                                     |
| `allrgb_audit_hue_offset_a1_q1`                            | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_hue_offset_a1_q1`                            | 1024x2048 | `template4_grid256_box_o128` |          — |               — | unstarted                                     |
| `allrgb_audit_hue_offset_a2_q0`                            | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_hue_offset_a2_q0`                            | 1024x2048 | `canvas_hybrid_scan128`      |          — |               — | unstarted                                     |
| `allrgb_audit_hue_offset_a2_q1`                            | 1024x2048 | `selected`                   |          — |               — | unstarted                                     |
| `allrgb_audit_hue_offset_a2_q1`                            | 1024x2048 | `canvas_hybrid_scan128`      |          — |               — | unstarted                                     |
| `allrgb_audit_starts_center_a0_q0_counts`                  | 1024x2048 | `selected`                   |      2.265 |     2.265-2.265 | 1 completed                                   |
| `allrgb_audit_starts_center_a0_q0_counts`                  | 1024x2048 | `template4_grid128_box_o128` |      3.169 |     3.169-3.169 | 1 completed                                   |
| `allrgb_audit_starts_center_a0_q1_counts`                  | 1024x2048 | `selected`                   |      0.725 |     0.725-0.725 | 1 completed                                   |
| `allrgb_audit_starts_center_a0_q1_counts`                  | 1024x2048 | `template4_grid256_box_o128` |      0.831 |     0.831-0.831 | 1 completed                                   |
| `allrgb_audit_starts_center_a1_q0_counts`                  | 1024x2048 | `selected`                   |      1.487 |     1.487-1.487 | 1 completed                                   |
| `allrgb_audit_starts_center_a1_q0_counts`                  | 1024x2048 | `template4_grid128_box_o128` |      1.275 |     1.275-1.275 | 1 completed                                   |
| `allrgb_audit_starts_center_a1_q1_counts`                  | 1024x2048 | `selected`                   |      1.695 |     1.695-1.695 | 1 completed                                   |
| `allrgb_audit_starts_center_a1_q1_counts`                  | 1024x2048 | `template4_grid256_box_o128` |      3.899 |     3.899-3.899 | 1 completed                                   |
| `allrgb_audit_starts_center_a2_q0_counts`                  | 1024x2048 | `selected`                   |      1.434 |     1.434-1.434 | 1 completed                                   |
| `allrgb_audit_starts_center_a2_q0_counts`                  | 1024x2048 | `canvas_hybrid_scan128`      |      1.615 |     1.615-1.615 | 1 completed                                   |
| `allrgb_audit_starts_center_a2_q1_counts`                  | 1024x2048 | `selected`                   |      1.329 |     1.329-1.329 | 1 completed                                   |
| `allrgb_audit_starts_center_a2_q1_counts`                  | 1024x2048 | `canvas_hybrid_scan128`      |      1.439 |     1.439-1.439 | 1 completed                                   |
| `allrgb_audit_starts_random25_a0_q0_counts`                | 1024x2048 | `selected`                   |      0.735 |     0.735-0.735 | 1 completed                                   |
| `allrgb_audit_starts_random25_a0_q0_counts`                | 1024x2048 | `template4_grid128_box_o128` |      0.813 |     0.813-0.813 | 1 completed                                   |
| `allrgb_audit_starts_random25_a0_q1_counts`                | 1024x2048 | `selected`                   |      0.714 |     0.714-0.714 | 1 completed                                   |
| `allrgb_audit_starts_random25_a0_q1_counts`                | 1024x2048 | `template4_grid256_box_o128` |      0.793 |     0.793-0.793 | 1 completed                                   |
| `allrgb_audit_starts_random25_a1_q0_counts`                | 1024x2048 | `selected`                   |      1.388 |     1.388-1.388 | 1 completed                                   |
| `allrgb_audit_starts_random25_a1_q0_counts`                | 1024x2048 | `template4_grid128_box_o128` |      1.652 |     1.652-1.652 | 1 completed                                   |
| `allrgb_audit_starts_random25_a1_q1_counts`                | 1024x2048 | `selected`                   |      1.526 |     1.526-1.526 | 1 completed                                   |
| `allrgb_audit_starts_random25_a1_q1_counts`                | 1024x2048 | `template4_grid256_box_o128` |      2.388 |     2.388-2.388 | 1 completed                                   |
| `allrgb_audit_starts_random25_a2_q0_counts`                | 1024x2048 | `selected`                   |      2.538 |     2.538-2.538 | 1 completed                                   |
| `allrgb_audit_starts_random25_a2_q0_counts`                | 1024x2048 | `canvas_hybrid_scan128`      |      2.841 |     2.841-2.841 | 1 completed                                   |
| `allrgb_audit_starts_random25_a2_q1_counts`                | 1024x2048 | `selected`                   |      1.170 |     1.170-1.170 | 1 completed                                   |
| `allrgb_audit_starts_random25_a2_q1_counts`                | 1024x2048 | `canvas_hybrid_scan128`      |      1.215 |     1.215-1.215 | 1 completed                                   |
| `allrgb_audit_hue_offset_a0_q0_counts`                     | 1024x2048 | `selected`                   |      0.948 |     0.948-0.948 | 1 completed                                   |
| `allrgb_audit_hue_offset_a0_q0_counts`                     | 1024x2048 | `template4_grid128_box_o128` |      1.151 |     1.151-1.151 | 1 completed                                   |
| `allrgb_audit_hue_offset_a0_q1_counts`                     | 1024x2048 | `selected`                   |      0.774 |     0.774-0.774 | 1 completed                                   |
| `allrgb_audit_hue_offset_a0_q1_counts`                     | 1024x2048 | `template4_grid256_box_o128` |      0.881 |     0.881-0.881 | 1 completed                                   |
| `allrgb_audit_hue_offset_a1_q0_counts`                     | 1024x2048 | `selected`                   |      4.456 |     4.456-4.456 | 1 completed                                   |
| `allrgb_audit_hue_offset_a1_q0_counts`                     | 1024x2048 | `template4_grid128_box_o128` |      4.822 |     4.822-4.822 | 1 completed                                   |
| `allrgb_audit_hue_offset_a1_q1_counts`                     | 1024x2048 | `selected`                   |      3.427 |     3.427-3.427 | 1 completed                                   |
| `allrgb_audit_hue_offset_a1_q1_counts`                     | 1024x2048 | `template4_grid256_box_o128` |      5.310 |     5.310-5.310 | 1 completed                                   |
| `allrgb_audit_hue_offset_a2_q0_counts`                     | 1024x2048 | `selected`                   |      0.632 |     0.632-0.632 | 1 completed                                   |
| `allrgb_audit_hue_offset_a2_q0_counts`                     | 1024x2048 | `canvas_hybrid_scan128`      |      0.650 |     0.650-0.650 | 1 completed                                   |
| `allrgb_audit_hue_offset_a2_q1_counts`                     | 1024x2048 | `selected`                   |      1.140 |     1.140-1.140 | 1 completed                                   |
| `allrgb_audit_hue_offset_a2_q1_counts`                     | 1024x2048 | `canvas_hybrid_scan128`      |      1.147 |     1.147-1.147 | 1 completed                                   |
| `allrgb_audit_selected_attack_gray_morton_a0_q0_cd2`       | 1024x2048 | `audit_selected`             |      0.748 |     0.748-0.748 | 1 completed                                   |
| `allrgb_audit_selected_attack_gray_morton_a1_q1_cd1`       | 1024x2048 | `audit_selected`             |      3.181 |     3.181-3.181 | 1 completed                                   |
| `allrgb_audit_selected_attack_gray_morton_a2_q0_cdinf`     | 1024x2048 | `audit_selected`             |      0.715 |     0.715-0.715 | 1 completed                                   |
| `allrgb_audit_selected_attack_bit_reversal_a0_q1_cd1`      | 1024x2048 | `audit_selected`             |      0.847 |     0.847-0.847 | 1 completed                                   |
| `allrgb_audit_selected_attack_bit_reversal_a1_q0_cdinf`    | 1024x2048 | `audit_selected`             |      1.828 |     1.828-1.828 | 1 completed                                   |
| `allrgb_audit_selected_attack_bit_reversal_a2_q1_cd2`      | 1024x2048 | `audit_selected`             |      2.911 |     2.911-2.911 | 1 completed                                   |
| `allrgb_audit_selected_attack_checkerboard_a0_q0_cdinf`    | 1024x2048 | `audit_selected`             |      0.788 |     0.788-0.788 | 1 completed                                   |
| `allrgb_audit_selected_attack_checkerboard_a1_q1_cd2`      | 1024x2048 | `audit_selected`             |      2.800 |     2.800-2.800 | 1 completed                                   |
| `allrgb_audit_selected_attack_checkerboard_a2_q0_cd2`      | 1024x2048 | `audit_selected`             |      1.197 |     1.197-1.197 | 1 completed                                   |
| `allrgb_audit_selected_attack_hollow_a0_q1_cd2`            | 1024x2048 | `audit_selected`             |      0.785 |     0.785-0.785 | 1 completed                                   |
| `allrgb_audit_selected_attack_hollow_a1_q0_cd2`            | 1024x2048 | `audit_selected`             |      1.904 |     1.904-1.904 | 1 completed                                   |
| `allrgb_audit_selected_attack_hollow_a2_q1_cd1`            | 1024x2048 | `audit_selected`             |      2.866 |     2.866-2.866 | 1 completed                                   |
| `allrgb_audit_selected_attack_shell_zipper_a0_q0_cd2`      | 1024x2048 | `audit_selected`             |      1.103 |     1.103-1.103 | 1 completed                                   |
| `allrgb_audit_selected_attack_shell_zipper_a1_q1_cd1`      | 1024x2048 | `audit_selected`             |      1.403 |     1.403-1.403 | 1 completed                                   |
| `allrgb_audit_selected_attack_shell_zipper_a2_q0_cdinf`    | 1024x2048 | `audit_selected`             |      2.088 |     2.088-2.088 | 1 completed                                   |
| `allrgb_audit_selected_attack_projection_a0_q1_cd1`        | 1024x2048 | `audit_selected`             |      1.119 |     1.119-1.119 | 1 completed                                   |
| `allrgb_audit_selected_attack_projection_a1_q0_cdinf`      | 1024x2048 | `audit_selected`             |      1.790 |     1.790-1.790 | 1 completed                                   |
| `allrgb_audit_selected_attack_projection_a2_q1_cd2`        | 1024x2048 | `audit_selected`             |      3.990 |     3.990-3.990 | 1 completed                                   |
| `allrgb_audit_selected_attack_late_projection_a0_q0_cdinf` | 1024x2048 | `audit_selected`             |      1.129 |     1.129-1.129 | 1 completed                                   |
| `allrgb_audit_selected_attack_late_projection_a1_q1_cd2`   | 1024x2048 | `audit_selected`             |      1.010 |     1.010-1.010 | 1 completed                                   |
| `allrgb_audit_selected_attack_late_projection_a2_q0_cd2`   | 1024x2048 | `audit_selected`             |      2.534 |     2.534-2.534 | 1 completed                                   |
| `allrgb_audit_selected_attack_late_bit_reversal_a0_q1_cd2` | 1024x2048 | `audit_selected`             |      0.892 |     0.892-0.892 | 1 completed                                   |
| `allrgb_audit_selected_attack_late_bit_reversal_a1_q0_cd2` | 1024x2048 | `audit_selected`             |      1.689 |     1.689-1.689 | 1 completed                                   |
| `allrgb_audit_selected_attack_late_bit_reversal_a2_q1_cd1` | 1024x2048 | `audit_selected`             |      3.163 |     3.163-3.163 | 1 completed                                   |
| `allrgb_audit_integration_a2_q1_cd1_pd1.5`                 | 64x64     | `audit_selected`             |      0.026 |     0.026-0.026 | 1 completed                                   |
| `allrgb_audit_integration_a2_q1_cd1_pd1.5`                 | 64x64     | `selected`                   |      0.009 |     0.009-0.009 | 1 completed                                   |
| `allrgb_audit_integration_a2_q1_cd1_pd3`                   | 64x64     | `audit_selected`             |      0.029 |     0.029-0.029 | 1 completed                                   |
| `allrgb_audit_integration_a2_q1_cd1_pd3`                   | 64x64     | `selected`                   |      0.008 |     0.008-0.008 | 1 completed                                   |
| `allrgb_audit_integration_a2_q1_cd2_pd1.5`                 | 64x64     | `audit_selected`             |      0.094 |     0.094-0.094 | 1 completed                                   |
| `allrgb_audit_integration_a2_q1_cd2_pd1.5`                 | 64x64     | `selected`                   |      0.093 |     0.093-0.093 | 1 completed                                   |
| `allrgb_audit_integration_a2_q1_cd2_pd3`                   | 64x64     | `audit_selected`             |      0.123 |     0.123-0.123 | 1 completed                                   |
| `allrgb_audit_integration_a2_q1_cd2_pd3`                   | 64x64     | `selected`                   |      0.135 |     0.135-0.135 | 1 completed                                   |
| `allrgb_audit_integration_a2_q1_cdinf_pd1.5`               | 64x64     | `audit_selected`             |      0.024 |     0.024-0.024 | 1 completed                                   |
| `allrgb_audit_integration_a2_q1_cdinf_pd1.5`               | 64x64     | `selected`                   |      0.008 |     0.008-0.008 | 1 completed                                   |
| `allrgb_audit_integration_a2_q1_cdinf_pd3`                 | 64x64     | `audit_selected`             |      0.019 |     0.019-0.019 | 1 completed                                   |
| `allrgb_audit_integration_a2_q1_cdinf_pd3`                 | 64x64     | `selected`                   |      0.008 |     0.008-0.008 | 1 completed                                   |
| `allrgb_audit_integration_a2_q0_cd1_pd3`                   | 64x64     | `audit_selected`             |      0.001 |     0.001-0.001 | 1 completed                                   |
| `allrgb_audit_integration_a2_q0_cd1_pd3`                   | 64x64     | `selected`                   |      0.005 |     0.005-0.005 | 1 completed                                   |
| `allrgb_audit_integration_a2_q0_cdinf_pd3`                 | 64x64     | `audit_selected`             |      0.001 |     0.001-0.001 | 1 completed                                   |
| `allrgb_audit_integration_a2_q0_cdinf_pd3`                 | 64x64     | `selected`                   |      0.006 |     0.006-0.006 | 1 completed                                   |
| `allrgb_audit_integration_a0_q1_cd1.5_k52`                 | 64x64     | `audit_selected`             |      0.008 |     0.008-0.008 | 1 completed                                   |
| `allrgb_audit_integration_a0_q1_cd1.5_k52`                 | 64x64     | `selected`                   |      0.006 |     0.006-0.006 | 1 completed                                   |
| `allrgb_audit_integration_a1_q0_cd3_k54`                   | 64x64     | `audit_selected`             |      0.013 |     0.013-0.013 | 1 completed                                   |
| `allrgb_audit_integration_a1_q0_cd3_k54`                   | 64x64     | `selected`                   |      0.014 |     0.014-0.014 | 1 completed                                   |
| `allrgb_audit_integration_a0_q0_cd1_k52`                   | 64x64     | `audit_selected`             |      0.007 |     0.007-0.007 | 1 completed                                   |
| `allrgb_audit_integration_a0_q0_cd1_k52`                   | 64x64     | `selected`                   |      0.004 |     0.004-0.004 | 1 completed                                   |
| `allrgb_audit_integration_a1_q1_cdinf_k54`                 | 64x64     | `audit_selected`             |      0.011 |     0.011-0.011 | 1 completed                                   |
| `allrgb_audit_integration_a1_q1_cdinf_k54`                 | 64x64     | `selected`                   |      0.009 |     0.009-0.009 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mr_q1`                       | 4096x4096 | `audit_selected`             |     26.181 |   26.181-26.181 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mr_q1`                       | 4096x4096 | `audit_guard128_tight`       |     23.083 |   23.083-23.083 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mr_q1`                       | 4096x4096 | `audit_guard256_adaptive`    |     27.622 |   27.622-27.622 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_md_q0`                     | 4096x4096 | `audit_selected`             |     15.962 |   15.962-15.962 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_md_q0`                     | 4096x4096 | `audit_guard64_tight`        |     15.112 |   15.112-15.112 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_md_q0`                     | 4096x4096 | `audit_guard128_adaptive`    |     15.122 |   15.122-15.122 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mx_q0`                       | 4096x4096 | `audit_selected`             |     11.887 |   11.887-11.887 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mx_q0`                       | 4096x4096 | `template4_grid128_box_o128` |     18.933 |   18.933-18.933 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mx_q0`                       | 4096x4096 | `adaptive128_32`             |     28.929 |   28.929-28.929 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mn_q1`                     | 4096x4096 | `audit_selected`             |     16.502 |   16.502-16.502 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mn_q1`                     | 4096x4096 | `audit_guard128_adaptive`    |     25.872 |   25.872-25.872 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mn_q1`                     | 4096x4096 | `audit_guard256_adaptive`    |     23.451 |   23.451-23.451 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_md_q0`                       | 4096x4096 | `audit_selected`             |     14.757 |   14.757-14.757 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_md_q0`                       | 4096x4096 | `template4_grid128_box_o128` |     23.313 |   23.313-23.313 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_md_q0`                       | 4096x4096 | `adaptive128_32`             |     32.838 |   32.838-32.838 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mn_q0`                     | 4096x4096 | `audit_selected`             |     11.626 |   11.626-11.626 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mn_q0`                     | 4096x4096 | `audit_guard64_tight`        |     10.789 |   10.789-10.789 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mn_q0`                     | 4096x4096 | `audit_guard128_adaptive`    |     11.787 |   11.787-11.787 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a0_a_q0`                        | 4096x4096 | `audit_selected`             |     10.403 |   10.403-10.403 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a0_a_q0`                        | 4096x4096 | `audit_guard64_tight`        |     10.450 |   10.450-10.450 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a0_a_q0`                        | 4096x4096 | `audit_guard128_adaptive`    |     21.580 |   21.580-21.580 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mn_q0`                       | 4096x4096 | `audit_selected`             |     17.166 |   17.166-17.166 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mn_q0`                       | 4096x4096 | `audit_guard64_tight`        |     18.571 |   18.571-18.571 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mn_q0`                       | 4096x4096 | `audit_guard128_adaptive`    |     16.513 |   16.513-16.513 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_x_q0`                        | 4096x4096 | `audit_selected`             |     12.400 |   12.400-12.400 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_x_q0`                        | 4096x4096 | `audit_guard64_tight`        |     12.935 |   12.935-12.935 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_x_q0`                        | 4096x4096 | `audit_guard128_adaptive`    |     11.555 |   11.555-11.555 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mx_q1`                       | 4096x4096 | `audit_selected`             |     55.548 |   55.548-55.548 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mx_q1`                       | 4096x4096 | `audit_guard128_tight`       |    112.636 | 112.636-112.636 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mx_q1`                       | 4096x4096 | `audit_guard256_adaptive`    |     56.617 |   56.617-56.617 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a0_a_q0`                        | 4096x4096 | `audit_selected`             |      9.730 |     9.730-9.730 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a0_a_q0`                        | 4096x4096 | `template4_grid128_box_o128` |      7.941 |     7.941-7.941 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a0_a_q0`                        | 4096x4096 | `adaptive128_32`             |     18.141 |   18.141-18.141 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mx_q1`                       | 4096x4096 | `audit_selected`             |     32.342 |   32.342-32.342 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mx_q1`                       | 4096x4096 | `template4_grid256_box_o128` |     28.494 |   28.494-28.494 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mx_q1`                       | 4096x4096 | `adaptive256_32`             |     39.204 |   39.204-39.204 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_md_q1`                     | 4096x4096 | `audit_selected`             |     12.947 |   12.947-12.947 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_md_q1`                     | 4096x4096 | `audit_guard128_adaptive`    |     13.090 |   13.090-13.090 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_md_q1`                     | 4096x4096 | `audit_guard256_adaptive`    |     13.613 |   13.613-13.613 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_a_q1`                      | 4096x4096 | `audit_selected`             |     30.186 |   30.186-30.186 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_a_q1`                      | 4096x4096 | `audit_guard128_tight`       |     34.852 |   34.852-34.852 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_a_q1`                      | 4096x4096 | `audit_guard256_adaptive`    |     33.100 |   33.100-33.100 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mr_q1`                       | 4096x4096 | `audit_selected`             |     23.116 |   23.116-23.116 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mr_q1`                       | 4096x4096 | `template4_grid256_box_o128` |     26.504 |   26.504-26.504 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mr_q1`                       | 4096x4096 | `adaptive256_32`             |     40.989 |   40.989-40.989 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mr_q1`                     | 4096x4096 | `audit_selected`             |     27.549 |   27.549-27.549 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mr_q1`                     | 4096x4096 | `audit_guard128_tight`       |     29.823 |   29.823-29.823 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mr_q1`                     | 4096x4096 | `audit_guard256_adaptive`    |     25.872 |   25.872-25.872 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mr_q0`                       | 4096x4096 | `audit_selected`             |     31.869 |   31.869-31.869 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mr_q0`                       | 4096x4096 | `template4_grid128_box_o128` |     31.092 |   31.092-31.092 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mr_q0`                       | 4096x4096 | `adaptive128_32`             |     39.090 |   39.090-39.090 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a2_a_q1`                        | 4096x4096 | `audit_selected`             |     11.254 |   11.254-11.254 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a2_a_q1`                        | 4096x4096 | `grid512_box`                |     10.458 |   10.458-10.458 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a2_a_q1`                        | 4096x4096 | `audit_canvas_tree`          |     10.190 |   10.190-10.190 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_x_q0`                        | 4096x4096 | `audit_selected`             |      9.798 |     9.798-9.798 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_x_q0`                        | 4096x4096 | `template4_grid128_box_o128` |      9.410 |     9.410-9.410 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_x_q0`                        | 4096x4096 | `adaptive128_32`             |     19.859 |   19.859-19.859 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_a_q0`                        | 4096x4096 | `audit_selected`             |     24.266 |   24.266-24.266 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_a_q0`                        | 4096x4096 | `template4_grid128_box_o128` |     22.858 |   22.858-22.858 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_a_q0`                        | 4096x4096 | `adaptive128_32`             |     32.763 |   32.763-32.763 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_x_q0`                      | 4096x4096 | `audit_selected`             |     12.465 |   12.465-12.465 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_x_q0`                      | 4096x4096 | `audit_guard64_tight`        |     12.528 |   12.528-12.528 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_x_q0`                      | 4096x4096 | `audit_guard128_adaptive`    |     15.233 |   15.233-15.233 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mx_q0`                     | 4096x4096 | `audit_selected`             |     27.007 |   27.007-27.007 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mx_q0`                     | 4096x4096 | `audit_guard64_tight`        |     25.594 |   25.594-25.594 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mx_q0`                     | 4096x4096 | `audit_guard128_adaptive`    |     25.175 |   25.175-25.175 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_a_q0`                      | 4096x4096 | `audit_selected`             |     16.002 |   16.002-16.002 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_a_q0`                      | 4096x4096 | `audit_guard64_tight`        |     15.801 |   15.801-15.801 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_a_q0`                      | 4096x4096 | `audit_guard128_adaptive`    |     21.803 |   21.803-21.803 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_a_q1`                        | 4096x4096 | `audit_selected`             |     21.255 |   21.255-21.255 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_a_q1`                        | 4096x4096 | `audit_guard128_tight`       |     19.507 |   19.507-19.507 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_a_q1`                        | 4096x4096 | `audit_guard256_adaptive`    |     24.148 |   24.148-24.148 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a2_a_q0`                      | 4096x4096 | `audit_selected`             |     28.389 |   28.389-28.389 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a2_a_q0`                      | 4096x4096 | `grid128_box`                |     48.714 |   48.714-48.714 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a2_a_q0`                      | 4096x4096 | `audit_canvas_tree`          |     28.391 |   28.391-28.391 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mr_q0`                     | 4096x4096 | `audit_selected`             |     29.331 |   29.331-29.331 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mr_q0`                     | 4096x4096 | `audit_guard64_tight`        |     31.084 |   31.084-31.084 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mr_q0`                     | 4096x4096 | `audit_guard128_adaptive`    |     25.823 |   25.823-25.823 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_a_q1`                        | 4096x4096 | `audit_selected`             |     22.338 |   22.338-22.338 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_a_q1`                        | 4096x4096 | `template4_grid256_box_o128` |     19.833 |   19.833-19.833 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_a_q1`                        | 4096x4096 | `adaptive256_32`             |     30.235 |   30.235-30.235 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mn_q1`                       | 4096x4096 | `audit_selected`             |     17.609 |   17.609-17.609 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mn_q1`                       | 4096x4096 | `audit_guard128_tight`       |     18.207 |   18.207-18.207 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mn_q1`                       | 4096x4096 | `audit_guard256_adaptive`    |     21.268 |   21.268-21.268 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a2_a_q0`                        | 4096x4096 | `audit_selected`             |     37.568 |   37.568-37.568 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a2_a_q0`                        | 4096x4096 | `grid128_box`                |     58.849 |   58.849-58.849 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a2_a_q0`                        | 4096x4096 | `audit_canvas_tree`          |     34.885 |   34.885-34.885 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a0_a_q1`                      | 4096x4096 | `audit_selected`             |      9.096 |     9.096-9.096 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a0_a_q1`                      | 4096x4096 | `audit_guard128_tight`       |      9.001 |     9.001-9.001 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a0_a_q1`                      | 4096x4096 | `audit_guard256_adaptive`    |     15.071 |   15.071-15.071 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_md_q1`                       | 4096x4096 | `audit_selected`             |     18.404 |   18.404-18.404 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_md_q1`                       | 4096x4096 | `audit_guard128_tight`       |     19.242 |   19.242-19.242 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_md_q1`                       | 4096x4096 | `audit_guard256_adaptive`    |     17.366 |   17.366-17.366 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_x_q1`                      | 4096x4096 | `audit_selected`             |     16.947 |   16.947-16.947 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_x_q1`                      | 4096x4096 | `audit_guard128_adaptive`    |     21.261 |   21.261-21.261 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_x_q1`                      | 4096x4096 | `audit_guard256_adaptive`    |     18.710 |   18.710-18.710 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mx_q0`                       | 4096x4096 | `audit_selected`             |     18.672 |   18.672-18.672 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mx_q0`                       | 4096x4096 | `audit_guard64_tight`        |     14.303 |   14.303-14.303 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mx_q0`                       | 4096x4096 | `audit_guard128_adaptive`    |     25.718 |   25.718-25.718 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_md_q1`                       | 4096x4096 | `audit_selected`             |     24.297 |   24.297-24.297 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_md_q1`                       | 4096x4096 | `template4_grid256_box_o128` |     22.581 |   22.581-22.581 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_md_q1`                       | 4096x4096 | `adaptive256_32`             |     30.551 |   30.551-30.551 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mr_q0`                       | 4096x4096 | `audit_selected`             |     31.373 |   31.373-31.373 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mr_q0`                       | 4096x4096 | `audit_guard64_tight`        |     46.620 |   46.620-46.620 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_mr_q0`                       | 4096x4096 | `audit_guard128_adaptive`    |     28.969 |   28.969-28.969 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_x_q1`                        | 4096x4096 | `audit_selected`             |     10.479 |   10.479-10.479 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_x_q1`                        | 4096x4096 | `audit_guard128_tight`       |     10.514 |   10.514-10.514 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_x_q1`                        | 4096x4096 | `audit_guard256_adaptive`    |     10.699 |   10.699-10.699 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a2_a_q0`                        | 4096x4096 | `audit_selected`             |      6.471 |     6.471-6.471 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a2_a_q0`                        | 4096x4096 | `grid128_box`                |     10.787 |   10.787-10.787 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a2_a_q0`                        | 4096x4096 | `audit_canvas_tree`          |      6.076 |     6.076-6.076 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a2_a_q1`                        | 4096x4096 | `audit_selected`             |     15.426 |   15.426-15.426 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a2_a_q1`                        | 4096x4096 | `grid512_box`                |     17.845 |   17.845-17.845 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a2_a_q1`                        | 4096x4096 | `audit_canvas_tree`          |     14.817 |   14.817-14.817 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a0_a_q1`                        | 4096x4096 | `audit_selected`             |      9.138 |     9.138-9.138 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a0_a_q1`                        | 4096x4096 | `audit_guard128_tight`       |      9.300 |     9.300-9.300 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a0_a_q1`                        | 4096x4096 | `audit_guard256_adaptive`    |      9.695 |     9.695-9.695 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mn_q0`                       | 4096x4096 | `audit_selected`             |     27.500 |   27.500-27.500 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mn_q0`                       | 4096x4096 | `template4_grid128_box_o128` |     27.298 |   27.298-27.298 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mn_q0`                       | 4096x4096 | `adaptive128_32`             |     35.925 |   35.925-35.925 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_md_q0`                       | 4096x4096 | `audit_selected`             |     13.588 |   13.588-13.588 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_md_q0`                       | 4096x4096 | `audit_guard64_tight`        |     13.665 |   13.665-13.665 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_md_q0`                       | 4096x4096 | `audit_guard128_adaptive`    |     19.773 |   19.773-19.773 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_a_q0`                        | 4096x4096 | `audit_selected`             |     34.079 |   34.079-34.079 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_a_q0`                        | 4096x4096 | `audit_guard64_tight`        |    154.805 | 154.805-154.805 | 1 completed                                   |
| `allrgb_audit_reserved_cd1_a1_a_q0`                        | 4096x4096 | `audit_guard128_adaptive`    |     34.462 |   34.462-34.462 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a0_a_q1`                        | 4096x4096 | `audit_selected`             |      6.855 |     6.855-6.855 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a0_a_q1`                        | 4096x4096 | `template4_grid256_box_o128` |      8.289 |     8.289-8.289 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a0_a_q1`                        | 4096x4096 | `adaptive256_32`             |     19.441 |   19.441-19.441 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mx_q1`                     | 4096x4096 | `audit_selected`             |     13.258 |   13.258-13.258 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mx_q1`                     | 4096x4096 | `audit_guard128_adaptive`    |     13.139 |   13.139-13.139 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a1_mx_q1`                     | 4096x4096 | `audit_guard256_adaptive`    |     17.766 |   17.766-17.766 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a2_a_q1`                      | 4096x4096 | `audit_selected`             |     14.304 |   14.304-14.304 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a2_a_q1`                      | 4096x4096 | `grid512_box`                |     15.280 |   15.280-15.280 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a2_a_q1`                      | 4096x4096 | `audit_canvas_tree`          |     13.750 |   13.750-13.750 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mn_q1`                       | 4096x4096 | `audit_selected`             |     21.698 |   21.698-21.698 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mn_q1`                       | 4096x4096 | `template4_grid256_box_o128` |     17.154 |   17.154-17.154 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_mn_q1`                       | 4096x4096 | `adaptive256_32`             |     29.176 |   29.176-29.176 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_x_q1`                        | 4096x4096 | `audit_selected`             |     11.713 |   11.713-11.713 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_x_q1`                        | 4096x4096 | `template4_grid256_box_o128` |     17.638 |   17.638-17.638 | 1 completed                                   |
| `allrgb_audit_reserved_cd2_a1_x_q1`                        | 4096x4096 | `adaptive256_32`             |     34.683 |   34.683-34.683 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a0_a_q0`                      | 4096x4096 | `audit_selected`             |     10.132 |   10.132-10.132 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a0_a_q0`                      | 4096x4096 | `audit_guard64_tight`        |     10.674 |   10.674-10.674 | 1 completed                                   |
| `allrgb_audit_reserved_cdinf_a0_a_q0`                      | 4096x4096 | `audit_guard128_adaptive`    |      7.440 |     7.440-7.440 | 1 completed                                   |
| `allrgb_audit_wild_reserved_2_a0_q1_cd1`                   | 4096x4096 | `audit_selected`             |      9.933 |     9.933-9.933 | 1 completed                                   |
| `allrgb_audit_wild_reserved_2_a0_q1_cd1`                   | 4096x4096 | `audit_guard128_tight`       |     10.019 |   10.019-10.019 | 1 completed                                   |
| `allrgb_audit_wild_reserved_2_a0_q1_cd1`                   | 4096x4096 | `audit_guard256_adaptive`    |     15.257 |   15.257-15.257 | 1 completed                                   |
| `allrgb_audit_wild_reserved_1_a0_q0_cdinf`                 | 4096x4096 | `audit_selected`             |      9.011 |     9.011-9.011 | 1 completed                                   |
| `allrgb_audit_wild_reserved_1_a0_q0_cdinf`                 | 4096x4096 | `audit_guard64_tight`        |      9.316 |     9.316-9.316 | 1 completed                                   |
| `allrgb_audit_wild_reserved_1_a0_q0_cdinf`                 | 4096x4096 | `audit_guard128_adaptive`    |     17.134 |   17.134-17.134 | 1 completed                                   |
| `allrgb_audit_wild_reserved_5_a1_q1_cdinf`                 | 4096x4096 | `audit_selected`             |     21.584 |   21.584-21.584 | 1 completed                                   |
| `allrgb_audit_wild_reserved_5_a1_q1_cdinf`                 | 4096x4096 | `audit_guard128_adaptive`    |     24.355 |   24.355-24.355 | 1 completed                                   |
| `allrgb_audit_wild_reserved_5_a1_q1_cdinf`                 | 4096x4096 | `audit_guard256_adaptive`    |     26.176 |   26.176-26.176 | 1 completed                                   |
| `allrgb_audit_wild_reserved_0_a0_q0_cd1`                   | 4096x4096 | `audit_selected`             |      9.528 |     9.528-9.528 | 1 completed                                   |
| `allrgb_audit_wild_reserved_0_a0_q0_cd1`                   | 4096x4096 | `audit_guard64_tight`        |      9.523 |     9.523-9.523 | 1 completed                                   |
| `allrgb_audit_wild_reserved_0_a0_q0_cd1`                   | 4096x4096 | `audit_guard128_adaptive`    |     11.182 |   11.182-11.182 | 1 completed                                   |
| `allrgb_audit_wild_reserved_6_a2_q1_cd1`                   | 4096x4096 | `audit_selected`             |     18.984 |   18.984-18.984 | 1 completed                                   |
| `allrgb_audit_wild_reserved_6_a2_q1_cd1`                   | 4096x4096 | `grid512_box`                |     20.208 |   20.208-20.208 | 1 completed                                   |
| `allrgb_audit_wild_reserved_6_a2_q1_cd1`                   | 4096x4096 | `audit_canvas_tree`          |     17.795 |   17.795-17.795 | 1 completed                                   |
| `allrgb_audit_wild_reserved_4_a1_q0_cd1`                   | 4096x4096 | `audit_selected`             |     15.839 |   15.839-15.839 | 1 completed                                   |
| `allrgb_audit_wild_reserved_4_a1_q0_cd1`                   | 4096x4096 | `audit_guard64_tight`        |     15.886 |   15.886-15.886 | 1 completed                                   |
| `allrgb_audit_wild_reserved_4_a1_q0_cd1`                   | 4096x4096 | `audit_guard128_adaptive`    |     17.986 |   17.986-17.986 | 1 completed                                   |
| `allrgb_audit_wild_reserved_3_a0_q1_cdinf`                 | 4096x4096 | `audit_selected`             |      6.590 |     6.590-6.590 | 1 completed                                   |
| `allrgb_audit_wild_reserved_3_a0_q1_cdinf`                 | 4096x4096 | `audit_guard128_tight`       |      6.672 |     6.672-6.672 | 1 completed                                   |
| `allrgb_audit_wild_reserved_3_a0_q1_cdinf`                 | 4096x4096 | `audit_guard256_adaptive`    |      6.586 |     6.586-6.586 | 1 completed                                   |
| `allrgb_audit_wild_reserved_7_a2_q1_cdinf`                 | 4096x4096 | `audit_selected`             |     52.326 |   52.326-52.326 | 1 completed                                   |
| `allrgb_audit_wild_reserved_7_a2_q1_cdinf`                 | 4096x4096 | `grid512_box`                |     53.798 |   53.798-53.798 | 1 completed                                   |
| `allrgb_audit_wild_reserved_7_a2_q1_cdinf`                 | 4096x4096 | `audit_canvas_tree`          |     49.509 |   49.509-49.509 | 1 completed                                   |

## Full-size setup and resource observations

First call includes compilation and small growth. Factory setup is separately recorded by the final integration adapter; a dash means unavailable, not zero. Preparation includes palette and order generation. First-call, factory and preparation columns use medians of recorded samples; RSS is the largest worker peak and includes preparation/compilation. CPU fraction covers growth plus verification, so it cannot diagnose CPU frequency or memory stalls.

| Input                                                      | Candidate                    | First call (s) | Factory (s) | Preparation (s) | Peak RSS (GiB) | CPU fraction |
| ---------------------------------------------------------- | ---------------------------- | -------------: | ----------: | --------------: | -------------: | -----------: |
| `allrgb_audit_canvas_q1_cd2_pdinf_full`                    | `selected`                   |          6.970 |           — |          13.766 |          7.089 |        0.998 |
| `allrgb_audit_canvas_q1_cd2_pdinf_full`                    | `canvas_hybrid8`             |          6.802 |           — |          13.492 |          6.738 |        0.999 |
| `allrgb_audit_canvas_q1_cd2_pdinf_full`                    | `canvas_hybrid_scan8`        |          7.112 |           — |          13.772 |          7.285 |        0.999 |
| `allrgb_audit_canvas_q1_cd2_pdinf_full`                    | `canvas_hybrid_scan128`      |          7.055 |           — |          13.858 |          7.306 |        0.999 |
| `allrgb_audit_canvas_q1_cd2_pd1_full`                      | `selected`                   |          7.018 |           — |          14.085 |          5.059 |        0.999 |
| `allrgb_audit_canvas_q1_cd2_pd1_full`                      | `canvas_hybrid8`             |          6.882 |           — |          14.183 |          4.996 |        0.999 |
| `allrgb_audit_canvas_q1_cd2_pd1_full`                      | `canvas_hybrid_scan8`        |          7.016 |           — |          14.098 |          5.062 |        0.999 |
| `allrgb_audit_canvas_q1_cd2_pd1_full`                      | `canvas_hybrid_scan128`      |          7.082 |           — |          14.184 |          5.075 |        0.999 |
| `allrgb_audit_canvas_q0_cd2_pdinf_full`                    | `selected`                   |          2.572 |           — |          11.121 |          7.775 |        0.991 |
| `allrgb_audit_canvas_q0_cd2_pdinf_full`                    | `canvas_hybrid8`             |          2.467 |           — |          10.942 |          9.315 |        0.997 |
| `allrgb_audit_canvas_q0_cd2_pdinf_full`                    | `canvas_hybrid_scan8`        |          2.527 |           — |          10.548 |          7.996 |        0.999 |
| `allrgb_audit_canvas_q0_cd2_pdinf_full`                    | `canvas_hybrid_scan128`      |          2.625 |           — |          10.960 |          7.752 |        1.000 |
| `allrgb_audit_canvas_q1_cd2_pd2_full`                      | `selected`                   |          6.938 |           — |          14.943 |          5.629 |        0.999 |
| `allrgb_audit_canvas_q1_cd2_pd2_full`                      | `canvas_hybrid8`             |          6.576 |           — |          15.153 |          5.192 |        0.999 |
| `allrgb_audit_canvas_q1_cd2_pd2_full`                      | `canvas_hybrid_scan8`        |          6.837 |           — |          15.153 |          5.254 |        0.999 |
| `allrgb_audit_canvas_q1_cd2_pd2_full`                      | `canvas_hybrid_scan128`      |          6.725 |           — |          15.082 |          5.224 |        0.999 |
| `allrgb_audit_canvas_q1_cdinf_pd2_full`                    | `selected`                   |          2.909 |           — |          12.565 |          5.042 |        0.999 |
| `allrgb_audit_canvas_q1_cdinf_pd2_full`                    | `canvas_hybrid8`             |          2.889 |           — |          12.066 |          4.979 |        0.999 |
| `allrgb_audit_canvas_q1_cdinf_pd2_full`                    | `canvas_hybrid_scan8`        |          3.074 |           — |          12.182 |          5.043 |        0.999 |
| `allrgb_audit_canvas_q1_cdinf_pd2_full`                    | `canvas_hybrid_scan128`      |          3.072 |           — |          11.761 |          5.042 |        0.999 |
| `allrgb_audit_canvas_q0_cd2_pd1_full`                      | `selected`                   |          2.532 |           — |          15.372 |          4.840 |        0.999 |
| `allrgb_audit_canvas_q0_cd2_pd1_full`                      | `canvas_hybrid8`             |          2.418 |           — |          15.436 |          4.777 |        0.999 |
| `allrgb_audit_canvas_q0_cd2_pd1_full`                      | `canvas_hybrid_scan8`        |          2.532 |           — |          15.572 |          4.840 |        0.999 |
| `allrgb_audit_canvas_q0_cd2_pd1_full`                      | `canvas_hybrid_scan128`      |          2.517 |           — |          15.406 |          4.716 |        0.999 |
| `allrgb_audit_canvas_q1_cd1_pd2_full`                      | `selected`                   |          3.008 |           — |          11.234 |          4.964 |        0.999 |
| `allrgb_audit_canvas_q1_cd1_pd2_full`                      | `canvas_hybrid8`             |          2.955 |           — |          11.372 |          5.025 |        0.999 |
| `allrgb_audit_canvas_q1_cd1_pd2_full`                      | `canvas_hybrid_scan8`        |          3.132 |           — |          11.057 |          5.089 |        0.999 |
| `allrgb_audit_canvas_q1_cd1_pd2_full`                      | `canvas_hybrid_scan128`      |          3.106 |           — |          11.196 |          4.964 |        0.999 |
| `allrgb_audit_canvas_q0_cd1_pd2_full`                      | `selected`                   |          2.544 |           — |          14.569 |          4.708 |        0.999 |
| `allrgb_audit_canvas_q0_cd1_pd2_full`                      | `canvas_hybrid8`             |          2.396 |           — |          14.720 |          4.642 |        0.999 |
| `allrgb_audit_canvas_q0_cd1_pd2_full`                      | `canvas_hybrid_scan8`        |          2.533 |           — |          14.440 |          4.723 |        0.999 |
| `allrgb_audit_canvas_q0_cd1_pd2_full`                      | `canvas_hybrid_scan128`      |          2.525 |           — |          14.641 |          4.707 |        0.999 |
| `allrgb_audit_canvas_q0_cd2_pd2_full`                      | `selected`                   |          2.628 |           — |          15.998 |          4.584 |        0.999 |
| `allrgb_audit_canvas_q0_cd2_pd2_full`                      | `canvas_hybrid8`             |          2.522 |           — |          16.106 |          4.391 |        0.999 |
| `allrgb_audit_canvas_q0_cd2_pd2_full`                      | `canvas_hybrid_scan8`        |          2.530 |           — |          15.892 |          4.583 |        0.999 |
| `allrgb_audit_canvas_q0_cd2_pd2_full`                      | `canvas_hybrid_scan128`      |          2.466 |           — |          15.426 |          4.583 |        0.999 |
| `allrgb_audit_canvas_q0_cdinf_pd2_full`                    | `selected`                   |          2.829 |           — |          13.380 |          3.957 |        1.000 |
| `allrgb_audit_canvas_q0_cdinf_pd2_full`                    | `canvas_hybrid8`             |          2.731 |           — |          13.220 |          3.890 |        1.000 |
| `allrgb_audit_canvas_q0_cdinf_pd2_full`                    | `canvas_hybrid_scan8`        |          2.867 |           — |          13.397 |          3.957 |        0.999 |
| `allrgb_audit_canvas_q0_cdinf_pd2_full`                    | `canvas_hybrid_scan128`      |          2.801 |           — |          12.925 |          3.957 |        1.000 |
| `allrgb_audit_confirmation_cd2_a0_a_q0`                    | `audit_selected`             |          6.323 |       0.163 |          11.442 |          3.946 |        0.999 |
| `allrgb_audit_confirmation_cd2_a0_a_q0`                    | `template4_grid128_box_o128` |          6.285 |       0.158 |          11.578 |          3.954 |        0.999 |
| `allrgb_audit_confirmation_cd1_a1_mx_q0`                   | `audit_selected`             |          6.151 |       0.185 |          15.047 |          4.765 |        0.999 |
| `allrgb_audit_confirmation_cd1_a1_mx_q0`                   | `audit_guard64_tight`        |          4.213 |       0.180 |          14.922 |          4.885 |        0.999 |
| `allrgb_audit_confirmation_cd2_a1_mn_q1`                   | `audit_selected`             |          5.872 |       0.159 |          12.202 |          4.960 |        0.999 |
| `allrgb_audit_confirmation_cd2_a1_mn_q1`                   | `template4_grid256_box_o128` |          5.885 |       0.158 |          12.169 |          5.013 |        0.999 |
| `allrgb_audit_confirmation_cdinf_a0_a_q0`                  | `audit_selected`             |          6.523 |       0.188 |          14.575 |          4.706 |        0.999 |
| `allrgb_audit_confirmation_cdinf_a0_a_q0`                  | `audit_guard128_adaptive`    |          6.522 |       0.189 |          14.528 |          4.713 |        0.999 |
| `allrgb_audit_canvas_attack_full_checkerboard_a2_q0_cd2`   | `audit_selected`             |          2.398 |       0.004 |          13.826 |          4.437 |        0.999 |
| `allrgb_audit_canvas_attack_full_checkerboard_a2_q0_cd2`   | `canvas_hybrid_scan128`      |          2.415 |       0.004 |          13.779 |          4.436 |        0.999 |
| `allrgb_audit_canvas_attack_full_checkerboard_a2_q0_cd2`   | `audit_canvas_tree`          |          2.294 |       0.004 |          13.793 |          4.372 |        0.999 |
| `allrgb_audit_canvas_attack_full_shell_zipper_a2_q0_cdinf` | `audit_selected`             |          2.445 |       0.005 |          12.654 |          4.143 |        0.999 |
| `allrgb_audit_canvas_attack_full_shell_zipper_a2_q0_cdinf` | `canvas_hybrid_scan128`      |          2.456 |       0.006 |          12.505 |          4.143 |        0.999 |
| `allrgb_audit_canvas_attack_full_shell_zipper_a2_q0_cdinf` | `audit_canvas_tree`          |          2.329 |       0.005 |          13.299 |          4.077 |        0.999 |
| `allrgb_audit_known_metricinf_shuffle`                     | `selected`                   |          2.107 |           — |          10.590 |          4.616 |        0.998 |
| `allrgb_audit_known_metricinf_shuffle`                     | `audit_guard64_hierarchy`    |          4.970 |           — |          10.664 |          3.816 |        0.999 |
| `allrgb_audit_known_metricinf_shuffle`                     | `audit_guard128_hierarchy`   |          4.952 |           — |          10.508 |          4.008 |        0.999 |
| `allrgb_audit_known_metricinf_shuffle`                     | `grid128_box`                |          2.064 |           — |          10.454 |          3.763 |        0.999 |
| `allrgb_audit_known_metric1_shuffle`                       | `selected`                   |          2.028 |           — |          10.638 |          4.616 |        0.999 |
| `allrgb_audit_known_metric1_shuffle`                       | `audit_guard64_hierarchy`    |          4.899 |           — |          10.784 |          3.816 |        0.999 |
| `allrgb_audit_known_metric1_shuffle`                       | `audit_guard128_hierarchy`   |          5.114 |           — |          10.813 |          4.083 |        0.999 |
| `allrgb_audit_known_metric1_shuffle`                       | `grid128_box`                |          2.001 |           — |          11.183 |          3.743 |        0.999 |
| `allrgb_audit_known_metricinf_hue`                         | `selected`                   |          2.047 |           — |          14.952 |          5.575 |        0.999 |
| `allrgb_audit_known_metricinf_hue`                         | `audit_guard64_hierarchy`    |          5.032 |           — |          15.181 |          4.766 |        0.999 |
| `allrgb_audit_known_metricinf_hue`                         | `audit_guard128_hierarchy`   |          5.108 |           — |          15.724 |          4.705 |        0.999 |
| `allrgb_audit_known_metricinf_hue`                         | `grid128_box`                |          2.114 |           — |          15.070 |          4.716 |        0.999 |
| `allrgb_audit_known_metric1_hue`                           | `selected`                   |          1.988 |           — |          15.289 |          5.575 |        0.999 |
| `allrgb_audit_known_metric1_hue`                           | `audit_guard64_hierarchy`    |          4.950 |           — |          15.721 |          4.655 |        0.999 |
| `allrgb_audit_known_metric1_hue`                           | `audit_guard128_hierarchy`   |          4.920 |           — |          15.597 |          5.022 |        0.999 |
| `allrgb_audit_known_metric1_hue`                           | `grid128_box`                |          2.007 |           — |          15.730 |          4.702 |        0.999 |
| `allrgb_audit_linf_fallback_mx_full`                       | `audit_guard128_adaptive`    |          6.232 |           — |          15.092 |          5.139 |        0.999 |
| `allrgb_audit_linf_fallback_mx_full`                       | `audit_guard128_tight`       |          4.280 |           — |          14.768 |          5.942 |        0.994 |
| `allrgb_audit_linf_fallback_a_full`                        | `audit_guard128_adaptive`    |          6.155 |           — |          12.004 |          4.929 |        0.999 |
| `allrgb_audit_linf_fallback_a_full`                        | `audit_guard128_tight`       |          4.185 |           — |          12.101 |          5.636 |        0.999 |
| `allrgb_audit_lp_full_a0_q0_cd1.5`                         | `selected`                   |          2.098 |           — |          10.251 |          4.616 |        0.999 |
| `allrgb_audit_lp_full_a0_q0_cd1.5`                         | `tight`                      |          2.638 |           — |          10.530 |          4.554 |        0.999 |
| `allrgb_audit_lp_full_a0_q0_cd1.5`                         | `rebuild`                    |          2.661 |           — |          10.361 |          4.551 |        0.999 |
| `allrgb_audit_lp_full_a0_q1_cd1.5`                         | `selected`                   |          1.987 |           — |          15.201 |          5.582 |        0.999 |
| `allrgb_audit_lp_full_a0_q1_cd1.5`                         | `tight`                      |          2.660 |           — |          15.272 |          5.611 |        0.999 |
| `allrgb_audit_lp_full_a0_q1_cd1.5`                         | `rebuild`                    |          2.661 |           — |          15.324 |          5.598 |        0.999 |
| `allrgb_audit_lp_full_a0_q0_cd3`                           | `selected`                   |          1.983 |           — |          15.037 |          5.602 |        0.999 |
| `allrgb_audit_lp_full_a0_q0_cd3`                           | `tight`                      |          2.648 |           — |          15.334 |          5.594 |        0.999 |
| `allrgb_audit_lp_full_a0_q0_cd3`                           | `rebuild`                    |          2.661 |           — |          14.756 |          5.602 |        0.999 |
| `allrgb_audit_lp_full_a0_q1_cd3`                           | `selected`                   |          2.019 |           — |          10.966 |          4.994 |        0.999 |
| `allrgb_audit_lp_full_a0_q1_cd3`                           | `tight`                      |          2.867 |           — |          11.873 |          4.928 |        0.999 |
| `allrgb_audit_lp_full_a0_q1_cd3`                           | `rebuild`                    |          2.782 |           — |          10.712 |          4.929 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a0_q0_order3`              | `audit_guard64_adaptive`     |          6.704 |           — |          14.324 |          4.831 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a0_q0_order3`              | `audit_guard128_adaptive`    |          6.606 |           — |          14.894 |          4.712 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a0_q0_order3`              | `audit_guard128_tight`       |          4.600 |           — |          15.211 |          6.137 |        0.996 |
| `allrgb_audit_metric_full_cdinf_a0_q0_order3`              | `grid128_box`                |          1.972 |           — |          15.156 |          4.725 |        0.999 |
| `allrgb_audit_metric_full_cd1_a1_mn_q1`                    | `selected`                   |          2.392 |           — |          12.271 |          4.819 |            — |
| `allrgb_audit_metric_full_cd1_a1_mn_q1`                    | `audit_guard128_adaptive`    |          6.254 |           — |          12.274 |          4.912 |        0.999 |
| `allrgb_audit_metric_full_cd1_a1_mn_q1`                    | `audit_guard256_adaptive`    |          6.432 |           — |          11.935 |          4.962 |        0.999 |
| `allrgb_audit_metric_full_cd1_a1_mn_q1`                    | `audit_guard128_tight`       |          4.221 |           — |          12.433 |          5.518 |        0.999 |
| `allrgb_audit_metric_full_cd1_a1_md_q1`                    | `selected`                   |          2.533 |           — |          14.429 |          5.570 |        0.999 |
| `allrgb_audit_metric_full_cd1_a1_md_q1`                    | `audit_guard128_adaptive`    |          6.360 |           — |          14.443 |          4.568 |        0.999 |
| `allrgb_audit_metric_full_cd1_a1_md_q1`                    | `audit_guard256_adaptive`    |          6.347 |           — |          14.386 |          5.332 |        0.999 |
| `allrgb_audit_metric_full_cd1_a1_md_q1`                    | `audit_guard128_tight`       |          4.408 |           — |          14.435 |          6.031 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a2_q1_j1e-09`              | `selected`                   |          2.922 |           — |          15.393 |          5.553 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a2_q1_j1e-09`              | `grid512_box`                |          2.705 |           — |          14.951 |          6.052 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a2_q1_j1e-09`              | `audit_spreadguard128`       |          4.744 |           — |          14.983 |          4.774 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a2_q1_j1e-09`              | `audit_spreadguard512`       |          4.481 |           — |          14.954 |          5.275 |        0.999 |
| `allrgb_audit_metric_full_cd1_a0_q1`                       | `selected`                   |          1.961 |           — |          15.295 |          5.583 |        0.999 |
| `allrgb_audit_metric_full_cd1_a0_q1`                       | `audit_guard128_adaptive`    |          6.550 |           — |          14.181 |          4.693 |        0.999 |
| `allrgb_audit_metric_full_cd1_a0_q1`                       | `audit_guard256_adaptive`    |          6.550 |           — |          15.089 |          4.880 |        0.999 |
| `allrgb_audit_metric_full_cd1_a0_q1`                       | `audit_guard128_tight`       |          4.578 |           — |          15.261 |          4.778 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a1_mx_q1`                  | `selected`                   |          2.382 |           — |          14.506 |          5.573 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a1_mx_q1`                  | `audit_guard128_adaptive`    |          6.203 |           — |          14.140 |          4.664 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a1_mx_q1`                  | `audit_guard256_adaptive`    |          6.242 |           — |          14.534 |          4.733 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a1_mx_q1`                  | `audit_guard128_tight`       |          4.498 |           — |          13.944 |          6.025 |        0.998 |
| `allrgb_audit_metric_full_cd1_a2_q1_j1e-09`                | `selected`                   |          2.936 |           — |          14.570 |          5.553 |        0.999 |
| `allrgb_audit_metric_full_cd1_a2_q1_j1e-09`                | `grid512_box`                |          2.524 |           — |          15.194 |          6.034 |        0.999 |
| `allrgb_audit_metric_full_cd1_a2_q1_j1e-09`                | `audit_spreadguard128`       |          4.439 |           — |          15.177 |          5.150 |        0.999 |
| `allrgb_audit_metric_full_cd1_a2_q1_j1e-09`                | `audit_spreadguard512`       |          4.444 |           — |          15.223 |          5.665 |        0.999 |
| `allrgb_audit_metric_full_cd1_a1_mx_q0`                    | `selected`                   |          2.398 |           — |          15.276 |          5.782 |        0.999 |
| `allrgb_audit_metric_full_cd1_a1_mx_q0`                    | `audit_guard64_adaptive`     |          6.181 |           — |          15.221 |          4.955 |        0.999 |
| `allrgb_audit_metric_full_cd1_a1_mx_q0`                    | `audit_guard128_adaptive`    |          6.198 |           — |          15.239 |          4.720 |        0.999 |
| `allrgb_audit_metric_full_cd1_a1_mx_q0`                    | `audit_guard128_tight`       |          4.255 |           — |          14.989 |          6.116 |        0.997 |
| `allrgb_audit_metric_full_cdinf_a0_q1`                     | `selected`                   |          1.959 |           — |          15.196 |          5.584 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a0_q1`                     | `audit_guard128_adaptive`    |          6.815 |           — |          14.759 |          4.691 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a0_q1`                     | `audit_guard256_adaptive`    |          6.809 |           — |          14.707 |          4.753 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a0_q1`                     | `audit_guard128_tight`       |          4.800 |           — |          14.844 |          4.638 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a1_mn_q1`                  | `selected`                   |          2.580 |           — |          12.002 |          5.194 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a1_mn_q1`                  | `audit_guard128_adaptive`    |          6.475 |           — |          11.981 |          4.904 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a1_mn_q1`                  | `audit_guard256_adaptive`    |          6.255 |           — |          11.814 |          4.958 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a1_mn_q1`                  | `audit_guard128_tight`       |          4.275 |           — |          12.266 |          5.643 |        0.998 |
| `allrgb_audit_metric_full_cd1_a0_q0_order3`                | `audit_guard64_adaptive`     |          6.594 |           — |          15.280 |          4.706 |        0.999 |
| `allrgb_audit_metric_full_cd1_a0_q0_order3`                | `audit_guard128_adaptive`    |          6.573 |           — |          15.215 |          4.712 |        0.999 |
| `allrgb_audit_metric_full_cd1_a0_q0_order3`                | `audit_guard128_tight`       |          4.588 |           — |          15.231 |          6.137 |        0.999 |
| `allrgb_audit_metric_full_cd1_a0_q0_order3`                | `grid128_box`                |          1.952 |           — |          15.059 |          4.711 |        0.999 |
| `allrgb_audit_metric_full_cd1_a0_q0_order0`                | `audit_guard64_adaptive`     |          6.531 |           — |          10.289 |          3.872 |        0.999 |
| `allrgb_audit_metric_full_cd1_a0_q0_order0`                | `audit_guard128_adaptive`    |          6.557 |           — |          10.578 |          4.322 |        0.999 |
| `allrgb_audit_metric_full_cd1_a0_q0_order0`                | `audit_guard128_tight`       |          4.563 |           — |          10.575 |          5.178 |        0.999 |
| `allrgb_audit_metric_full_cd1_a0_q0_order0`                | `grid128_box`                |          1.927 |           — |          10.686 |          3.741 |        0.999 |
| `allrgb_audit_metric_full_cd1_a2_q1_j0`                    | `selected`                   |          2.890 |           — |          15.180 |          5.554 |        0.999 |
| `allrgb_audit_metric_full_cd1_a2_q1_j0`                    | `grid512_box`                |          2.528 |           — |          15.389 |          5.659 |        0.999 |
| `allrgb_audit_metric_full_cd1_a2_q1_j0`                    | `audit_spreadguard128`       |          4.496 |           — |          15.159 |          4.790 |        0.999 |
| `allrgb_audit_metric_full_cd1_a2_q1_j0`                    | `audit_spreadguard512`       |          4.779 |           — |          15.263 |          5.087 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a1_x_q0`                   | `selected`                   |          2.563 |           — |           9.998 |          4.677 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a1_x_q0`                   | `audit_guard64_adaptive`     |          6.272 |           — |          10.513 |          3.997 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a1_x_q0`                   | `audit_guard128_adaptive`    |          6.244 |           — |          10.636 |          4.284 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a1_x_q0`                   | `audit_guard128_tight`       |          4.309 |           — |          10.687 |          5.183 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a0_q0_order0`              | `audit_guard64_adaptive`     |          6.553 |           — |          10.701 |          3.872 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a0_q0_order0`              | `audit_guard128_adaptive`    |          6.524 |           — |          10.449 |          4.268 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a0_q0_order0`              | `audit_guard128_tight`       |          4.567 |           — |          10.597 |          5.178 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a0_q0_order0`              | `grid128_box`                |          1.935 |           — |          10.649 |          3.759 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a2_q1_j0`                  | `selected`                   |          2.903 |           — |          15.205 |          5.553 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a2_q1_j0`                  | `grid512_box`                |          2.556 |           — |          15.083 |          6.050 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a2_q1_j0`                  | `audit_spreadguard128`       |          4.469 |           — |          15.085 |          5.141 |        0.999 |
| `allrgb_audit_metric_full_cdinf_a2_q1_j0`                  | `audit_spreadguard512`       |          4.616 |           — |          14.751 |          5.269 |        0.999 |
| `allrgb_audit_pixel_l3_full_q0`                            | `selected`                   |              — |           — |               — |              — |            — |
| `allrgb_audit_pixel_l3_full_q0`                            | `canvas_l3_scan32`           |              — |           — |               — |              — |            — |
| `allrgb_audit_pixel_l3_full_q0`                            | `canvas_l3_tree`             |              — |           — |               — |              — |            — |
| `allrgb_audit_pixel_l3_full_q1`                            | `selected`                   |              — |           — |               — |              — |            — |
| `allrgb_audit_pixel_l3_full_q1`                            | `canvas_l3_scan32`           |              — |           — |               — |              — |            — |
| `allrgb_audit_pixel_l3_full_q1`                            | `canvas_l3_tree`             |              — |           — |               — |              — |            — |
| `allrgb_audit_pixel_l3_growth_full_q0`                     | `selected`                   |          2.879 |           — |          11.616 |          4.526 |        0.999 |
| `allrgb_audit_pixel_l3_growth_full_q0`                     | `canvas_l3_scan32`           |          2.491 |           — |          11.489 |          3.956 |        0.999 |
| `allrgb_audit_pixel_l3_growth_full_q0`                     | `canvas_l3_tree`             |          2.354 |           — |          11.743 |          3.890 |        0.999 |
| `allrgb_audit_pixel_l3_growth_full_q1`                     | `selected`                   |          8.005 |           — |          12.094 |          5.646 |        0.999 |
| `allrgb_audit_pixel_l3_growth_full_q1`                     | `canvas_l3_scan32`           |          6.809 |           — |          12.276 |          5.079 |        0.998 |
| `allrgb_audit_pixel_l3_growth_full_q1`                     | `canvas_l3_tree`             |          6.663 |           — |          12.159 |          4.996 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_mr_q1`                       | `audit_selected`             |          6.360 |       0.193 |          14.538 |          5.322 |        0.994 |
| `allrgb_audit_reserved_cd1_a1_mr_q1`                       | `audit_guard128_tight`       |          4.315 |       0.181 |          12.680 |          5.408 |        0.998 |
| `allrgb_audit_reserved_cd1_a1_mr_q1`                       | `audit_guard256_adaptive`    |          6.304 |       0.185 |          12.709 |          5.469 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_md_q0`                     | `audit_selected`             |          6.335 |       0.189 |          11.634 |          4.408 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_md_q0`                     | `audit_guard64_tight`        |          4.353 |       0.184 |          11.500 |          5.262 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_md_q0`                     | `audit_guard128_adaptive`    |          6.341 |       0.189 |          11.576 |          4.424 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mx_q0`                       | `audit_selected`             |          5.921 |       0.160 |          12.394 |          4.068 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mx_q0`                       | `template4_grid128_box_o128` |          5.891 |       0.158 |          12.203 |          4.267 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mx_q0`                       | `adaptive128_32`             |          3.820 |       0.005 |          11.067 |          3.939 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_mn_q1`                     | `audit_selected`             |          4.295 |       0.184 |          14.570 |          6.014 |        0.995 |
| `allrgb_audit_reserved_cdinf_a1_mn_q1`                     | `audit_guard128_adaptive`    |          6.480 |       0.194 |          14.984 |          4.585 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_mn_q1`                     | `audit_guard256_adaptive`    |          6.221 |       0.190 |          14.503 |          4.631 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_md_q0`                       | `audit_selected`             |          6.052 |       0.159 |          10.599 |          3.993 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_md_q0`                       | `template4_grid128_box_o128` |          6.080 |       0.159 |          10.693 |          4.239 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_md_q0`                       | `adaptive128_32`             |          3.952 |       0.005 |          10.738 |          3.864 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_mn_q0`                     | `audit_selected`             |          6.214 |       0.189 |          15.802 |          4.087 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_mn_q0`                     | `audit_guard64_tight`        |          4.226 |       0.184 |          15.860 |          5.642 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_mn_q0`                     | `audit_guard128_adaptive`    |          6.205 |       0.193 |          15.652 |          4.090 |        0.999 |
| `allrgb_audit_reserved_cd1_a0_a_q0`                        | `audit_selected`             |          6.518 |       0.185 |          10.520 |          3.872 |        0.999 |
| `allrgb_audit_reserved_cd1_a0_a_q0`                        | `audit_guard64_tight`        |          4.566 |       0.180 |          10.711 |          3.803 |        0.999 |
| `allrgb_audit_reserved_cd1_a0_a_q0`                        | `audit_guard128_adaptive`    |          6.501 |       0.185 |          10.465 |          4.311 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_mn_q0`                       | `audit_selected`             |          6.205 |       0.191 |          14.447 |          4.456 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_mn_q0`                       | `audit_guard64_tight`        |          4.259 |       0.180 |          14.459 |          6.009 |        0.998 |
| `allrgb_audit_reserved_cd1_a1_mn_q0`                       | `audit_guard128_adaptive`    |          6.213 |       0.185 |          14.346 |          4.461 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_x_q0`                        | `audit_selected`             |          6.218 |       0.185 |          11.549 |          4.382 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_x_q0`                        | `audit_guard64_tight`        |          4.247 |       0.181 |          11.572 |          5.258 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_x_q0`                        | `audit_guard128_adaptive`    |          6.240 |       0.186 |          11.759 |          4.388 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_mx_q1`                       | `audit_selected`             |          6.392 |       0.205 |          14.746 |          5.294 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_mx_q1`                       | `audit_guard128_tight`       |          4.336 |       0.182 |          14.526 |          4.662 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_mx_q1`                       | `audit_guard256_adaptive`    |          6.242 |       0.185 |          14.455 |          5.479 |        0.999 |
| `allrgb_audit_reserved_cd2_a0_a_q0`                        | `audit_selected`             |          6.529 |       0.158 |          11.814 |          3.946 |        0.999 |
| `allrgb_audit_reserved_cd2_a0_a_q0`                        | `template4_grid128_box_o128` |          6.294 |       0.158 |          11.384 |          3.952 |        0.999 |
| `allrgb_audit_reserved_cd2_a0_a_q0`                        | `adaptive128_32`             |          4.152 |       0.005 |          11.399 |          3.815 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mx_q1`                       | `audit_selected`             |          5.935 |       0.159 |          12.530 |          4.876 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mx_q1`                       | `template4_grid256_box_o128` |          5.921 |       0.158 |          12.216 |          4.940 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mx_q1`                       | `adaptive256_32`             |          3.863 |       0.005 |          12.190 |          4.350 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_md_q1`                     | `audit_selected`             |          4.423 |       0.183 |          16.696 |          6.020 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_md_q1`                     | `audit_guard128_adaptive`    |          6.393 |       0.188 |          16.501 |          4.576 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_md_q1`                     | `audit_guard256_adaptive`    |          6.369 |       0.189 |          16.418 |          4.635 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_a_q1`                      | `audit_selected`             |          6.139 |       0.189 |          11.809 |          6.028 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_a_q1`                      | `audit_guard128_tight`       |          4.182 |       0.184 |          11.837 |          6.518 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_a_q1`                      | `audit_guard256_adaptive`    |          6.151 |       0.189 |          11.883 |          6.018 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mr_q1`                       | `audit_selected`             |          6.014 |       0.159 |          10.425 |          4.949 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mr_q1`                       | `template4_grid256_box_o128` |          5.978 |       0.158 |          10.444 |          4.996 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mr_q1`                       | `adaptive256_32`             |          3.916 |       0.004 |          10.452 |          4.976 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_mr_q1`                     | `audit_selected`             |          6.311 |       0.195 |          11.272 |          9.515 |        0.991 |
| `allrgb_audit_reserved_cdinf_a1_mr_q1`                     | `audit_guard128_tight`       |          4.322 |       0.183 |          10.821 |          9.687 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_mr_q1`                     | `audit_guard256_adaptive`    |          6.312 |       0.189 |          10.768 |          9.924 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mr_q0`                       | `audit_selected`             |          6.034 |       0.158 |          11.773 |          5.581 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mr_q0`                       | `template4_grid128_box_o128` |          5.984 |       0.158 |          11.883 |          5.737 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mr_q0`                       | `adaptive128_32`             |          3.896 |       0.005 |          11.776 |          5.068 |        0.999 |
| `allrgb_audit_reserved_cd2_a2_a_q1`                        | `audit_selected`             |          7.026 |       0.010 |          14.243 |          5.062 |        0.999 |
| `allrgb_audit_reserved_cd2_a2_a_q1`                        | `grid512_box`                |          2.582 |       0.004 |          14.356 |          5.346 |        0.999 |
| `allrgb_audit_reserved_cd2_a2_a_q1`                        | `audit_canvas_tree`          |          6.736 |       0.010 |          14.053 |          4.995 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_x_q0`                        | `audit_selected`             |          5.979 |       0.157 |          14.450 |          4.863 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_x_q0`                        | `template4_grid128_box_o128` |          5.970 |       0.158 |          14.435 |          4.872 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_x_q0`                        | `adaptive128_32`             |          3.911 |       0.005 |          13.428 |          4.693 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_a_q0`                        | `audit_selected`             |          5.903 |       0.161 |           9.043 |          4.197 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_a_q0`                        | `template4_grid128_box_o128` |          5.865 |       0.158 |           9.086 |          4.205 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_a_q0`                        | `adaptive128_32`             |          3.753 |       0.004 |           9.045 |          4.313 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_x_q0`                      | `audit_selected`             |          6.255 |       0.188 |          12.734 |          4.627 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_x_q0`                      | `audit_guard64_tight`        |          4.309 |       0.183 |          12.745 |          4.571 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_x_q0`                      | `audit_guard128_adaptive`    |          6.255 |       0.189 |          12.649 |          4.636 |        1.000 |
| `allrgb_audit_reserved_cdinf_a1_mx_q0`                     | `audit_selected`             |          6.527 |       0.204 |          12.699 |          7.333 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_mx_q0`                     | `audit_guard64_tight`        |          4.428 |       0.184 |          12.936 |          9.263 |        0.993 |
| `allrgb_audit_reserved_cdinf_a1_mx_q0`                     | `audit_guard128_adaptive`    |          6.534 |       0.202 |          12.252 |          8.857 |        1.000 |
| `allrgb_audit_reserved_cdinf_a1_a_q0`                      | `audit_selected`             |          6.477 |       0.190 |          13.440 |          5.388 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_a_q0`                      | `audit_guard64_tight`        |          4.234 |       0.184 |          12.690 |          5.385 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_a_q0`                      | `audit_guard128_adaptive`    |          6.222 |       0.189 |          12.717 |          5.395 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_a_q1`                        | `audit_selected`             |          7.582 |       0.185 |          10.470 |          4.956 |        0.997 |
| `allrgb_audit_reserved_cd1_a1_a_q1`                        | `audit_guard128_tight`       |          4.362 |       0.181 |          11.017 |          4.900 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_a_q1`                        | `audit_guard256_adaptive`    |          6.339 |       0.187 |          11.007 |          5.084 |        0.999 |
| `allrgb_audit_reserved_cdinf_a2_a_q0`                      | `audit_selected`             |          2.567 |       0.005 |          12.401 |          3.956 |        0.999 |
| `allrgb_audit_reserved_cdinf_a2_a_q0`                      | `grid128_box`                |          2.652 |       0.005 |          12.666 |          4.111 |        0.999 |
| `allrgb_audit_reserved_cdinf_a2_a_q0`                      | `audit_canvas_tree`          |          2.409 |       0.005 |          12.438 |          3.890 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_mr_q0`                     | `audit_selected`             |          6.616 |       0.194 |          12.070 |          4.930 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_mr_q0`                     | `audit_guard64_tight`        |          4.361 |       0.183 |           9.592 |          5.764 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_mr_q0`                     | `audit_guard128_adaptive`    |          6.302 |       0.189 |           9.605 |          4.214 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_a_q1`                        | `audit_selected`             |          6.030 |       0.161 |          11.529 |          8.748 |        0.991 |
| `allrgb_audit_reserved_cd2_a1_a_q1`                        | `template4_grid256_box_o128` |          5.966 |       0.159 |          11.349 |          7.775 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_a_q1`                        | `adaptive256_32`             |          3.886 |       0.004 |          11.309 |          7.775 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_mn_q1`                       | `audit_selected`             |          6.390 |       0.186 |          11.307 |          3.722 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_mn_q1`                       | `audit_guard128_tight`       |          4.430 |       0.181 |          11.480 |          4.511 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_mn_q1`                       | `audit_guard256_adaptive`    |          6.426 |       0.187 |          11.685 |          3.756 |        0.999 |
| `allrgb_audit_reserved_cd2_a2_a_q0`                        | `audit_selected`             |          2.571 |       0.005 |          15.284 |          4.177 |        0.996 |
| `allrgb_audit_reserved_cd2_a2_a_q0`                        | `grid128_box`                |          2.714 |       0.004 |          15.652 |          4.189 |        0.999 |
| `allrgb_audit_reserved_cd2_a2_a_q0`                        | `audit_canvas_tree`          |          2.465 |       0.004 |          15.413 |          4.172 |        0.999 |
| `allrgb_audit_reserved_cdinf_a0_a_q1`                      | `audit_selected`             |          6.760 |       0.189 |          11.606 |          3.720 |        0.999 |
| `allrgb_audit_reserved_cdinf_a0_a_q1`                      | `audit_guard128_tight`       |          4.752 |       0.183 |          11.494 |          3.719 |        0.999 |
| `allrgb_audit_reserved_cdinf_a0_a_q1`                      | `audit_guard256_adaptive`    |          6.738 |       0.195 |          11.190 |          3.721 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_md_q1`                       | `audit_selected`             |          6.524 |       0.184 |          15.109 |          4.207 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_md_q1`                       | `audit_guard128_tight`       |          4.551 |       0.184 |          14.676 |          4.520 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_md_q1`                       | `audit_guard256_adaptive`    |          6.540 |       0.185 |          15.006 |          4.239 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_x_q1`                      | `audit_selected`             |          4.450 |       0.184 |          12.524 |          4.535 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_x_q1`                      | `audit_guard128_adaptive`    |          6.489 |       0.189 |          12.425 |          3.776 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_x_q1`                      | `audit_guard256_adaptive`    |          6.481 |       0.189 |          12.543 |          3.844 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_mx_q0`                       | `audit_selected`             |          7.108 |       0.223 |          15.605 |          4.222 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_mx_q0`                       | `audit_guard64_tight`        |          4.498 |       0.183 |          15.723 |          4.886 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_mx_q0`                       | `audit_guard128_adaptive`    |          6.385 |       0.186 |          15.620 |          4.601 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_md_q1`                       | `audit_selected`             |          6.351 |       0.157 |          13.560 |          4.750 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_md_q1`                       | `template4_grid256_box_o128` |          6.116 |       0.157 |          12.731 |          5.547 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_md_q1`                       | `adaptive256_32`             |          3.966 |       0.004 |          13.019 |          4.622 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_mr_q0`                       | `audit_selected`             |          6.163 |       0.190 |          10.395 |          7.996 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_mr_q0`                       | `audit_guard64_tight`        |          4.293 |       0.183 |          10.121 |          9.315 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_mr_q0`                       | `audit_guard128_adaptive`    |          6.176 |       0.184 |          10.202 |          9.354 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_x_q1`                        | `audit_selected`             |          6.242 |       0.184 |          16.110 |          4.576 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_x_q1`                        | `audit_guard128_tight`       |          4.280 |       0.179 |          16.282 |          6.020 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_x_q1`                        | `audit_guard256_adaptive`    |          6.215 |       0.185 |          16.128 |          4.637 |        0.999 |
| `allrgb_audit_reserved_cd1_a2_a_q0`                        | `audit_selected`             |          2.388 |       0.005 |          11.538 |          3.953 |        0.999 |
| `allrgb_audit_reserved_cd1_a2_a_q0`                        | `grid128_box`                |          2.494 |       0.004 |          11.628 |          4.092 |        0.999 |
| `allrgb_audit_reserved_cd1_a2_a_q0`                        | `audit_canvas_tree`          |          2.285 |       0.004 |          11.244 |          3.886 |        0.999 |
| `allrgb_audit_reserved_cd1_a2_a_q1`                        | `audit_selected`             |          4.452 |       0.185 |          13.361 |          9.626 |        0.998 |
| `allrgb_audit_reserved_cd1_a2_a_q1`                        | `grid512_box`                |          2.513 |       0.004 |          13.131 |          9.389 |        0.999 |
| `allrgb_audit_reserved_cd1_a2_a_q1`                        | `audit_canvas_tree`          |          4.332 |       0.181 |          13.279 |          9.317 |        0.999 |
| `allrgb_audit_reserved_cd1_a0_a_q1`                        | `audit_selected`             |          6.490 |       0.185 |          13.043 |          4.882 |        0.999 |
| `allrgb_audit_reserved_cd1_a0_a_q1`                        | `audit_guard128_tight`       |          4.734 |       0.188 |          12.880 |          4.824 |        0.999 |
| `allrgb_audit_reserved_cd1_a0_a_q1`                        | `audit_guard256_adaptive`    |          6.493 |       0.190 |          12.953 |          4.757 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mn_q0`                       | `audit_selected`             |          5.863 |       0.157 |          12.570 |          4.966 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mn_q0`                       | `template4_grid128_box_o128` |          5.883 |       0.157 |          12.654 |          4.978 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mn_q0`                       | `adaptive128_32`             |          3.815 |       0.004 |          12.583 |          4.349 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_md_q0`                       | `audit_selected`             |          6.388 |       0.188 |          15.331 |          4.084 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_md_q0`                       | `audit_guard64_tight`        |          4.378 |       0.180 |          15.491 |          5.641 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_md_q0`                       | `audit_guard128_adaptive`    |          6.326 |       0.185 |          15.453 |          4.683 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_a_q0`                        | `audit_selected`             |          6.137 |       0.185 |          11.712 |          5.584 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_a_q0`                        | `audit_guard64_tight`        |          4.172 |       0.180 |          11.761 |          6.513 |        0.999 |
| `allrgb_audit_reserved_cd1_a1_a_q0`                        | `audit_guard128_adaptive`    |          6.113 |       0.184 |          11.736 |          5.590 |        0.997 |
| `allrgb_audit_reserved_cd2_a0_a_q1`                        | `audit_selected`             |          6.373 |       0.159 |          16.343 |          4.708 |        0.999 |
| `allrgb_audit_reserved_cd2_a0_a_q1`                        | `template4_grid256_box_o128` |          6.880 |       0.165 |          16.473 |          4.629 |        0.995 |
| `allrgb_audit_reserved_cd2_a0_a_q1`                        | `adaptive256_32`             |          4.321 |       0.004 |          16.898 |          4.620 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_mx_q1`                     | `audit_selected`             |          4.312 |       0.183 |          15.263 |          6.017 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_mx_q1`                     | `audit_guard128_adaptive`    |          6.244 |       0.190 |          15.313 |          4.693 |        0.999 |
| `allrgb_audit_reserved_cdinf_a1_mx_q1`                     | `audit_guard256_adaptive`    |          6.246 |       0.189 |          15.400 |          4.756 |        0.999 |
| `allrgb_audit_reserved_cdinf_a2_a_q1`                      | `audit_selected`             |          4.537 |       0.188 |          12.097 |          5.082 |        0.999 |
| `allrgb_audit_reserved_cdinf_a2_a_q1`                      | `grid512_box`                |          2.627 |       0.005 |          12.330 |          4.974 |        0.999 |
| `allrgb_audit_reserved_cdinf_a2_a_q1`                      | `audit_canvas_tree`          |          4.417 |       0.187 |          12.159 |          5.019 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mn_q1`                       | `audit_selected`             |          5.970 |       0.158 |          12.281 |          4.960 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mn_q1`                       | `template4_grid256_box_o128` |          6.013 |       0.160 |          12.327 |          5.013 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_mn_q1`                       | `adaptive256_32`             |          3.879 |       0.005 |          11.996 |          4.368 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_x_q1`                        | `audit_selected`             |          6.034 |       0.160 |          11.346 |          4.370 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_x_q1`                        | `template4_grid256_box_o128` |          6.022 |       0.159 |          11.192 |          4.536 |        0.999 |
| `allrgb_audit_reserved_cd2_a1_x_q1`                        | `adaptive256_32`             |          3.909 |       0.005 |          11.261 |          4.398 |        0.999 |
| `allrgb_audit_reserved_cdinf_a0_a_q0`                      | `audit_selected`             |          7.314 |       0.200 |          15.757 |          4.707 |        0.999 |
| `allrgb_audit_reserved_cdinf_a0_a_q0`                      | `audit_guard64_tight`        |          5.163 |       0.196 |          15.899 |          4.649 |        0.998 |
| `allrgb_audit_reserved_cdinf_a0_a_q0`                      | `audit_guard128_adaptive`    |          6.836 |       0.190 |          14.638 |          4.714 |        0.999 |
| `allrgb_audit_wild_reserved_2_a0_q1_cd1`                   | `audit_selected`             |          6.957 |       0.198 |          13.428 |          4.315 |        0.999 |
| `allrgb_audit_wild_reserved_2_a0_q1_cd1`                   | `audit_guard128_tight`       |          4.858 |       0.189 |          13.376 |          4.261 |        1.000 |
| `allrgb_audit_wild_reserved_2_a0_q1_cd1`                   | `audit_guard256_adaptive`    |          6.912 |       0.185 |          13.373 |          4.678 |        1.000 |
| `allrgb_audit_wild_reserved_1_a0_q0_cdinf`                 | `audit_selected`             |          6.822 |       0.197 |          11.110 |          3.946 |        1.000 |
| `allrgb_audit_wild_reserved_1_a0_q0_cdinf`                 | `audit_guard64_tight`        |          4.817 |       0.192 |          11.014 |          3.873 |        1.000 |
| `allrgb_audit_wild_reserved_1_a0_q0_cdinf`                 | `audit_guard128_adaptive`    |          6.533 |       0.196 |          11.160 |          4.363 |        0.999 |
| `allrgb_audit_wild_reserved_5_a1_q1_cdinf`                 | `audit_selected`             |          4.213 |       0.182 |          10.891 |          6.118 |        0.999 |
| `allrgb_audit_wild_reserved_5_a1_q1_cdinf`                 | `audit_guard128_adaptive`    |          6.151 |       0.190 |          10.865 |          4.673 |        0.999 |
| `allrgb_audit_wild_reserved_5_a1_q1_cdinf`                 | `audit_guard256_adaptive`    |          6.146 |       0.187 |          10.879 |          4.736 |        0.999 |
| `allrgb_audit_wild_reserved_0_a0_q0_cd1`                   | `audit_selected`             |          6.464 |       0.186 |          12.587 |          3.936 |        0.999 |
| `allrgb_audit_wild_reserved_0_a0_q0_cd1`                   | `audit_guard64_tight`        |          4.516 |       0.180 |          12.671 |          3.867 |        0.999 |
| `allrgb_audit_wild_reserved_0_a0_q0_cd1`                   | `audit_guard128_adaptive`    |          6.450 |       0.185 |          12.566 |          3.943 |        0.999 |
| `allrgb_audit_wild_reserved_6_a2_q1_cd1`                   | `audit_selected`             |          4.428 |       0.183 |          15.722 |          5.255 |        0.994 |
| `allrgb_audit_wild_reserved_6_a2_q1_cd1`                   | `grid512_box`                |          2.585 |       0.004 |          16.141 |          5.132 |        0.999 |
| `allrgb_audit_wild_reserved_6_a2_q1_cd1`                   | `audit_canvas_tree`          |          4.496 |       0.184 |          15.937 |          5.186 |        0.999 |
| `allrgb_audit_wild_reserved_4_a1_q0_cd1`                   | `audit_selected`             |          6.283 |       0.186 |          12.656 |          4.322 |        0.999 |
| `allrgb_audit_wild_reserved_4_a1_q0_cd1`                   | `audit_guard64_tight`        |          4.328 |       0.180 |          13.074 |          4.258 |        0.999 |
| `allrgb_audit_wild_reserved_4_a1_q0_cd1`                   | `audit_guard128_adaptive`    |          6.280 |       0.185 |          13.198 |          4.515 |        0.999 |
| `allrgb_audit_wild_reserved_3_a0_q1_cdinf`                 | `audit_selected`             |          6.771 |       0.191 |          14.471 |          4.801 |        0.999 |
| `allrgb_audit_wild_reserved_3_a0_q1_cdinf`                 | `audit_guard128_tight`       |          4.696 |       0.184 |          14.487 |          4.746 |        0.999 |
| `allrgb_audit_wild_reserved_3_a0_q1_cdinf`                 | `audit_guard256_adaptive`    |          6.977 |       0.196 |          14.615 |          4.865 |        0.999 |
| `allrgb_audit_wild_reserved_7_a2_q1_cdinf`                 | `audit_selected`             |          5.194 |       0.200 |          16.597 |          5.067 |        0.999 |
| `allrgb_audit_wild_reserved_7_a2_q1_cdinf`                 | `grid512_box`                |          2.992 |       0.006 |          17.105 |          4.962 |        0.999 |
| `allrgb_audit_wild_reserved_7_a2_q1_cdinf`                 | `audit_canvas_tree`          |          5.364 |       0.198 |          16.148 |          5.003 |        0.999 |
