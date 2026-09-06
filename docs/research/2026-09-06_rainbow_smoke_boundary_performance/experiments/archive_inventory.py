"""Read historical algorithm-0/1 durations from Rainbow Smoke PNG filenames."""

import argparse
import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--archive',
        type=Path,
        default=Path('/Users/michaelyu/Documents/archive/art/vir output/2026-08-01 native color (breaking change)'),
    )
    args = parser.parse_args()
    print(
        json.dumps(
            dict(
                event='archive_inventory',
                timestamp=datetime.now(UTC).isoformat(),
                archive=str(args.archive),
                script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            )
        )
    )
    records = []
    for path in args.archive.glob('*.png'):
        algorithm = re.search(r'\ba=([01])(?:,|\))', path.name)
        duration = re.search(r'\)(?:(\d+)h)?(?:(\d+)m)?(\d+(?:\.\d+)?)s\.png$', path.name)
        if algorithm is None or duration is None:
            continue
        hours, minutes, seconds = duration.groups()
        records.append(
            dict(
                event='archive_timing',
                algorithm=int(algorithm[1]),
                seconds=3600 * int(hours or 0) + 60 * int(minutes or 0) + float(seconds),
                filename=path.name,
            )
        )
    for record in sorted(records, key=lambda record: (record['algorithm'], -record['seconds'], record['filename'])):
        print(json.dumps(record))


if __name__ == '__main__':
    main()
