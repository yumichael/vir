"""Audit allrgb strategy ledgers and summarize completed timings without converting caps into measurements."""

import argparse
import hashlib
import json
import statistics
import tarfile
from collections import Counter, defaultdict
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parents[1]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def summarize():
    batches, comparisons, identities = {}, [], defaultdict(lambda: defaultdict(set))
    matched_prefixes = defaultdict(set)
    cross_outputs, cross_members = defaultdict(set), defaultdict(set)
    errors = []
    declarations = [
        json.loads(path.read_text()) for path in (PROJECT / 'results').glob('allrgb_strategy_*declaration.json')
    ]
    for ledger in sorted((PROJECT / 'results').glob('allrgb_strategy_*.jsonl')):
        metadata_path = ledger.with_name(ledger.stem + '_metadata.json')
        if not metadata_path.exists():
            continue
        metadata = json.loads(metadata_path.read_text())
        manifest = ledger.with_name(ledger.stem + '_cases.json')
        cases = {case['id']: case for case in json.loads(manifest.read_text())}
        if digest(manifest.read_bytes()) != metadata['manifest_sha256']:
            errors.append(f'Manifest hash mismatch: {manifest.name}')
        name = str(manifest.relative_to(ROOT))
        declared = [row for row in declarations if name in row.get('manifest_sha256', {})]
        if not declared:
            errors.append(f'No prior declaration for {manifest.name}')
        for declaration in declared:
            if declaration['manifest_sha256'][name] != metadata['manifest_sha256']:
                errors.append(f'Declared manifest mismatch: {manifest.name}')
            if declaration['source_sha256'] != metadata['source_sha256']:
                errors.append(f'Declared candidate source mismatch: {ledger.stem}')
        with tarfile.open(ledger.with_name(ledger.stem + '_sources.tar.gz')) as archive:
            for name, expected in metadata['source_sha256'].items():
                if digest(archive.extractfile(name).read()) != expected:
                    errors.append(f'Archived source mismatch: {ledger.stem}: {name}')
            if digest(archive.extractfile(str(manifest.relative_to(ROOT))).read()) != metadata['manifest_sha256']:
                errors.append(f'Archived manifest mismatch: {ledger.stem}')
        rows = [json.loads(line) for line in ledger.read_text().splitlines()]
        events = Counter(row['event'] for row in rows)
        finishes = [row for row in rows if row['event'] == 'attempt_finished']
        hot, cold, migrations = defaultdict(list), defaultdict(list), defaultdict(list)
        phase_factory, templates, selections = defaultdict(list), defaultdict(list), defaultdict(list)
        prep = defaultdict(list)
        prepared_signatures = {}
        attempt = None
        for row in rows:
            if (
                row['event'] in ('queue_started', 'study_started')
                and row.get('source_sha256') != metadata['source_sha256']
            ):
                errors.append(f'Ledger source mismatch: {ledger.stem}')
            event = row['event']
            if event == 'attempt_started':
                attempt = row['case_id'], row['variant']
            if event in ('prepared', 'growth'):
                fields = (
                    ('colors_sha256', 'starts_sha256', 'initial_rng_sha256')
                    if event == 'prepared'
                    else ('paint_sha256', 'rng_sha256')
                )
                identities[row['case_id']][event].add(tuple(row[key] for key in fields))
            if event == 'growth':
                case = cases[row['case_id']]
                semantics = {key: case.get(key) for key in ('a', 'q', 'cd', 'g', 'pd', 'fcp', 'nra', 'shape')}
                cross_key = digest(
                    json.dumps([semantics, prepared_signatures[row['case_id']]], sort_keys=True).encode()
                )
                cross_outputs[cross_key].add((row['paint_sha256'], row['rng_sha256']))
                cross_members[cross_key].add((ledger.stem, row['case_id']))
                hot[row['case_id'], row['variant']].append(row['seconds'])
                if 'migration' in row:
                    migrations[row['case_id'], row['variant']].append(row['migration'])
                    if ledger.stem.startswith('allrgb_strategy_tail'):
                        matched_prefixes[row['case_id']].add(
                            tuple((key, value) for key, value in sorted(row['migration'].items()) if key != 'seconds')
                        )
            elif event == 'compiled':
                cold[row['case_id'], row['variant']].append(row['seconds'])
            elif event == 'prepared':
                prepared_signatures[row['case_id']] = tuple(
                    row[key] for key in ('colors_sha256', 'starts_sha256', 'initial_rng_sha256')
                )
                prep[row['case_id']].append(row['seconds'])
            elif event == 'phase_factory_prepared':
                key = (
                    attempt
                    if attempt is not None and attempt[0] == row['case_id']
                    else (row['case_id'], row['variant'])
                )
                phase_factory[key].append(row['seconds'])
                templates[key].append(row['shared_template_bytes'])
            elif event == 'resolved_selection':
                key = (
                    attempt
                    if attempt is not None and attempt[0] == row['case_id']
                    else (row['case_id'], row['variant'])
                )
                selections[key].append(
                    {key: row[key] for key in ('variant', 'resolved_variant', 'reason') if key in row}
                )
        statuses = Counter(row['status'] for row in finishes)
        expected = sum(len(case['variants']) * case.get('repeats', 1) for case in cases.values())
        batches[ledger.stem] = dict(
            cases=len(cases),
            planned_attempts=expected,
            started=events['attempt_started'],
            finished=len(finishes),
            statuses=dict(statuses),
            growths=events['growth'],
            queue_completed=bool(events['queue_completed']),
            peak_rss_gib=max((row['peak_rss_bytes'] for row in finishes), default=0) / 1024**3,
            environment={key: metadata[key] for key in ('python', 'platform', 'packages')},
        )
        for identity, case in cases.items():
            candidates = {}
            for variant in case['variants']:
                key = identity, variant
                outcomes = [row for row in finishes if (row['case_id'], row['variant']) == key]
                candidates[variant] = dict(
                    hot_median=statistics.median(hot[key]) if hot[key] else None,
                    hot_samples=hot[key],
                    first_call_median=statistics.median(cold[key]) if cold[key] else None,
                    first_call_samples=cold[key],
                    phase_factory_seconds=phase_factory[key],
                    shared_template_bytes=max(templates[key], default=0),
                    peak_rss_gib=max((row['peak_rss_bytes'] for row in outcomes), default=0) / 1024**3,
                    statuses=dict(Counter(row['status'] for row in outcomes)),
                    migrations=migrations[key],
                    resolved_selections=selections[key],
                )
            completed = {
                name: values['hot_median'] for name, values in candidates.items() if values['hot_median'] is not None
            }
            best = min(completed, key=completed.get) if completed else None
            comparisons.append(
                dict(
                    batch=ledger.stem,
                    case=case,
                    preparation_median=statistics.median(prep[identity]) if prep[identity] else None,
                    candidates=candidates,
                    fastest_completed=best,
                    incumbent_ratio=completed['incumbent'] / completed[best] if 'incumbent' in completed else None,
                    proposed_ratio=completed['proposed'] / completed[best] if 'proposed' in completed else None,
                    proposed_vs_incumbent=(
                        completed['proposed'] / completed['incumbent']
                        if 'proposed' in completed and 'incumbent' in completed
                        else None
                    ),
                    candidate_pool_finished=all(
                        sum(values['statuses'].values()) == case.get('repeats', 1) for values in candidates.values()
                    ),
                )
            )
    for case, stages in identities.items():
        for event, values in stages.items():
            if len(values) != 1:
                errors.append(f'Exactness mismatch: {case}: {event}')
    for case, prefixes in matched_prefixes.items():
        if len(prefixes) != 1:
            errors.append(f'Migration prefix mismatch: {case}')
    for key, outputs in cross_outputs.items():
        if len(outputs) != 1:
            errors.append(f'Cross-batch exactness mismatch: {sorted(cross_members[key])}')
    return dict(
        batches=batches,
        identity_groups=len(identities),
        matched_prefix_groups=len(matched_prefixes),
        cross_batch_identity_groups=sum(len({batch for batch, _ in members}) > 1 for members in cross_members.values()),
        audit_errors=errors,
        comparisons=comparisons,
    )


