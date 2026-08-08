# Iris documentation

Iris documentation is organized by authority and audience:

- [`spec/`](spec/) contains the language specification, which defines Iris semantics, together with the review history behind it. Its [README](spec/README.md) describes how the specification is versioned, reviewed, and changed.
- [`api/`](api/) describes the public Python interface through which applications compile and execute Iris.
- [`testing/`](testing/) contains repository test formats, harness behavior, and conformance-suite authoring guidance.

Keeping these documents under the repository-level `docs/` tree separates shipped Python source from specifications, API contracts, and contributor-facing test documentation. The `systems/iris/` scope keeps Iris material together without implying that it applies to all of Tori.
