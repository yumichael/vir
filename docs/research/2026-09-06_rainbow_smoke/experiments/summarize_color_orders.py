"""Audit raw records and summarize medians without counting input aliases as new workloads."""

import argparse
import gzip
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path


def load_runs(path, *, require_complete=True):
    if Path(path).suffix == '.json':
        merged = json.loads(Path(path).read_text())
        assert merged['event'] == 'merged_measurements'
        return merged.get('environment'), merged['cases']
    cases, rows, prepared = {}, defaultdict(lambda: defaultdict(list)), {}
    environment = None
    finished = set()
    completed = None
    text = gzip.decompress(Path(path).read_bytes()).decode() if str(path).endswith('.gz') else Path(path).read_text()
    for line in text.splitlines():
        event = json.loads(line)
        kind = event['event']
        if kind == 'environment':
            environment = event
        elif kind == 'case_started':
            case = event['case']
            cases[case['id']] = case
        elif kind == 'prepared':
            prepared[event['case_id']] = event
        elif kind == 'growth':
            assert all(event[key] for key in ('same_paint', 'same_rng', 'complete_unique'))
            rows[event['case_id']][event['variant']].append(event)
        elif kind == 'case_completed':
            finished.add(event['case_id'])
        elif kind == 'study_completed':
            completed = event
    if require_complete:
        assert completed and completed['source_hashes_unchanged'], path
        assert len(cases) == len(finished) == completed['cases'], path
        assert sum(len(r) for variants in rows.values() for r in variants.values()) == completed['growth_runs']
    result = []
    for case_id, variants in rows.items():
        if case_id not in finished:
            continue
        case = cases[case_id]
        timings = {}
        for name, records in variants.items():
            values = [row['seconds'] for row in records]
            assert len({row['paint_sha256'] for row in records}) == 1
            assert len({row['rng_sha256'] for row in records}) == 1
            timings[name] = dict(
                seconds=values,
                median=statistics.median(values),
                min=min(values),
                max=max(values),
                repeats=len(values),
                array_bytes=max(row['array_bytes'] for row in records),
                paint_sha256=records[0]['paint_sha256'],
                final_rng_sha256=records[0]['rng_sha256'],
            )
        best = min(timings, key=lambda name: timings[name]['median'])
        result.append(dict(case=case, inputs=prepared[case_id], timings=timings, best=best))
    return environment, result


def configuration(case):
    return f'a{case["a"]}_{case["nra"]}_q{case["q"]}'


def unique_inputs(cases):
    groups = defaultdict(list)
    for row in cases:
        case, inputs = row['case'], row['inputs']
        key = (
            configuration(case),
            case['c'],
            tuple(case['shape']),
            case['g'],
            case['fcp'],
            case['pd'],
            inputs['colors_sha256'],
            inputs['starts_sha256'],
            inputs['initial_rng_sha256'],
        )
        groups[key].append(row)
    output = []
    for group in groups.values():
        first = group[0]
        times = defaultdict(list)
        for row in group:
            for variant, value in row['timings'].items():
                times[variant].append(value['median'])
        merged = {variant: statistics.median(values) for variant, values in times.items()}
        output.append(
            dict(
                case=first['case'],
                aliases=[row['case']['id'] for row in group],
                seconds=merged,
                best=min(merged, key=merged.get),
            )
        )
    return output


def group_statistics(unique):
    groups = defaultdict(list)
    for row in unique:
        groups[configuration(row['case'])].append(row)
    result = {}
    for key, rows in groups.items():
        penalties = defaultdict(list)
        for row in rows:
            best = min(row['seconds'].values())
            for variant, seconds in row['seconds'].items():
                penalties[variant].append(seconds / best)
        result[key] = dict(
            unique_inputs=len(rows),
            named_cases=sum(len(row['aliases']) for row in rows),
            winners=dict(Counter(row['best'] for row in rows)),
            penalty={
                variant: dict(
                    cases=len(values),
                    geometric_mean=math.exp(statistics.mean(map(math.log, values))),
                    median=statistics.median(values),
                    worst=max(values),
                )
                for variant, values in penalties.items()
            },
        )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--partial', action='store_true')
    parser.add_argument('--groups-only', action='store_true')
    args = parser.parse_args()
    environment, cases = load_runs(args.input, require_complete=not args.partial)
    unique = unique_inputs(cases)
    output = dict(
        raw=str(args.input),
        environment=environment,
        completed_cases=len(cases),
        unique_inputs=len(unique),
        groups=group_statistics(unique),
        **({} if args.groups_only else dict(cases=cases)),
    )
    args.output.write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps({key: output[key] for key in ('completed_cases', 'unique_inputs', 'groups')}, indent=2))


if __name__ == '__main__':
    main()
