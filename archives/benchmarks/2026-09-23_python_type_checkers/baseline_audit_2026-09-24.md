# Baseline equivalence audit — 2026-09-24

Follow-up to the [2026-09-23 benchmark](README.md), using the same checker versions: basedpyright 1.40.1, Zuban 0.10.0, ty 0.0.83, and Pyrefly 1.3.1. Tests ran on tiny disposable fixtures. Production checker configuration, the repository baseline, and Git state were unchanged.

## Conclusion

The baseline workflows are not equivalent. The existing repository workflow integrates only basedpyright. Zuban and ty would need an external baseline adapter; Pyrefly's native matcher does not enforce occurrence counts in the tested cases. The earlier Zuban and ty timing results therefore measure analysis plus staged-snapshot preparation, not completed replacements for the repository's baseline workflow.

Two independent protections matter: checker output must not contain more diagnostic occurrences than the approved baseline permits, and the committed baseline itself must not gain entries. Native suppression handles the first; the repository's custom structural multiset guard handles the second. Neither is a proof of semantic identity between old and new source code.

| Capability | basedpyright plus current guard | Pyrefly native baseline | Zuban | ty |
| --- | --- | --- | --- | --- |
| External baseline file | Yes | Yes | No native option found | No native option found |
| Unchanged error is suppressed | Yes | Yes | Requires adapter | Requires adapter |
| Unrelated inserted blank lines preserve suppression | Yes | Yes | Requires adapter | Requires adapter |
| Additional identical error is rejected | Yes | **No**, in both matching modes | Requires adapter | Requires adapter |
| Fixed error makes unchanged baseline fail | Yes, lock mode | Yes, `--error-stale-baseline` | Requires adapter | Requires adapter |
| Check leaves baseline bytes unchanged | Yes | Yes | Requires adapter | Requires adapter |
| Baseline additions and equal-count entry replacements rejected | Yes, repository guard | No integration in this repository | No integration in this repository | No integration in this repository |

## Native matching results

Each fixture began with a one-entry baseline for `VALUE: int = "bad"`. The table reports whether checking passed or failed; failure is expected for new errors and stale entries.

| Source change | basedpyright lock | Pyrefly column mode | Pyrefly concise-description mode |
| --- | --- | --- | --- |
| None | Pass | Pass | Pass |
| Insert blank lines | Pass | Pass | Pass |
| Append `LONGER_NAME: int = "new"` | Fail | Fail | Fail |
| Append `OTHER: int = "new"` | Fail | **Pass** | Fail |
| Append `OTHER: int = "bad"` | Fail | **Pass** | **Pass** |
| Fix the original error, retain its baseline entry | Fail | Fail | Fail |
| Replace original line with `OTHER: int = "new"` | **Pass** | **Pass** | Fail |

Checks did not rewrite baseline files. Both native implementations supported explicitly pruning a fixed error, after which checking passed. Both rejected malformed baseline JSON even on clean source. All three native configurations accepted a deliberately expanded baseline after explicit regeneration, demonstrating why a separate baseline-file no-growth guard is necessary.

Pyrefly's column mode matches file, diagnostic kind, and start column. Its description mode distinguishes different messages but still suppressed two identical messages using a single entry. These are not equivalent to basedpyright's occurrence-limited matching. A baseline-file subset guard would not fix this: the baseline remains unchanged while new diagnostics are suppressed.

The replacement-source row also confirms a limit of the current basedpyright setup. Removing an old error and introducing a different one with the same path, diagnostic code, and positional metadata can reuse the old suppression. Occurrence-count enforcement prevents growth in matching errors, not every possible semantic substitution. This is different from replacing an entry in baseline.json, which the repository guard rejects.

## Zuban and ty

Their CLI help and official configuration/suppression documentation exposed no native baseline-file workflow, and both installed versions rejected `check --baseline baseline.json` as an unsupported argument. The repository's `.basedpyright/baseline.json` and parser are not reusable with these checkers without an adapter.

Both support rule-specific inline ignores. Tests showed that an existing ignored error passes and adding an unsuppressed error fails. Copying the ignore onto a second error passes, however, and the current baseline-file guard does not inspect those comments. These are therefore a different workflow with a different enforcement mechanism.

ty all-rules mode reported an unused ignore after fixing the error. Zuban strict mode did not report the equivalent unused `zuban: ignore[assignment]` in this fixture. An explicit `--warn-unused-ignores` flag was rejected by Zuban 0.10.0, despite the strict-preset help text mentioning it. These observations apply to the pinned versions and cases tested.

An external adapter could provide count-aware suppression, stale-entry checks, and baseline-file no-growth enforcement for either checker, or replace Pyrefly's native matching. That implementation was not part of this audit. A CLI adapter alone would not automatically apply the same suppression behavior to editor diagnostics.

## Current repository safeguards

The actual `require_baseline_subset` function accepted unchanged/shrinking baselines and rejected additions, duplicate additions, and equal-count replacement entries. The existing focused baseline suite passed: **23 tests**, with 10 unrelated tests deselected. Read-only inspection confirmed the staged runner compares index against HEAD and CI supplies the PR merge-base or push comparison revision. This audit did not run GitHub CI or an editor session.

## Evidence and reproduction

The [audit script](scripts/baseline_audit.py) generates its small fixtures, runs the checker commands, and exercises the repository guard. The [recorded results](results/baseline_audit_2026-09-24.json) retain versions, commands, exit codes, diagnostic text, and whether each check changed baseline bytes. No repository snapshot or installed dependencies are archived for this audit.

Run from a checkout with the repository dependencies installed and the pinned comparison tools in an external environment:

```sh
uv run --no-sync python archives/benchmarks/2026-09-23_python_type_checkers/scripts/baseline_audit.py \
  --tools /path/to/temporary/tools/bin \
  --output /path/to/new/temporary/audit_output
```

The output directory must not exist yet. Use `--repo` to select a different checkout's guard implementation. This audit is independent of the original benchmark's temporary directory.

Sources checked on 2026-09-24: [basedpyright baselines](https://docs.basedpyright.com/latest/benefits-over-pyright/baseline/), [Pyrefly baselines](https://pyrefly.org/en/docs/error-suppressions/#baseline-files-experimental), [Zuban usage](https://docs.zubanls.com/en/latest/usage.html), [ty suppression](https://docs.astral.sh/ty/suppression/), and [ty CLI](https://docs.astral.sh/ty/reference/cli/). Local behavior is recorded separately from documented capabilities.
