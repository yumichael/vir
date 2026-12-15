# Repository storage policy

Keep the repository small enough to clone, sync, and work with efficiently. Track source code, documentation, essential assets and fixtures, and deliberately selected compact evidence. Store full-resolution artwork, bulk measurements, raw logs, and other bulky generated artifacts outside Git by default.

## Per-file limit

The commit hook and CI run `scripts/check_repository_size.py` against the Git index. Every tracked file must be at most 512 KiB (524,288 bytes), including files under research, studio, archives, vendored code, and assets, and files explicitly staged despite ignore rules. No directories or existing files are exempt. Review any necessary narrowly scoped exception explicitly in a repository change.

The check also reports the number of tracked files and their total size for visibility. Aggregate size does not block commits.

Sizes are uncompressed Git blob sizes. Identical content tracked at different paths counts once per path. Symbolic links count by their stored link text; submodule contents are not stored in this repository's index and are not counted. Untracked files and unstaged edits do not count.

Run the check manually from the repository root:

```sh
uv run --no-sync python scripts/check_repository_size.py
```

## Generated artifacts

Use ignored `results/` directories for generated outputs anywhere in the repository. Markdown reports and Python source files in those directories remain trackable. Use `tmp/` or `throwaway/` for disposable local files. Existing media ignore rules also apply; `assets/` and selected PNG or SVG evidence under `evidence/` permit deliberate tracking. Stage an individual ignored artifact explicitly only when it is necessary and meets the storage limit.

For bulky outputs worth preserving, retain their original relative paths, record checksums and generation provenance, and link to the external archive and retrieval instructions from the relevant notes or reports. Avoid repeatedly committing generated binary files.

## Git history

The reported total applies to the current indexed tree, not the entire Git history or the compressed size of the object database. Replacing or deleting files can leave older objects in history. Periodically inspect the local object database with `git count-objects -vH`; investigate sustained growth separately from the tracked-file total. History rewrites require a separate deliberate decision.
