"""Check the per-file size and report the aggregate size of the Git index."""

import os
import subprocess
import sys

FILE_LIMIT = 512 * 1024


def main() -> int:
    entries = subprocess.check_output(
        ["git", "ls-files", "--full-name", "--stage", "-z", "--", ":/"],
    )
    files: list[tuple[bytes, str]] = []
    for entry in entries.split(b"\0"):
        if not entry:
            continue
        metadata, path = entry.split(b"\t", 1)
        mode, oid, stage = metadata.split()
        if stage == b"0" and mode != b"160000":
            files.append((oid, os.fsdecode(path)))

    objects = dict.fromkeys(oid for oid, _ in files)
    sizes = subprocess.check_output(
        ["git", "cat-file", "--batch-check=%(objectname) %(objecttype) %(objectsize)"],
        input=b"".join(oid + b"\n" for oid in objects),
    )
    blob_sizes: dict[bytes, int] = {}
    for row in sizes.splitlines():
        oid, kind, *size = row.split()
        if kind != b"blob" or len(size) != 1:
            print(f"Cannot read indexed blob {oid.decode()}.", file=sys.stderr)
            return 1
        blob_sizes[oid] = int(size[0])

    failed = False
    total = 0
    for oid, path in files:
        size = blob_sizes[oid]
        total += size
        if size > FILE_LIMIT:
            print(
                f"{path} is {size:,} bytes and exceeds the {FILE_LIMIT:,}-byte repository file limit.",
                file=sys.stderr,
            )
            failed = True
    print(f"Tracked repository files: {len(files):,}; total size: {total:,} bytes ({total / (1024 * 1024):.2f} MiB).")
    if failed:
        print("Keep bulky generated artifacts outside Git and track only compact evidence.", file=sys.stderr)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
