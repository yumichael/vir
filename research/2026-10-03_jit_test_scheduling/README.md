# JIT test scheduling

This study measures full-suite JIT scheduling on Michael's local Mac and selects a separate profile for the smaller GitHub Actions runner. The test cases, assertions, production kernels, golden fixtures, and default exclusion of `large` tests remain unchanged. All valid candidate runs produced the same 1,716 passed and 718 skipped outcomes across 2,434 selected test IDs.

## Why compilation repeats

Numba dispatchers and the generated class/kernel factories reuse compilation inside each Python process. The production decorators do not enable persistent disk caching, so each fresh process compiles the signatures it reaches. More workers can reduce elapsed time while increasing total compilation work. Plain xdist `load` spreads cases without preserving these caches; `loadfile` retains file-local reuse but leaves expensive files indivisible.

The candidate uses xdist `loadgroup`: group by test file and explicitly parametrized NumPy scalar types. Cases that vary seeds, metrics, or other values stay together within a dtype combination; different dtype combinations can compile concurrently. Unparametrized cases retain file grouping. This is a scheduling heuristic, not a declaration of a kernel's complete specialization key. It keeps the expensive public parity file divisible without assigning each individual case independently. See [xdist distribution modes](https://pytest-xdist.readthedocs.io/en/stable/distribution.html).

