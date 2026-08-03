# Custom random-number generation

Status: Planned

Created: 2026-08-02

## Outcome

Tori owns a versioned, non-cryptographic random-number service that works efficiently in ordinary Python and Numba, does not inherit random-stream behavior from NumPy, and supports deterministic indexed generation independent of evaluation order and parallel scheduling. End-to-end art systems continue to accept friendly integer seeds such as `0`; they convert the seed once to an opaque key and derive stable purpose-specific keys from it.

Rainbow Smoke uses the service instead of NumPy's `Generator`. Iris uses the same service for its core random constructs and domain-defined random functions under the contracts in the [Iris RNG specification](../systems/iris/spec/v0/spec_v0.8c.md#rng). Grid Trees and other existing legacy RNG users remain unchanged.

An **RNG version** is the complete reproducible random behavior: seed normalization, key representation and derivation, the raw generator and counter layout, bit-to-value conversions, distributions, and structural algorithms such as shuffle and sampling. Once published, an RNG version does not change; incompatible improvements introduce a new version.

## Decisions

### Decision points explicitly discussed in the design chat

Every decision point in this subsection was explicitly discussed in the chat that produced this plan. Entries marked open were deliberately left unresolved rather than decided implicitly.

| Decision point                     | Resolution                                                                                                                                                                                                                                                                                                              |
| ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Tori-owned RNG versus NumPy RNG    | Migrated systems use a Tori-owned implementation. This avoids depending on NumPy's cross-version stream policy and provides the indexed semantics required by Iris.                                                                                                                                                     |
| Raw generator algorithm            | **Open.** Threefry, Philox, and SplitMix64 were compared. Prototype Threefry2x64-20 and Philox4x32-10, use SplitMix64 as a speed baseline, and select the RNG-v1 backend from conformance and representative Numba benchmarks.                                                                                          |
| Runtime algorithm abstraction      | Keys and samplers hide the raw algorithm, but the selected backend is static for an RNG version. Keys do not carry a runtime algorithm tag, and hot kernels do not dispatch dynamically.                                                                                                                                |
| Key model                          | Compiled code receives an immutable, opaque-by-API key rather than a mutable generator object. The intended Numba representation is a two-`uint64` value, likely a `NamedTuple`; enforcing opacity through a custom Numba extension type is not worth the added coupling.                                               |
| Key derivation terminology         | Use `fold_in(key, data)` for stable purpose tags and Iris call-site paths. This established key-RNG operation is preferred over positional `split`; a public `split` operation is not required for RNG-v1.                                                                                                              |
| Sampler naming                     | Prefer explicit implementation-semantic names such as `key_from_seed`, `uniform_float64_at`, `bounded_integer_at`, `fill_uniform_float64`, `shuffle_inplace`, and `sample_without_replacement` rather than imitating NumPy's stateful API.                                                                              |
| Indexed versus pregenerated values | Indexed generation fused into the consuming kernel is the default. Bulk fill and pregeneration remain available when values are reused, an expensive distribution benefits from a batch kernel, or generation can be parallelized ahead of a serial consumer. Bulk and indexed forms produce the same logical sequence. |
| Migration scope                    | Migrate Rainbow Smoke and use the service for Iris. Leave Grid Trees on its existing RNG; any future replacement or extension of that system can use the new service from its beginning. Other legacy and test/studio RNG uses do not migrate without a separate reason.                                                |
| User-facing seed                   | End-to-end algorithms continue to accept ordinary integers, including `seed=0`, and call `key_from_seed` internally. The exact accepted integer range and normalization rule remain open.                                                                                                                               |
| Expected performance impact        | RNG choice is expected to be secondary in most complete art workflows, but it can dominate simple random-field programs and cheap draw-heavy loops. Evaluate cold compilation, warmed RNG kernels, and complete workflow timings separately.                                                                            |
| Reproducibility boundary           | RNG outputs are stable across supported NumPy updates because migrated paths do not call NumPy's RNG. This does not by itself promise bit-identical final artwork across changes to Numba, platform math libraries, or unrelated numerical algorithms.                                                                  |

### Remaining implementation decisions

- Choose the raw backend through the bakeoff above and freeze its standard variant, round count, constants, key and counter encoding, and output-lane order.
- Define the accepted seed range and canonical seed-to-key conversion. Supporting small nonnegative integers including `0` is mandatory; arbitrary-size Python integers are optional.
- Select and freeze the standard-normal transformation after comparing simplicity, throughput, reproducibility limits, and block/lane use.
- Select sampling-without-replacement algorithms that cover both small samples from large populations and samples near the population size without imposing unnecessary memory costs.
- Set performance acceptance thresholds after recording warmed and cold baselines on representative Rainbow Smoke and Iris workloads.

### Service boundaries

- `tori.core.random` owns keys, `fold_in`, the selected raw backend, scalar and bulk distributions, and structural random operations.
- A seed is external key material. A key is an immutable internal value. A logical draw index addresses one result without consuming or mutating the key.
- Purpose and call-site tags are stable explicit integers. Python's process-randomized `hash()` is never used to derive reproducible keys.
- Indexed bounded draws encode rejection attempts privately so a retry at one logical index cannot shift later values.
- Small scalar operations are suitable for inlining, while bulk functions consume complete backend blocks efficiently and avoid discarded output lanes where practical.
- The default test task disables JIT, so every public primitive has identical defined behavior with JIT enabled and disabled.
- The existing global `set_seed` service and NumPy RNG remain available to non-migrated systems. The new service has no global mutable state and does not interact with them.

## Milestones

- [ ] Specify RNG-v1 behavior and record current cold, warmed, and end-to-end performance baselines before migration.
- [ ] Implement and validate the candidate raw generators, select the backend, and freeze seed/key derivation and counter addressing with known-answer vectors.
- [ ] Implement the indexed scalar, bulk-fill, shuffle, permutation, and sampling surface with exact JIT-on/JIT-off and bulk/indexed conformance coverage.
- [ ] Migrate Rainbow Smoke's growth, starts, color jitter, legacy color ordering, hue generation, and shuffling to stable purpose keys derived with `fold_in`.
- [ ] Bind Iris execution keys, expanded call-site paths, core random constructs, and domain random functions to the shared service while preserving the [public `rng_key` default](../systems/iris/api/public_api.md#rng-default-and-iristest).
- [ ] Establish RNG-v1 golden results, reproducibility limits, performance results, and user documentation, then remove transitional code that is no longer needed in migrated systems.

## Completion criteria

- `key_from_seed(0)` is supported, and every migrated end-to-end API continues to accept a friendly integer seed.
- RNG-v1 has exact known-answer vectors covering raw output, key derivation, scalar conversions, bulk/indexed equivalence, shuffle, permutation, and sampling.
- RNG-v1 results agree with JIT enabled and disabled and do not depend on evaluation order, supported parallel scheduling, NumPy RNG state, or Python's `random` state.
- Rainbow Smoke contains no production dependency on NumPy `Generator`, `SeedSequence`, or global NumPy RNG state and produces stable new-version results for repeated seeds.
- Iris derives one opaque key per expanded random call site and implements its declared random behavior through the shared core service.
- Grid Trees and other deliberately legacy RNG users retain their current behavior.
- Representative warmed Rainbow Smoke workloads meet the accepted end-to-end performance target, and RNG-heavy microbenchmarks and Iris cases have recorded results and documented tradeoffs.
- Formatting, lint, default tests, JIT tests, and relevant large-data tests pass through the repository's standard Poe tasks.
