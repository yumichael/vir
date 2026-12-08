# Rainbow Smoke evidence archive

The [Rainbow Smoke evidence release](https://github.com/yumichael/vir/releases/tag/rainbow-smoke-evidence-2026-12-07) holds the recorded ledgers, bundled source snapshots, full machine-readable audits, and other bulk outputs. Git retains the research reports, timing tables, experiment code, configurations, figures, and compact evidence. Download the assets with your authenticated GitHub account.

## Reading archived results

Archived result links in the reports point here. Each link's title carries the original repository-relative result path. Use that path to find the file in the main archive's manifest or, after extraction, in the checkout.

From the repository root, download and verify the release assets. Keep the download directory for future use.

```sh
archive_dir=$(mktemp -d)
gh release download rainbow-smoke-evidence-2026-12-07 \
  --repo yumichael/vir --dir "$archive_dir"
(cd "$archive_dir" && shasum -a 256 -c SHA256SUMS)
```

After the checksum check passes, restore the current evidence alongside the tracked files. The archive contains the original repository-relative paths, so the experiment scripts can read the same input paths as before.

```sh
tar -xkf "$archive_dir/rainbow-smoke-evidence.tar.gz" \
  research/2026-09-06_rainbow_smoke
```

To restore only a single file, give `tar` the full member path instead. Use a separate output directory for historical versions, whose paths are stored as `versions/<git-blob>/<original-path>`. Extract a selected member there and use the tree under `versions/<git-blob>/` when an original relative path is needed.

Both archives contain a `MANIFEST.json` keyed by tar member name. Entries record the original path, size, Git blob ID, SHA-256, mode, and original commits that contained the file. Look in both manifests for historical results because many older runs are also present in the main archive. A historical path under `docs/research/` is recorded as it appeared at the time, including the earlier classic and sand circles project names.

## Commit and source provenance

`rainbow-smoke-commit-map.tsv` maps pre-cleanup commit IDs from the maintained branch and tag histories to their counterparts after the rewrite. It accepts full source IDs as keys. For an abbreviated hash from a report, find its unique matching old prefix in the first column. `prior-commit-map.tsv` records an earlier rewrite for references that predate it.

Report text and archived metadata retain the original commit IDs, source hashes, and timestamps. Use the mapped commit to inspect the surviving tracked source and the archived source bundle when a run requires its exact original inputs. Source hashes still identify the measured file bytes. Historical report links keep their original destinations, which can be looked up in the archive manifests.
