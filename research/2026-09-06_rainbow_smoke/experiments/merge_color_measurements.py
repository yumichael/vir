"""Combine actual observations across continuation and repeat runs, checking identical inputs and outputs."""

import argparse
import json
import statistics
from pathlib import Path

from summarize_color_orders import load_runs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('inputs', nargs='+', type=Path)
    parser.add_argument('--allow-incomplete', action='append', type=Path, default=[])
    args = parser.parse_args()
    merged = {}
    for path in args.inputs:
        _, rows = load_runs(path, require_complete=path not in args.allow_incomplete)
        for row in rows:
            key = row['case']['id']
            if key not in merged:
                merged[key] = row
                row['sources'] = [str(path)]
                continue
            destination = merged[key]
            for field in ('colors_sha256', 'starts_sha256', 'initial_rng_sha256'):
                assert row['inputs'][field] == destination['inputs'][field], (key, field)
            for field in ('a', 'nra', 'q', 'c', 'shape', 'g', 'x', 'cj', 'fcp', 'pd', 'starts_count', 'index_int'):
                assert row['case'][field] == destination['case'][field], (key, field)
            destination['sources'].append(str(path))
            for variant, timing in row['timings'].items():
                if variant not in destination['timings']:
                    destination['timings'][variant] = timing
                    continue
                before = destination['timings'][variant]
                for field in ('paint_sha256', 'final_rng_sha256'):
                    assert timing[field] == before[field], (key, variant, field)
                before['seconds'] += timing['seconds']
                values = before['seconds']
                before.update(median=statistics.median(values), min=min(values), max=max(values), repeats=len(values))
                before['array_bytes'] = max(before['array_bytes'], timing['array_bytes'])
    for row in merged.values():
        assert len({value['paint_sha256'] for value in row['timings'].values()}) == 1
        assert len({value['final_rng_sha256'] for value in row['timings'].values()}) == 1
        row['best'] = min(row['timings'], key=lambda name: row['timings'][name]['median'])
        row['case']['variants'] = list(row['timings'])
    result = dict(event='merged_measurements', inputs=list(map(str, args.inputs)), cases=list(merged.values()))
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(
        json.dumps(
            dict(
                cases=len(merged),
                observations=sum(value['repeats'] for row in merged.values() for value in row['timings'].values()),
            )
        )
    )


if __name__ == '__main__':
    main()
