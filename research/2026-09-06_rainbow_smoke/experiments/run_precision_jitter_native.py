"""Freeze actual float32 preparation controls before inspecting primary timing results."""

import argparse
import json

import run_precision_jitter as primary


def cases():
    rows = []
    for row in primary.full():
        number = int(row['id'].split('_full_')[1][:2])
        if number not in (0, 4, 6, 9, 11, 12, 17, 18):
            continue
        row.update(
            id=row['id'].replace('_full_', '_native_'),
            cohort='precision_native',
            preparation='native',
            repeats=1,
        )
        rows.append(row)
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--declare', action='store_true')
    parser.add_argument('--run', action='store_true')
    args = parser.parse_args()
    if args.declare:
        declaration = primary.runner.freeze('native', cases(), worker_name='precision_jitter_native')
        print(json.dumps(declaration | dict(source_sha256='recorded', manifest_sha256='recorded')), flush=True)
    if args.run:
        primary.runner.run(['native'])