def timing_tables(summary):
    """Readable selected-path comparisons; retain unfinished or capped outcomes explicitly."""
    if summary['audit_errors']:
        raise ValueError('Resolve the evidence audit before exporting timing tables.')
    lines = [
        '# Allrgb strategy: selected-path timing tables',
        '',
        'Generated from the frozen ledgers by [summarize_allrgb_strategy.py](experiments/summarize_allrgb_strategy.py). '
        'See the [research report](allrgb_strategy.md) for the proposal, interpretation, and earlier development comparisons.',
        '',
        'All images are 4096x4096 allrgb with 24 starts. Times are seconds, using the median when repetitions exist. '
        'Hot growth includes index construction and migration; palette preparation and saving are excluded. '
        'First call includes compilation plus a small growth/verification call. Template setup is separate. '
        'Peak RSS is the largest whole-worker measurement across repetitions, including preparation and compilation.',
        '',
        'Each case lists its expected repetitions and every declared candidate. A missing hot time stays missing; '
        'caps and unfinished attempts are reported as outcomes rather than substituted into timing medians. '
        'Incumbent and proposed may resolve to the same implementation, especially for usual algorithm-2 cases.',
    ]
    cohorts = (
        ('selected_usual', 'Original usual-case confirmations', 'Usual'),
        ('validation', 'Prospective validation', 'Validation'),
        ('selected_carryover', 'Additional parameter settings', 'Carryover'),
        ('selected_edges', 'Final edge cases', 'Edge'),
    )

    def number(value):
        return '—' if value is None else f'{value:.3f}'

    for suffix, title, label in cohorts:
        batch = 'allrgb_strategy_' + suffix
        if batch not in summary['batches']:
            continue
        counts = summary['batches'][batch]
        lines += [
            '',
            f'## {title}',
            '',
            f"[Input and candidate manifest](results/{batch}_cases.json): {counts['finished']} of "
            f"{counts['planned_attempts']} attempts finished; outcomes: {json.dumps(counts['statuses'], sort_keys=True)}.",
        ]
        comparisons = sorted(
            (row for row in summary['comparisons'] if row['batch'] == batch),
            key=lambda row: (row['case']['a'], row['case']['q'], row['case']['nra'], row['case']['family']),
        )
        for row in comparisons:
            case = row['case']
            space = 'Oklab' if case['q'] else 'RGB'
            aggregation = ''
            family = case['family']
            if case['a'] == 1:
                aggregation = ', ' + {'a': 'mean', 'mn': 'minimum', 'mx': 'maximum'}[case['nra']]
                family = family.removesuffix('_' + case['nra'])
            parameters = ', '.join(f'{key}={case[key]}' for key in ('cd', 'cj', 'g', 'fcp', 'pd'))
            lines += [
                '',
                f"### {label}: a={case['a']}, {space}{aggregation}: {family.replace('_', ' ')}",
                '',
                f"`{case['id']}`; `{parameters}`; layout `{case.get('layout', 'random')}`; "
                f"seed {case['x']}; {case.get('repeats', 1)} repetition(s).",
                '',
                '| Candidate | Hot | First call | Template setup | Peak RSS (GiB) | Outcomes |',
                '| --- | ---: | ---: | ---: | ---: | --- |',
            ]
            variants = sorted(row['candidates'], key=lambda name: (name != 'proposed', name != 'incumbent', name))
            for variant in variants:
                data = row['candidates'][variant]
                setup = data['phase_factory_seconds']
                outcomes = (
                    ', '.join(f'{count} {status}' for status, count in sorted(data['statuses'].items())) or 'not run'
                )
                lines.append(
                    f"| `{variant}` | {number(data['hot_median'])} | {number(data['first_call_median'])} | "
                    f"{number(statistics.median(setup) if setup else None)} | "
                    f"{number(data['peak_rss_gib'] if data['statuses'] else None)} | {outcomes} |"
                )
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--tables', type=Path, help='Export readable tables for the selected-path comparison cohorts.')
    args = parser.parse_args()
    summary = summarize()
    if args.output:
        args.output.write_text(json.dumps(summary, indent=2) + '\n')
    else:
        print(json.dumps(summary, indent=2))
    if summary['audit_errors']:
        raise SystemExit('Allrgb evidence audit failed.')
    if args.tables:
        args.tables.write_text(timing_tables(summary))
