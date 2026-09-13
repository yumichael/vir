"""Audit completed order comparisons and write all per-case timing tables."""

import argparse
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

TREE_VARIANTS = (
    'baseline',
    'baseline32',
    'tight',
    'tight32',
    'adaptive',
    'balanced',
    'balanced32',
    'hyperplane',
    'hyperplane_live',
)
VARIANTS = (*TREE_VARIANTS, 'lattice', 'grid16', 'grid32', 'grid64')


def configuration_key(case):
    return json.dumps(
        {key: value for key, value in case.items() if key not in ('id', 'family', 'repeats', 'variants')},
        sort_keys=True,
    )


def audit_matching_results(results):
    configurations = {}
    for result in results:
        key = configuration_key(result['case'])
        hashes = result['input_hashes'], result['output_hashes']
        if configurations.setdefault(key, hashes) != hashes:
            raise ValueError(f'Cross-file input/output mismatch: {result["source"]}, {result["case"]["id"]}')
    return len(configurations)


def read_results(path, require_complete=True):
    records = [json.loads(line) for line in path.read_text().splitlines()]
    if require_complete and records[-1]['event'] != 'study_completed':
        raise ValueError(f'Incomplete study: {path}')
    cases, samples, inputs = {}, defaultdict(lambda: defaultdict(list)), {}
    completed, ineligible = set(), defaultdict(set)
    for record in records:
        event = record['event']
        if event == 'case_started':
            case = record['case']
            cases[case['id']] = case
        elif event == 'prepared':
            inputs[record['case_id']] = record['colors_sha256'], record['starts_sha256']
        elif event == 'case_completed':
            completed.add(record['case_id'])
        elif event == 'ineligible':
            ineligible[record['case_id']].add(record['variant'])
        elif event == 'growth':
            if not all(record[key] for key in ('same_paint', 'same_rng', 'complete_unique')):
                raise ValueError(f'Growth mismatch: {path}, {record}')
            samples[record['case_id']][record['variant']].append(record)
    if require_complete:
        if set(cases) != completed or set(cases) != set(samples):
            raise ValueError(f'Missing completed cases: {path}')
        if records[-1]['cases'] != len(cases) or not records[-1]['source_hashes_unchanged']:
            raise ValueError(f'Invalid completion metadata: {path}')
        count = sum(len(rows) for variants in samples.values() for rows in variants.values())
        if records[-1]['growth_runs'] != count:
            raise ValueError(f'Incorrect growth count: {path}')
    results = []
    for name, variants in samples.items():
        outputs = {(record['paint_sha256'], record['rng_sha256']) for rows in variants.values() for record in rows}
        if len(outputs) != 1:
            raise ValueError(f'Cross-repetition output mismatch: {path}, {name}')
        case = cases[name]
        if require_complete:
            if set(variants) != set(case['variants']) - ineligible[name]:
                raise ValueError(f'Missing candidates: {path}, {name}')
            if any(sorted(row['repeat'] for row in rows) != list(range(case['repeats'])) for rows in variants.values()):
                raise ValueError(f'Missing or duplicated repetitions: {path}, {name}')
        results.append(
            dict(
                case=case,
                seconds={v: statistics.median(row['seconds'] for row in rows) for v, rows in variants.items()},
                samples={v: [row['seconds'] for row in rows] for v, rows in variants.items()},
                input_hashes=inputs[name],
                output_hashes=next(iter(outputs)),
                source=path.name,
            )
        )
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', nargs='+', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    all_results = []
    lines = [
        '# Rainbow Smoke classic algorithms: timing tables',
        '',
        'Part of the [Rainbow Smoke research project](../README.md). See the [color-order comparison](order_comparison.md) for methods, interpretation, and recommendations.',
        '',
        'Generated from the linked JSONL records by [summarize_boundary_orders.py](experiments/summarize_boundary_orders.py). Entries are growth seconds; each section states its repetition count. Timings include index construction and exclude JIT compilation and input preparation. A dash means that candidate was not measured in that case.',
        '',
    ]
    for path in args.results:
        results = read_results(path)
        all_results.extend(results)
        lines += [f'## {path.stem}', '', f'[Raw records](results/{path.name}).', '']
        variants = [v for v in VARIANTS if any(v in row['seconds'] for row in results)]
        lines += [
            '| Case | Repetitions | ' + ' | '.join(variants) + ' |',
            '| --- | ---: | ' + ' | '.join('---:' for _ in variants) + ' |',
        ]
        for result in results:
            case, seconds = result['case'], result['seconds']
            values = [f'{seconds[v]:.3f}' if v in seconds else '—' for v in variants]
            lines.append(f'| `{case["id"]}` | {case["repeats"]} | ' + ' | '.join(values) + ' |')
        lines.append('')
    configurations = audit_matching_results(all_results)
    args.output.write_text('\n'.join(lines))
    print(
        json.dumps(
            dict(
                cases=len(all_results),
                distinct_configurations=configurations,
                growth_runs=sum(len(samples) for result in all_results for samples in result['samples'].values()),
            )
        )
    )
    for path in args.results:
        groups = defaultdict(list)
        for result in all_results:
            if result['source'] != path.name:
                continue
            case = result['case']
            groups[(case['a'], case['nra'] if case['a'] else '-', case['q'], tuple(case['shape']), case['c'])].append(
                result
            )
        for group, results in groups.items():
            common = set.intersection(*(set(result['seconds']) for result in results))
            winners = Counter(min(result['seconds'], key=result['seconds'].get) for result in results)
            trees = Counter(
                min((v for v in result['seconds'] if v in TREE_VARIANTS), key=result['seconds'].get)
                for result in results
            )
            summary = {}
            for variant in sorted(common):
                ratios = [result['seconds'][variant] / min(result['seconds'].values()) for result in results]
                summary[variant] = dict(
                    geomean_slowdown=statistics.geometric_mean(ratios),
                    worst_slowdown=max(ratios),
                    sum_seconds=sum(result['seconds'][variant] for result in results),
                )
            print(
                json.dumps(
                    dict(
                        source=path.name,
                        group=group,
                        cases=len(results),
                        winners=winners,
                        fastest_tree=trees,
                        candidates=summary,
                    )
                )
            )


if __name__ == '__main__':
    main()
