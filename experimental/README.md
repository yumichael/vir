# Experimental projects

Use `experimental/` for actively evolving generative systems, prototypes, interactive explorers, working mathematical notes, and reusable experimental implementations. Organize projects by descriptive snake_case topic names. Interfaces and implementation details may change as ideas develop.

Keep notebook-paired Python files in personal subdirectories of `studio/` to use the existing notebook workflow and tooling. Use `research/` for independent, documented investigations with reproducible experiments and recorded evidence; freeze relevant experimental code when its exact behavior matters to a recorded result. Promote sufficiently stable implementations to `src/vir/` when appropriate. Retire superseded reference implementations to `archives/` when they are worth preserving.

Experimental Python uses the project's current environment and ordinary Ruff formatting and linting, but is outside the mandatory basedpyright scope. Experimental implementations may import maintained Vir code; maintained Python must not depend on experimental code. Research and studio code may use experimental implementations. When shared experimental Python modules are introduced, configure their installation in the project environment so notebooks can import them without relying on their working directory or mutating `sys.path`. The initial project is browser-based and does not require additional Python packaging.

The [repository storage policy](../docs/repository_storage.md) applies to experimental projects. Keep bulky generated artwork outside Git, and use Git history for previous versions of actively developed code.

## Projects

- [Lattice interference](lattice_interference/README.md): discrete phase fields, recursive moiré, and graph-based interference.
