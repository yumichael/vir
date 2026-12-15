# Iris specification workflow

This directory holds the Iris language specification and the reviews behind it.

```
spec/
  README.md          this file
  v0/
    spec.md          the v0 specification; the only living copy
    reviews/         reviews of spec.md, one file per review
```

## One living specification

`v0/spec.md` is the specification. It is edited in place and never copied to a new filename, because git already stores every earlier revision.

## Versions and the draft marker

The `version` field identifies the core-language version that an `:environment:` binding resolves to alongside a domain version. A version therefore has to name exactly one text, and the `status` field is what keeps that true while the specification is being edited:

- `status: stable` — the text is exactly the tagged release named by `version`.
- `status: draft` — the text is on its way to the `version` named, and no tag matches it yet.

So immediately after tagging a release, bump `version` to the next target and set `status: draft`. Small iterations then accumulate under that one draft version instead of each earning a version of its own, which is what produced the long tail of near-identical `spec_v0.8a` through `spec_v0.8g` files. When the text settles, set `status: stable` and tag that commit:

```sh
git tag iris-spec-v0.8g -m "Iris spec v0.8g"
```

The invariant is checkable: wherever `status: stable`, `git diff iris-spec-v<version> -- docs/systems/iris/spec/v0/spec.md` is empty. The state to avoid is `version` matching a tag while the text differs from it, because that is the one arrangement in which a version number names more than one language.

With tags in place, the history answers the questions a changelog would:

```sh
git show iris-spec-v0.8f:docs/systems/iris/spec/v0/spec.md          # the exact earlier text
git diff iris-spec-v0.8f..iris-spec-v0.8g -- docs/systems/iris/spec/v0/spec.md
git log --oneline -- docs/systems/iris/spec/v0/spec.md              # what changed, in order
```

That last command is only as useful as the commit subjects, so name the change rather than its size: "Iris spec: length divisor becomes a sufficient condition" over "Iris spec: minor fixes". This is the whole of the change record; there is deliberately no changelog file, because a separate one has to be re-read and re-verified at every bump and goes quietly stale when it is not.

## Reviews

A review lives at `v0/reviews/<YYYY-MM-DD>_<HH-MM-SS>Z_v<version>_<model>.md` — for example `2026-08-09_22-28-14Z_v0.9_ClaudeOpus5Max.md`. The timestamp is when the review was written, the version is the `version` field of the text reviewed with `-draft` appended where that text was a draft (`v0.11-draft`), and the model is who wrote it, always including its effort level (`ClaudeOpus5Max`). The version segment places a review in the spec's history at a glance; `spec_commit` in the front matter still pins the exact revision, which a version alone cannot do.

Seconds are included because several versions can land in one day, and the time is UTC — the trailing `Z` says so — because local time does not sort. Travelling west sets the clock back, and the autumn daylight-saving change repeats an hour every year without going anywhere, so a local-time name can put a later review before an earlier one. UTC never does. Local wall-clock time is not lost: git records it with its offset on the commit.

```sh
date -u +%Y-%m-%d_%H-%M-%SZ
```

```yaml
---
title: Review of Iris Language Specification v0.9
reviewer: Claude Opus 5 (Max effort)
status: review
spec_commit: 81fdbd0fab444e7bb9ea69c92617a58ae80612f8
---
```

`spec_commit` is the commit whose `spec.md` was reviewed — normally the commit immediately preceding the review's own first commit. Quotations and section references in the review are against that revision and will drift as the spec moves on, which is expected and is why the commit is pinned.

Reviews are annotated in place. A **Decision** note under a finding records what to do about it, and the decisions are then applied to the spec. A review is written once and afterwards read as a record of a conversation, not as authority about the current language, so it needs no upkeep.

Reviews stay in `reviews/` while their spec line is live. Archive a whole cohort only when a major line closes.

## Where each kind of writing goes

| Writing                                                                                     | Home                                            |
| ------------------------------------------------------------------------------------------- | ----------------------------------------------- |
| What the language is                                                                        | the specification body                          |
| Why a current rule is as it is, where the reason is long enough to interrupt the definition | the specification's _Design rationale_ appendix |
| What a reviewer found, and the decision taken on it                                         | the review file                                 |

The appendix is the important one. Rationale kept there is checked whenever the spec is checked and sits beside the rule it explains, which is why it does not drift. Its scope filter is built in: it explains rules that the body currently states, so a change that merely corrects wrong text needs no entry, and only a rule that would otherwise look arbitrary earns one.

## Formatting

The pre-commit hook checks the specification with rumdl. Apply formatting and permitted fixes with the Markdown formatter.

```sh
scripts/format-markdown
```

Anything under `archives/` is excluded from formatting and from cleanup. Earlier specification versions and their reviews were moved there before this workflow existed; nothing new belongs there.
