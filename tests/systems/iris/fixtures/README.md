# Iris test fixtures

Fixtures are grouped first by Iris environment because every `.iristest` file has
one required `environment` directive:

```text
fixtures/
  digits/
    smoke.iristest
    conformance/
  color/
    smoke.iristest
    conformance/
```

An environment's `smoke.iristest` contains a small, complete vertical slice across
the public compilation modes. Its `conformance/` directory contains the larger,
topic-oriented suite used to check the implementation against the Iris spec.

Use descriptive conformance filenames without numeric prefixes. The files are
categories, not ordered chapters, so adding or splitting a topic should not require
renumbering unrelated files. Further subdirectories can be added if an environment's
topic list grows too large to scan comfortably.

Pytest discovers `.iristest` files recursively, so adding an environment, suite, or
topic directory does not require collector changes.

Digits cases follow the active specification's single-digit source convention. Tests
of every other valid or malformed Iris numeric spelling belong under `color/`.