Disk caching needs a separate correctness investigation for generated jitclasses and imported dependencies. In particular, [Numba documents that changes to imported functions may not invalidate a cache](https://numba.readthedocs.io/en/stable/developer/caching.html#caching-limitations). This experiment changes scheduling rather than the production compilation policy.

## Environment and method

Measurements used macOS 26.6.2 on Mac17,8, with 18 physical CPU cores and 48 GiB RAM. The machine reports six Super and twelve Performance cores. Python was 3.14.7; NumPy 2.5.3; Numba 0.67.0; llvmlite 0.49.0; pytest 9.1.1; pytest-xdist 3.8.0; Poe 0.48.0. Tests and kernels were read from the working tree based on `fee356d79c6b4dcf5ec5d558ad0983f4c05991d6`, including the previously staged xdist configuration.

Each timed run launched a fresh Poe/pytest process and fresh workers. Runs were sequential, with no competing test run. The parent measured elapsed time through process exit, including interpreter startup and shutdown. An observer recorded individual test outcomes, worker CPU time, actual Numba settings, and, in later runs, RSS once per second. The serial run's pytest summary was 888.09 seconds, but full process wall time was 912.70 seconds; comparing only pytest summaries would hide its shutdown cost.

The original user-reported 13:04 was not rerun before the initial optimization. The follow-up study measured serial as a control after the command had changed. It is a new measurement, not a reproduction of that original run.

The runner fingerprints the inputs and rejects mid-run changes. Earlier exploratory runs fingerprinted Python sources; the saved runner additionally covers golden data, configuration, the lockfile, and experiment scripts. No production implementation is copied: only the scheduling candidate and measurement observer live in this project. They import the current maintained tests and dependencies. Raw logs and per-worker observations are written outside the repository; compact evidence is retained in [measurements.json](results/measurements.json).

RSS values sum resident pages across workers, including shared pages. They are useful local comparisons, not predictions of physical memory required on CI. In particular, the local serial process peaked near 12.7 GiB RSS even though the existing serial CI suite passes on its 7 GB runner. CPU time covers worker processes; controller overhead is included in wall time but excluded from the worker resource totals. These runs are exploratory measurements, not repeated randomized trials or confidence intervals.

## Local results

All rows use two Numba execution threads per worker. Times are full fresh-process wall time.

| Workers | Distribution | Wall time | Worker CPU seconds | Sampled peak worker RSS |
| ------- | ------------ | --------- | ------------------ | ----------------------- |
| Serial  | none         | 15:13     | 875                | 12.70 GiB               |
| 4       | load         | 6:03      | 1,355              | Not sampled             |
| 4       | loadfile     | 5:35      | 1,211              | 14.02 GiB               |
| 4       | dtype groups | 5:25      | 1,207              | 14.46 GiB               |
| 6       | dtype groups | 4:08      | 1,348              | 15.72 GiB               |
| 8       | dtype groups | 3:32      | 1,518              | 15.22 GiB               |
| 2       | loadfile     | 9:02      | 1,036              | 14.48 GiB               |
| 3       | loadfile     | 6:43      | 1,110              | 14.92 GiB               |
| 3       | dtype groups | 6:31      | 1,107              | 14.35 GiB               |
| 12      | dtype groups | 3:33      | 1,691              | 15.84 GiB               |
| 18      | dtype groups | 3:34      | 1,746              | 18.14 GiB               |

At equal worker counts, whole-file scheduling beat plain `load`; dtype grouping improved on whole files. Eight grouped workers reduced elapsed time by 37% from four whole-file workers and by 77% from the measured serial run. Eight workers used more total CPU than six, but reduced elapsed time by another 15% without increasing the sampled memory peak in these runs. Twelve and eighteen workers plateaued at 3:33 and 3:34 while increasing CPU use, and eighteen increased the sampled memory peak to 18.14 GiB. Eight is therefore the selected local cap; smaller machines can override the worker count.

A preliminary four-worker `loadfile` comparison measured 333.64 seconds with one Numba thread, versus 334.53 and 335.25 seconds with two (pytest summaries only). That difference is too small to establish a useful performance advantage. The default remains two because `test_parallel_direct_conversions_match_serial` exercises actual concurrent Numba kernels. A single execution thread would reduce that concurrency coverage. Numba execution threads are separate from xdist worker processes; the compilation-heavy portion does not continuously use two compiler threads per worker. See [Numba's thread controls](https://numba.readthedocs.io/en/stable/user/threading-layer.html#setting-the-number-of-threads).

One early six-worker prototype failed to apply any grouping because it checked the worker's `dist` option, which xdist resets to `no`. Its 397.28-second result is retained with an exclusion reason, and is excluded from the comparison. Corrected candidate runs verified 102 matching groups on every worker. The normalized test-ID/outcome digest was `0d51a7fe3300a07d7170875abcb90e9e535fe222cc00e1354ee325ebb5d771a1` in every comparison run, including serial.

## CI evidence and limits

The workflow uses `macos-26`, which [GitHub documents as a standard ARM64 runner with three M1 CPUs, 7 GB RAM, and 14 GB SSD](https://docs.github.com/en/actions/reference/runners/github-hosted-runners). The table applies to this private repository too. The local Mac has substantially more resources, so its worker cap should not be copied into CI. The workflow retains macOS because exact golden outputs already depend on the supported numerical environment.

[Existing CI run 37175794348](https://github.com/yumichael/vir/actions/runs/37175794348) used the serial JIT command on image `macos-26-arm64` version `20260907.0351.1`. Its test job passed: the JIT summary was 1,375.51 seconds (22:56), and the complete JIT step took 1,422 seconds (23:42), with 1,716 passed, 718 skipped, and 19 deselected. The previous successful run's JIT step took 23:21. Dependency setup was only about 16 seconds in the inspected job; compilation/testing dominates.

The selected CI profile uses up to three grouped workers. Two whole-file workers took 9:02 locally and sampled 14.48 GiB RSS, versus 6:31 and 14.35 GiB for three grouped workers. The extra reduction in workers did not establish a memory benefit in this comparison, and cost 39% more wall time. Three workers match the hosted CPU count; the local eight-worker cap would oversubscribe it.

The three-worker local results compare scheduling choices at the hosted runner's CPU count, but do not emulate its CPU generation, memory limit, compression, or virtualization. New hosted timings require the updated workflow to run after a normal push. No new hosted speedup is claimed from local measurements.

## Final command validation

The maintained implementation was then tested using each command's actual defaults, with the observer but without the candidate scheduling plugin or worker-count overrides. `uv run poe test-jit` started eight workers and finished in 219.83 seconds (3:40). `uv run poe test-jit-ci` started three workers and finished in 392.70 seconds (6:33). These repeat the selected configurations with four additional scheduler tests; the earlier candidate timings were 212.11 and 390.65 seconds respectively. The final local command is approximately 76% faster than the measured serial control and 34% faster than four-worker `loadfile`.

Both commands passed 1,720 tests and skipped 718. Each worker collected the same 2,438 selected tests in 103 groups. Removing the four new scheduler checks from the recorded outcomes reproduced the original 2,434-test outcome list exactly, including its digest. All workers reported JIT enabled and two execution threads, even though the validation parent deliberately set `NUMBA_DISABLE_JIT=1`. Source fingerprints confirm that only `tests/conftest.py` and the two new scheduler modules changed among maintained Python inputs; production kernels and existing test bodies are unchanged.

The fast `poe test` pass finished in 42.71 seconds with 1,720 passed, 718 skipped, and 19 deselected. Strict type checking reported zero errors, warnings, or notes. Ruff, Markdown checks, and Prettier checks passed for the changed files. The serial `-n 0` override and parallel golden-recording rejection were also checked.

## Reproduction

From the repository root, use its current uv environment. The scripts do not pin an independent environment. Each case is `name:workers:distribution:numba_threads`; choose a new case name for every run. The observer imports psutil, already present in the development dependency lock through ipykernel.

```sh
uv run python research/2026-10-03_jit_test_scheduling/experiments/benchmark.py --output /tmp/vir-jit-new serial:0:no:2 load4:4:load:2 file4:4:loadfile:2 group8:8:loadgroup:2
uv run python research/2026-10-03_jit_test_scheduling/experiments/summarize.py /tmp/vir-jit-new
```

The benchmark explicitly overrides the task's worker count and distribution, and adds the frozen candidate plugin only for `loadgroup`. It retains full-suite collection and forwards the Numba execution thread count through the task's environment default. The local sandbox runs used `UV_NO_CACHE=1 UV_NO_SYNC=1 uv run --no-sync` to use the already installed environment without writing uv's external cache.
