# Formatting and linting coverage

Status: On hold

Created: 2026-09-06

Author: Codex (GPT-6; Max effort).

Research checked: 2026-09-06

The repository owner does not plan to implement these additions any time soon. This plan preserves the research and possible implementation sequence; there is no target date. Resume implementation only when the owner requests it, and refresh tool maintenance, releases, packaging, and extension compatibility first.

## Outcome

Automatically check as much repository-authored syntax as practical before it is committed, including structural and semantic mistakes where suitable validators exist. Pair commit and CI checks with compatible VS Code diagnostics and formatting so routine maintenance requires little knowledge of each configuration language.

This belongs in `docs/plans/` because it records deferred repository changes, tool choices, and completion criteria. The [setup documentation](../../README.md#setup) describes the checks contributors actually use; update it when additions ship. A separate research directory is unnecessary for this implementation-oriented investigation.

## Current coverage

The active-file boundary and supported extensions are defined in the [setup documentation](../../README.md#setup). This snapshot distinguishes enforced checks from editor assistance.

| Area                                        | Already in place                                                                                                                                                  | Remaining gap                                                                                                       |
| ------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Python                                      | Ruff formatting and configured lint rules; CI tests through Poe.                                                                                                  | Type checking and semantic errors outside Ruff's rules and the tests.                                               |
| Markdown                                    | rumdl formatting and linting; indexed relative-file and heading-anchor checks, including incoming links from unchanged Markdown on every commit.                  | Embedded code is not checked as its own language; external URL reachability and prose correctness are not enforced. |
| JSON, JSONC, YAML, and other Prettier files | Prettier formatting and parser-error failures, including staged input. VS Code JSON files use the JSONC parser and retain the configured trailing-comma behavior. | Dedicated lint rules and application schemas; formatting alone does not establish configuration correctness.        |
| Shell scripts                               | No dedicated format or lint gate.                                                                                                                                 | Syntax, quoting, expansion, dialect, and other common shell mistakes.                                               |
| TOML                                        | Even Better TOML is already recommended in VS Code; uv and individual tools parse their own configuration when invoked.                                           | A general format and validation gate across active TOML files.                                                      |
| GitHub Actions                              | Prettier formats workflow YAML. The owner has already added `github.vscode-github-actions` to the [extension recommendations](../../.vscode/extensions.json).     | actionlint is not installed or enforced by the commit hook or CI.                                                   |

CI already uses `uv sync --locked`. The Markdown link gap and compact reporting for unchanged Markdown are already addressed. Adding an extension to the recommendations does not install it for every contributor or create a commit gate.

## Decisions

- Keep Ruff for Python, rumdl for Markdown formatting and linting, and Prettier for its existing file types. Preserve paragraph normalization and the documented rumdl behavior around `1)` list markers.
- Preserve comments and trailing commas in VS Code JSONC files. Apply strict JSON rules to strict JSON files; JSONC and JSON5 are distinct dialects.
- Prefer uv-managed tools where practical. Existing npm infrastructure remains useful for Prettier and possible ESLint configuration, even without JavaScript or TypeScript feature logic.
- Prefer established upstream tools and official editor integrations when they cover the need. Assess the maintenance of a binary wrapper, formatter plugin, and editor extension separately from the underlying checker. Popularity or a recent release cannot guarantee future maintenance.
- Give each language one formatter. Add correctness checks without enabling competing formatting rules or a second format-on-save provider.
- Treat the candidates below as recommendations to revisit when work resumes. The owner has not selected or authorized implementation of the remaining gates.

## Tools and VS Code integrations

| Target         | Candidate gate                                                             | VS Code support                                                                                                                                                                                                                                                   | Relationship to the gate                                                                                                          |
| -------------- | -------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| Shell          | ShellCheck; optionally shfmt for formatting.                               | [ShellCheck](https://marketplace.visualstudio.com/items?itemName=timonwong.shellcheck), `timonwong.shellcheck`; optional [shfmt](https://marketplace.visualstudio.com/items?itemName=mkhl.shfmt), `mkhl.shfmt`.                                                   | Each extension runs its corresponding tool; align executable versions and configuration.                                          |
| GitHub Actions | actionlint, with ShellCheck available for embedded shell.                  | [GitHub Actions](https://marketplace.visualstudio.com/items?itemName=GitHub.vscode-github-actions), `github.vscode-github-actions`, already recommended.                                                                                                          | Provides its own workflow validation and completion; it does not run actionlint.                                                  |
| TOML           | Taplo formatting and validation; evaluate Tombi as an alternative.         | [Even Better TOML](https://marketplace.visualstudio.com/items?itemName=tamasfe.even-better-toml), `tamasfe.even-better-toml`, already recommended; alternative [Tombi](https://marketplace.visualstudio.com/items?itemName=tombi-toml.tombi), `tombi-toml.tombi`. | Match the chosen CLI and language server; avoid running both TOML providers.                                                      |
| JSON and JSONC | ESLint with the official `@eslint/json` plugin; schemas where appropriate. | [ESLint](https://marketplace.visualstudio.com/items?itemName=dbaeumer.vscode-eslint), `dbaeumer.vscode-eslint`, plus built-in VS Code JSON support.                                                                                                               | ESLint can share the project's rules; built-in schema diagnostics provide additional editor assistance. Keep Prettier formatting. |
| YAML           | yamllint with formatting rules disabled; application schemas.              | [YAML by Red Hat](https://marketplace.visualstudio.com/items?itemName=redhat.vscode-yaml), `redhat.vscode-yaml`.                                                                                                                                                  | Uses a YAML language server, not yamllint. Keep its validation and completion; disable its formatter.                             |
| Python types   | Gradual mypy adoption, if worth the annotation and configuration work.     | [Mypy Type Checker](https://marketplace.visualstudio.com/items?itemName=ms-python.mypy-type-checker), `ms-python.mypy-type-checker`.                                                                                                                              | Can run project-installed mypy; keep Ruff as the formatter and existing linter.                                                   |

### Shell scripts

[ShellCheck](https://github.com/koalaman/shellcheck) is the first suggested addition when work resumes because the owner relies on AI to write shell scripts and wants mistakes caught automatically. It detects many quoting, expansion, syntax, and portability problems without executing the scripts. Include extensionless scripts and the hook itself, selecting the dialect from the shebang or explicit configuration rather than assuming every script is POSIX `sh`.

[shellcheck-py](https://github.com/shellcheck-py/shellcheck-py) packages the upstream binary for Python package installation, making uv a practical installation route. The VS Code extension bundles a binary by default; use `shellcheck.executablePath` to select the project version and share `.shellcheckrc` when adopting the gate. Recheck platform support and wrapper release lag before choosing a dependency version.

ShellCheck is a linter. If uniform shell formatting is also wanted, [shfmt](https://github.com/mvdan/sh) and its extension are a separate optional addition. Verify that editor and CLI formatting agree before making it mandatory.

### GitHub Actions

[actionlint](https://github.com/rhysd/actionlint/blob/main/docs/checks.md) adds workflow-specific checks such as invalid expressions, contexts, dependencies, and runner labels. It can invoke ShellCheck for shell in `run:` blocks and pyflakes for embedded Python when those executables are available. Choose a reproducible installation route from the [upstream installation instructions](https://github.com/rhysd/actionlint/blob/main/docs/install.md); do not assume the editor installs the CLI needed by the hook.

The official GitHub extension is the editor recommendation already adopted. Its expression validation and completion, referenced-action and reusable-workflow input/output assistance, and workflow run/log views make it a stronger fit here than [Mathieu Dutour's extension](https://marketplace.visualstudio.com/items?itemName=me-dutour-mathieu.vscode-github-actions), which focuses on YAML schema validation, completion, and hovers. Both support YAML workflows.

The optional [actionlint extension](https://marketplace.visualstudio.com/items?itemName=arahata.linter-actionlint), `arahata.linter-actionlint`, runs the CLI and can expose the gate's diagnostics in the editor. Start with the official GitHub extension and an eventual CLI gate; add this smaller wrapper only if matching editor diagnostics are useful enough to justify another extension.

### TOML: Taplo and Tombi

Taplo is a reasonable candidate for the repository's existing TOML 1.0 configuration and the already-recommended Even Better TOML extension. Its CLI supports formatting checks and [validation](https://taplo.tamasfe.dev/cli/usage/validation.html) for syntax and duplicate keys, plus optional JSON Schema validation. Share a `taplo.toml` configuration between CLI and editor. CLI schema catalogs need explicit activation; editor schema assistance does not establish equivalent CI coverage.

Maintenance needs a dated assessment: the original maintainer [stepped down on December 20, 2024](https://github.com/tamasfe/taplo/issues/715), but another maintainer subsequently published [CLI 0.10.0 on May 23, 2025](https://github.com/tamasfe/taplo/releases/tag/0.10.0). The [PyPI package](https://pypi.org/project/taplo/) remains at 0.9.3 from August 19, 2024 as of this research. Thus a uv installation and a current standalone release do not necessarily provide the same version. Verify formatting agreement with the extension's bundled server, the required TOML version, and schema compatibility before adopting it. Do not assume a particular Python wheel also includes the language-server command.

[Tombi](https://tombi-toml.github.io/tombi/docs/installation/) is an alternative with a formatter, linter, language server, and documented uv installation. Its [VS Code extension](https://tombi-toml.github.io/tombi/docs/editors/vscode-extension/) can discover a workspace virtual-environment binary before falling back to a bundled one, making version alignment convenient. Reassess its maintenance and migration cost alongside Taplo when this plan resumes; a TOML gate does not itself require changing the existing editor extension.

### JSON and JSONC

Use [ESLint's official JSON plugin](https://github.com/eslint/json) as the leading lint candidate. It has separate JSON, JSONC, and JSON5 modes and rules such as duplicate-key detection. Configure `.vscode/*.json` as JSONC with `allowTrailingCommas: true`; accepting comments does not automatically select every desired trailing-comma behavior. Keep fixes separate from the commit check and leave formatting to Prettier. This adds npm development dependencies, which the repository can already accommodate.

Enable JSON and JSONC validation in the ESLint extension when configuring it, retaining other intended languages if an explicit `eslint.validate` list is used. [VS Code's built-in JSON support](https://code.visualstudio.com/docs/languages/json) already supplies schema validation and completion. A separate JSON editor extension is unnecessary for those features. Avoid replacements based on parsing and reserializing with an ordinary JSON library: comments and formatting conventions need deliberate preservation.

### YAML and configuration schemas

[yamllint](https://yamllint.readthedocs.io/en/stable/rules.html) is a uv-compatible lint candidate for duplicate keys, anchor mistakes, and configurable checks for ambiguous values. Disable style rules that compete with Prettier, and verify the configuration against GitHub Actions syntax, especially the `on` key, before enabling the gate.

The [Red Hat YAML extension](https://github.com/redhat-developer/vscode-yaml) supplies schema-driven validation, completion, and hovers. It is complementary to yamllint, not an integration of that CLI. Set `yaml.format.enable` to `false` while retaining validation so Prettier remains the sole formatter. Select the intended YAML version and application schema explicitly where automatic detection is insufficient.

[check-jsonschema](https://check-jsonschema.readthedocs.io/en/latest/usage.html) can provide uv-managed schema checks for JSON, YAML, and TOML when an appropriate application schema exists. Schemas can reject wrong value types, missing properties, and disallowed keys; they only enforce what the schema describes. Establish explicit file-to-schema associations and an offline or cached strategy for commit checks. Its optional JSON5 parser is not a substitute for enforcing JSONC syntax; choose and verify a compatible parsing path before applying schema checks to comment-bearing files. Avoid adding a second schema engine when the chosen TOML or workflow checker already covers the intended constraint.

### Python type checking

mypy would add type and interface checks beyond Ruff, but adopting it requires a scoped baseline and may need annotations or exceptions around NumPy, Numba, and notebook-style files. Start with a suitable part of `src/vir/` rather than immediately making strict checking mandatory everywhere. The [Microsoft extension](https://github.com/microsoft/vscode-mypy) supports `mypy-type-checker.importStrategy: "fromEnvironment"`, with a bundled fallback; an explicit executable path can make the selected version unambiguous. Keep this later than the small shell and configuration gates.

### Formatter alternatives retained for reference

The current division of work is intentional: rumdl checks Markdown structure as well as formatting, while Prettier covers JSONC, YAML, and possible future web tooling files. Code inside Markdown fences is not currently formatted or linted as its own language. Revisit that separately if executable examples become important; preserving paragraph normalization remains a requirement.

dprint remains a possible formatter replacement if there is a future reason to consolidate tools. Its [JSON plugin](https://dprint.dev/plugins/json/) supports JSON and JSONC, and its [plugin catalog](https://dprint.dev/plugins/) includes Markdown, TOML, and Pretty YAML. These capabilities make it feasible, but each plugin has its own implementation and maintenance considerations. Formatting support does not replace rumdl's Markdown lint rules, configuration schemas, or workflow validation. Retaining Prettier is the chosen direction for this repository; dprint adoption is not a pending milestone.

## Integration requirements when resumed

- Extend the existing versioned hook with checks over indexed content. Preserve partial-staging accuracy and the rule that unstaged edits are never stashed, rewritten, or otherwise changed. Supply indexed dependencies when a validator resolves other repository files.
- Use the same active-file boundary and tool configuration in the hook, bulk commands, and CI. Print checked staged filenames; summarize any required checks of unchanged files in one progress line, while retaining file locations in diagnostics.
- Keep commit checks read-only and provide explicit formatting or fix commands. Align editor executables with project versions where supported, and document differences when an editor uses a separate validation engine.
- Record exact resolved versions through the existing lockfiles where applicable, keeping the repository's ordinary minimum-version dependency convention. Choose an explicit version-management approach for standalone binaries. Preserve external environment and npm installation paths described in [external dependency setup](../external_dependencies.md).
- Validate the behavior that matters: malformed syntax, a representative semantic error, JSONC comments and trailing commas, extensionless shell scripts, partial staging, and local/CI/editor agreement. Use focused existing hook tests where practical rather than adding a custom script and test suite for every CLI.
- Leave generated lockfile formatting to the owning package manager. Keep `uv sync --locked` and reproducible npm installation in CI; do not reformat lockfiles with a new TOML formatter merely because their contents are TOML.

## Milestones

These are a suggested sequence after the owner resumes the plan, not scheduled work.

- [ ] Refresh this inventory, maintenance evidence, supported platforms, installation routes, and extension compatibility; confirm the smallest useful first increment.
- [ ] Add ShellCheck and actionlint to the hook and CI, with a shared local check command and corresponding editor guidance; decide separately whether shfmt is useful.
- [ ] Select Taplo or Tombi and establish TOML formatting and validation with compatible editor behavior and explicit lockfile treatment.
- [ ] Add JSON/JSONC and YAML correctness checks, then schema validation for specific configuration files where it adds useful coverage.
- [ ] Evaluate a gradual Python type-checking baseline and record the adopted scope or a deliberate deferral.
- [ ] Update contributor documentation and extension recommendations to reflect shipped checks, and record any remaining exclusions and their reasons.

## Completion criteria

- Each adopted file type has documented format, syntax, lint, and schema/type coverage where applicable, with identical intended scope in local commands and CI.
- Representative invalid staged inputs fail without modifying the working tree; comments and desired JSONC trailing commas survive explicit formatting.
- Editor formatting agrees with the gate, and differences between editor and gate diagnostics are documented.
- Shell and configuration maintenance can use documented commands and actionable errors without requiring contributors to understand each checker's setup.
- Remaining gaps are explicit: `.iristest` uses the existing [fixture harness](../systems/iris/testing/iristest.md), including deliberately skipped cases awaiting expected results; ignore and attribute files need repository-specific policy checks; future web languages need their own semantic linters if substantive code appears. General formatting cannot guarantee prose accuracy, external service availability, or program behavior.
- The owner has accepted any remaining deferrals, and the plan and index reflect the final status.
