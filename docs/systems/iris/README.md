# Iris documentation

Iris documentation is organized by authority and audience:

- [`spec/v0/`](spec/v0/) contains versioned language specifications and their review history. These documents
  define Iris semantics.
- [`api/`](api/) describes the public Python interface through which applications compile and execute Iris.
- [`testing/`](testing/) contains repository test formats, harness behavior, and conformance-suite authoring guidance.

Keeping these documents under the repository-level `docs/` tree separates shipped Python source from specifications,
API contracts, and contributor-facing test documentation. The `systems/iris/` scope keeps Iris material together
without implying that it applies to all of Tori.
