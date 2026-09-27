"""Audit precision/jitter ledgers and pair contemporaneous dtype measurements."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

import precision_jitter_sources as sources
import summarize_selection_tail_followup as previous


def audit():
    old = previous.PREFIX
    previous.PREFIX = 'precision_jitter'
    try:
        result = previous.audit()
    finally:
        previous.PREFIX = old
    samples = {
        (row['batch'], row['case']['id'], variant, sample['started']): sample
        for row in result['comparisons']
        for variant, candidate in row['candidates'].items()
        for sample in candidate['samples']
    }
    transformed_checks = {}
    for batch in result['batches']:
        current = None
        for event in previous.records(previous.RESULTS / f'{batch}.jsonl'):
            if event['event'] == 'precision_sources':
                for name, expected in event['transformed'].items():
                    key = name, expected['original_sha256'], expected['transformed_sha256']
                    if key not in transformed_checks:
                        path = sources.PROJECT / name
                        original = path.read_text()
                        actual = sources.transform(original, path)
                        transformed_checks[key] = (
                            hashlib.sha256(original.encode()).hexdigest() == expected['original_sha256']
                            and hashlib.sha256(actual.encode()).hexdigest() == expected['transformed_sha256']
                        )
            if event['event'] == 'attempt_started':
                current = batch, event['case_id'], event['variant'], event['timestamp']
            elif current in samples:
                sample = samples[current]
                if event['event'] == 'complete_factory_prepared':
                    sample['complete_factory_seconds'] = event['seconds']
                elif event['event'] == 'growth':
                    for field in ('array_bytes', 'borrowed_palette_bytes', 'coordinate_dtypes', 'paint_sha256'):
                        sample[field] = event.get(field)
                elif event['event'] == 'precision_prepared':
                    sample['precision_prepared'] = event
                elif event['event'] == 'attempt_finished':
                    current = None
    result['transformed_source_versions_checked'] = len(transformed_checks)
    result['audit_errors'].extend(
        f'Transformed source changed: {name}' for (name, _, _), matches in transformed_checks.items() if not matches
    )
    groups = defaultdict(dict)
    for row in result['comparisons']:
        case = row['case']
        dtype = case['precision']
        key = row['batch'], case['id'].removesuffix('_' + dtype)
        groups[key][dtype] = row
    pairs = []
    for (batch, name), group in groups.items():
        if 'float32' not in group or 'float64' not in group:
            continue
        small, large = group['float32'], group['float64']
        choices = [(variant, variant, variant) for variant in set(small['candidates']) & set(large['candidates'])]
        policies32 = small['case'].get('policy_variants', {})
        policies64 = large['case'].get('policy_variants', {})
        choices.extend(
            (f'policy:{policy}', policies32[policy], policies64[policy])
            for policy in policies32.keys() & policies64.keys()
            if policy != 'audit'
        )
        for variant, variant32, variant64 in choices:
            a, b = small['candidates'][variant32], large['candidates'][variant64]
            complete = a['all_repeats_completed'] and b['all_repeats_completed']
            pairs.append(
                dict(
                    batch=batch,
                    input=name,
                    case={key: value for key, value in small['case'].items() if key not in ('id', 'precision')},
                    variant=variant,
                    variant32=variant32,
                    variant64=variant64,
                    both_complete=complete,
                    complete_candidate_pools=all(
                        candidate['all_repeats_completed']
                        for comparison in (small, large)
                        for candidate in comparison['candidates'].values()
                    ),
                    hot32=a['hot_median'],
                    hot64=b['hot_median'],
                    float32_speedup=b['hot_median'] / a['hot_median'] if complete else None,
                    first_call32=median([s['first_call_seconds'] for s in a['samples'] if 'first_call_seconds' in s])
                    if any('first_call_seconds' in s for s in a['samples'])
                    else None,
                    first_call64=median([s['first_call_seconds'] for s in b['samples'] if 'first_call_seconds' in s])
                    if any('first_call_seconds' in s for s in b['samples'])
                    else None,
                    peak_rss32=max([s.get('peak_rss_gib', 0) for s in a['samples']], default=None),
                    peak_rss64=max([s.get('peak_rss_gib', 0) for s in b['samples']], default=None),
                    states32=a['statuses'],
                    states64=b['statuses'],
                    fastest32=small['fastest_all_repeats_completed'],
                    fastest64=large['fastest_all_repeats_completed'],
                    paint_matches_across_precisions=(
                        {s.get('paint_sha256') for s in a['samples']} == {s.get('paint_sha256') for s in b['samples']}
                    )
                    if complete
                    else None,
                )
            )
    result['precision_pairs'] = sorted(pairs, key=lambda row: (row['batch'], row['input'], row['variant']))
    grouped = defaultdict(list)
    for pair in pairs:
        if not pair['batch'].endswith('_pilot') and pair['both_complete'] and pair['variant'] == 'audit_selected':
            grouped[pair['batch']].append(pair)
    result['precision_summaries'] = {
        batch: dict(
            matched_inputs=len(rows),
            median_float32_speedup=median(row['float32_speedup'] for row in rows),
            range_float32_speedup=[
                min(row['float32_speedup'] for row in rows),
                max(row['float32_speedup'] for row in rows),
            ],
            above_10_percent=sum(row['float32_speedup'] > 1.1 for row in rows),
            below_minus_10_percent=sum(row['float32_speedup'] < 1 / 1.1 for row in rows),
            rank_comparison_inputs=sum(row['complete_candidate_pools'] for row in rows),
            identical_fastest=sum(
                row['complete_candidate_pools'] and row['fastest32'] == row['fastest64'] for row in rows
            ),
            identical_paint=sum(row['paint_matches_across_precisions'] for row in rows),
        )
        for batch, rows in grouped.items()
    }
    result['dtype_policy_summaries'] = [
        row | dict(precision=dtype)
        for dtype in ('float32', 'float64')
        for row in previous.policy_summaries(
            [comparison for comparison in result['comparisons'] if comparison['case']['precision'] == dtype]
        )
    ]
    policies = defaultdict(list)
    for row in pairs:
        if row['variant'].startswith('policy:') and row['both_complete'] and not row['batch'].endswith('_pilot'):
            policies[row['batch'], row['variant']].append(row)
    result['policy_precision_summaries'] = [
        dict(
            batch=batch,
            policy=policy.removeprefix('policy:'),
            completed_pairs=len(rows),
            median_float32_speedup=median(row['float32_speedup'] for row in rows),
            range_float32_speedup=[
                min(row['float32_speedup'] for row in rows),
                max(row['float32_speedup'] for row in rows),
            ],
            different_dtype_choices=sum(row['variant32'] != row['variant64'] for row in rows),
        )
        for (batch, policy), rows in sorted(policies.items())
    ]
    result['outcomes'] = dict(sum((Counter(batch['outcomes']) for batch in result['batches'].values()), Counter()))
    return result


def tables(summary):
    lines = [
        '# Precision and jitter timing comparisons',
        '',
        'Hot growth seconds; medians for repeated cases. Speedup is float64/float32, so values above one favor float32. First-call times include compilation and a small growth. Each dtype has its own exact-output checks; images need not match across dtypes. Missing or capped cases have no speedup.',
        '',
        'Case manifests beside the ledgers record the complete order recipe, seed, graph, jitter, and candidate list. The summary JSON also retains preparation, factory costs, memory arrays, CPU fractions, migration counters, and incomplete attempts.',
        '',
    ]

    def number(value):
        return '—' if value is None else f'{value:.3f}'

    last_batch = None
    paired = set()
    for row in summary['precision_pairs']:
        if row['batch'].endswith('_pilot'):
            continue
        if last_batch != row['batch']:
            last_batch = row['batch']
            lines.extend(
                [
                    '',
                    f'## {last_batch.removeprefix("precision_jitter_")}',
                    '',
                    f'[Inputs and order recipes](results/{last_batch}_cases.json).',
                    '',
                    '| Input | Candidate | Float64 hot | Float32 hot | Speedup | First call 64/32 | Peak GiB 64/32 | Outcomes 64/32 |',
                    '| ----- | --------- | ----------: | ----------: | ------: | ---------------: | -------------: | -------------- |',
                ]
            )
        paired.update(
            (row['batch'], row['input'] + '_' + dtype, row['variant32' if dtype == 'float32' else 'variant64'])
            for dtype in ('float32', 'float64')
        )
        label = row['variant']
        if row['variant32'] != row['variant64']:
            label += f' ({row["variant64"]} / {row["variant32"]})'
        lines.append(
            f'| `{row["input"]}` | `{label}` | {number(row["hot64"])} | {number(row["hot32"])} | '
            f'{number(row["float32_speedup"])} | {number(row["first_call64"])}/{number(row["first_call32"])} | '
            f'{number(row["peak_rss64"])}/{number(row["peak_rss32"])} | '
            f'{row["states64"] or "unstarted"} / {row["states32"] or "unstarted"} |'
        )
    unpaired = [
        row
        for row in summary['comparisons']
        if not row['batch'].endswith('_pilot')
        and not row['batch'].endswith(('_smoke', '_jitter_exact'))
        and any((row['batch'], row['case']['id'], variant) not in paired for variant in row['candidates'])
    ]
    if unpaired:
        lines.extend(
            [
                '',
                '## Unpaired precision inputs',
                '',
                'These inputs test jitter or other coverage in one precision. They do not establish a dtype speedup. Status counts include censored or unstarted measurements; a hot time from only some repetitions is provisional.',
                '',
                '| Input | Precision | Candidate | Hot seconds | Status counts |',
                '| ----- | --------- | --------- | ----------: | ------------- |',
            ]
        )
        for row in unpaired:
            for variant, candidate in sorted(row['candidates'].items()):
                if (row['batch'], row['case']['id'], variant) in paired:
                    continue
                lines.append(
                    f'| `{row["case"]["id"]}` | {row["case"]["precision"]} | `{variant}` | '
                    f'{number(candidate["hot_median"])} | {candidate["statuses"]} |'
                )
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--tables', type=Path)
    args = parser.parse_args()
    result = audit()
    if args.output:
        args.output.write_text(json.dumps(result, indent=2) + '\n')
    if args.tables:
        args.tables.write_text(tables(result))
    print(
        json.dumps(
            {key: value for key, value in result.items() if key not in ('comparisons', 'precision_pairs')}, indent=2
        )
    )
