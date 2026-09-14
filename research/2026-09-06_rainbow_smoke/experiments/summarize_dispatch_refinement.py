"""Audit exact identities and report prospective dispatch costs, including caps and unstarted work."""

import argparse
import hashlib
import json
import statistics
import tarfile
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path

from palette_dispatch_policy import select_index as previous_selection

RESULTS = Path(__file__).resolve().parents[1] / 'results'


def read(path):
    if not path.exists():
        return []
    contents = path.read_text()
    lines = contents.splitlines()
    # A live worker can be in the middle of its last append. Never ignore a malformed completed line.
    if contents and not contents.endswith('\n'):
        lines.pop()
    return [json.loads(line) for line in lines]


def regret_statistics(values):
    if not values:
        return dict(measured=0, median=None, p90=None, p95=None, maximum=None, over_2x=0)
    quantiles = statistics.quantiles(values, n=20, method='inclusive') if len(values) > 1 else values * 19
    return dict(
        measured=len(values),
        median=statistics.median(values),
        p90=quantiles[17],
        p95=quantiles[18],
        maximum=max(values),
        over_2x=sum(value > 2 for value in values),
    )


def audit_sources(batch, manifest, records):
    """Verify recorded source bytes and case declarations against each measurement archive."""
    metadata_path = RESULTS / f'dispatch_refinement_{batch}_metadata.json'
    if not metadata_path.exists():
        return None
    metadata = json.loads(metadata_path.read_text())
    sources = metadata['source_sha256']
    with tarfile.open(RESULTS / f'dispatch_refinement_{batch}_sources.tar.gz') as archive:
        for name, expected in sources.items():
            actual = hashlib.sha256(archive.extractfile(name).read()).hexdigest()
            if actual != expected:
                raise AssertionError(f'Archived source hash mismatch: {batch}: {name}')
        archived_manifest = archive.extractfile(str(manifest.relative_to(RESULTS.parents[2]))).read()
    if hashlib.sha256(archived_manifest).hexdigest() != metadata['manifest_sha256']:
        raise AssertionError(f'Archived manifest hash mismatch: {batch}')
    checkout = manifest.read_bytes()
    expected_checkout = metadata.get('checkout_manifest_sha256', metadata['manifest_sha256'])
    if hashlib.sha256(checkout).hexdigest() != expected_checkout or json.loads(checkout) != json.loads(
        archived_manifest
    ):
        raise AssertionError(f'Checkout cases differ from the measured declaration: {batch}')
    queues = [row for row in records if row['event'] == 'queue_started']
    for row in queues:
        if row['manifest_sha256'] != metadata['manifest_sha256'] or any(
            sources.get(name) != expected for name, expected in row['source_sha256'].items()
        ):
            raise AssertionError(f'Queue source/manifest hashes differ from the archive metadata: {batch}')
    return dict(
        archived_source_files=len(sources),
        verified_queue_starts=len(queues),
        archived_manifest_sha256=metadata['manifest_sha256'],
        checkout_manifest_sha256=expected_checkout,
        additional_archived_sources=sorted(set(sources) - set(queues[0]['source_sha256'])) if queues else [],
        policy_sha256={name: digest for name, digest in sources.items() if '/dispatch_refinement_policy' in name},
    )


def check_origins(cases, records, sources, *, allow_missing_growth=False):
    """Check every repeated case's inputs/outputs against its origin, including other backends."""
    historical = {}
    fields = {
        'prepared': ('colors_sha256', 'starts_sha256', 'initial_rng_sha256'),
        'growth': ('paint_sha256', 'rng_sha256'),
    }
    for source in sources:
        for row in read(RESULTS / source):
            if row['event'] in fields:
                key = row['case_id'], row['event']
                value = tuple(row[field] for field in fields[row['event']])
                if key in historical and historical[key] != value:
                    raise AssertionError(f'Historical identity disagreement: {key}')
                historical[key] = value
    origins = {case['id']: case['origin_case_id'] for case in cases if 'origin_case_id' in case}
    checked = 0
    unavailable_growth = set()
    for row in records:
        if row['event'] in fields and row['case_id'] in origins:
            key = origins[row['case_id']], row['event']
            if key not in historical and row['event'] == 'growth' and allow_missing_growth:
                unavailable_growth.add(key[0])
                continue
            value = tuple(row[field] for field in fields[row['event']])
            if historical.get(key) != value:
                raise AssertionError(f'Fresh control differs from historical input/output: {key}')
            checked += 1
    return dict(sources=sources, matched_events=checked, unavailable_growth_origins=sorted(unavailable_growth))


def summarize(batch, *, development_fit=False):
    if development_fit and batch not in ('controls', 'development', 'guard', 'scaling'):
        raise ValueError('Development fit is limited to ordinary training measurements.')
    manifest = RESULTS / f'dispatch_refinement_{batch}_cases.json'
    cases = json.loads(manifest.read_text())
    records = read(RESULTS / f'dispatch_refinement_{batch}.jsonl')
    source_audit = audit_sources(batch, manifest, records)
    features, attempts, growths, identities = {}, {}, defaultdict(list), {}
    mismatches, caps, starts, deadlines = [], {}, {}, {}
    started_attempts = set()
    current_deadline = None
    for row in records:
        event = row['event']
        if event == 'queue_started':
            current_deadline = row['deadline']
        elif event == 'attempt_started':
            started_attempts.add((row['case_id'], row['variant'], row['repeat']))
        elif event == 'features':
            features[row['case_id']] = row
        elif event == 'growth_started':
            key = row['case_id'], row['variant'], row.get('attempt_repeat', row.get('repeat', 0))
            starts[key] = datetime.fromisoformat(row['wall_time']).timestamp()
            deadlines[key] = current_deadline
        elif event == 'attempt_finished':
            attempts[row['case_id'], row['variant'], row['repeat']] = row
        if event in ('prepared', 'growth'):
            fields = (
                ('colors_sha256', 'starts_sha256', 'initial_rng_sha256')
                if event == 'prepared'
                else ('paint_sha256', 'rng_sha256')
            )
            key = row['case_id'], event
            value = tuple(row[field] for field in fields)
            if key in identities and identities[key] != value:
                mismatches.append(key)
            identities[key] = value
        if event == 'growth':
            growths[row['case_id'], row['variant']].append(row['seconds'])
    if mismatches:
        raise AssertionError(f'Exact input/output mismatches: {mismatches}')
    history_sources = {
        'controls': ['palette_dispatch_full.jsonl', 'palette_dispatch_supplemental.jsonl'],
        'profiles': ['dispatch_refinement_development.jsonl'],
        'followup': ['dispatch_refinement_validation.jsonl'],
        'compaction': [
            'dispatch_refinement_blocks.jsonl',
            'dispatch_refinement_controls.jsonl',
            'dispatch_refinement_validation.jsonl',
            'palette_dispatch_full.jsonl',
        ],
        'compaction_contrasts': ['dispatch_refinement_followup.jsonl'],
        'a1_tail': ['dispatch_refinement_completion.jsonl'],
        'box_repeats': ['dispatch_refinement_validation.jsonl'],
        'boxes': [
            'dispatch_refinement_validation.jsonl',
            'dispatch_refinement_followup.jsonl',
            'dispatch_refinement_completion.jsonl',
            'dispatch_refinement_compaction.jsonl',
        ],
    }
    history = (
        check_origins(cases, records, history_sources[batch], allow_missing_growth=batch == 'a1_tail')
        if batch in history_sources
        else None
    )
    if batch == 'completion':
        source = 'dispatch_refinement_validation.jsonl'
        prepared = {row['case_id'] for row in read(RESULTS / source) if row['event'] == 'prepared'}
        repeated = [case | dict(origin_case_id=case['id']) for case in cases if case['id'] in prepared]
        history = check_origins(repeated, records, [source], allow_missing_growth=True)
    harvested = read(RESULTS / 'dispatch_refinement_control_features.jsonl') if batch == 'controls' else []
    for row in harvested:
        if row['event'] == 'prepared':
            value = tuple(row[field] for field in ('colors_sha256', 'starts_sha256', 'initial_rng_sha256'))
            if value != identities[row['case_id'], 'prepared']:
                raise AssertionError(f'Control feature harvest changed inputs: {row["case_id"]}')
        elif row['event'] == 'features' and development_fit:
            features[row['case_id']] = row
    population_harvest = read(RESULTS / 'dispatch_refinement_population_features.jsonl')
    identifiers = {case['id'] for case in cases}
    for row in population_harvest:
        if row.get('case_id') not in identifiers:
            continue
        if row['event'] == 'prepared':
            value = tuple(row[field] for field in ('colors_sha256', 'starts_sha256', 'initial_rng_sha256'))
            if value != identities[row['case_id'], 'prepared']:
                raise AssertionError(f'Population feature harvest changed inputs: {row["case_id"]}')
        elif row['event'] == 'features' and development_fit:
            features[row['case_id']] = row
    if development_fit:
        from dispatch_refinement_policy import select_index
    else:

        def select_index(case, values):
            return values['selection_proposal']

    if batch == 'followup' and source_audit:
        from dispatch_refinement_policy import select_index as r1_selection

        policy_path = Path(__file__).with_name('dispatch_refinement_policy.py')
        expected = source_audit['policy_sha256'][str(policy_path.relative_to(RESULTS.parents[2]))]
        if hashlib.sha256(policy_path.read_bytes()).hexdigest() != expected:
            raise AssertionError('The R1 comparison requires the policy frozen with the follow-up measurements.')

    result = []
    planned, effective_statuses = set(), Counter()
    for case in cases:
        identifier = case['id']
        times = {
            variant: statistics.median(growths[identifier, variant])
            for variant in case['variants']
            if growths[identifier, variant]
        }
        statuses = {}
        for variant in case['variants']:
            for repeat in range(case.get('repeats', 1)):
                key = identifier, variant, repeat
                planned.add(key)
                raw = attempts.get(key, {}).get('status', 'running' if key in started_attempts else 'unstarted')
                status = raw
                if raw == 'growth_timeout' and deadlines.get(key) is not None:
                    if deadlines[key] - starts.get(key, deadlines[key]) < case['cap'] - 0.5:
                        status = 'deadline'
                effective_statuses[status] += 1
                statuses[f'{variant}/{repeat}'] = status
                if status == 'growth_timeout':
                    caps[identifier, variant] = case['cap']
        f = features.get(identifier)
        old = previous_selection(case, f)[0] if f else None
        selected, rule = select_index(case, f) if f else (None, None)
        r1 = r1_selection(case, f)[0] if batch == 'followup' and f else None
        fastest = min(times, key=times.get) if times else None
        result.append(
            dict(
                case_id=identifier,
                algorithm=case['a'],
                nra=case['nra'],
                space=case['q'],
                shape=case['shape'],
                instrumented=case.get('instrument', False),
                cohort=case.get('cohort', batch),
                dispatch_evaluation=(
                    not case.get('instrument', False)
                    and not batch.startswith('compaction')
                    and batch not in ('box_pilot', 'boxes', 'box_repeats', 'a1_tail')
                    and (batch != 'followup' or case['cohort'] == 'new_parameters')
                ),
                selected=selected,
                selected_in_candidates=selected in case['variants'] if selected else None,
                rule=rule,
                previous=old,
                r1=r1,
                r1_in_candidates=r1 in case['variants'] if r1 else None,
                fastest=fastest,
                seconds=times,
                statuses=statuses,
                ratio=times[selected] / times[fastest] if selected in times else None,
                previous_ratio=times[old] / times[fastest] if old in times else None,
                r1_ratio=times[r1] / times[fastest] if r1 in times else None,
                r1_ratio_lower_bound=caps[identifier, r1] / times[fastest]
                if fastest and (identifier, r1) in caps
                else None,
                ratio_lower_bound=caps[identifier, selected] / times[fastest]
                if fastest and (identifier, selected) in caps
                else None,
                selected_growth_capped=(identifier, selected) in caps,
                previous_growth_capped=(identifier, old) in caps,
                r1_growth_capped=(identifier, r1) in caps,
                cap_seconds={
                    variant: caps[identifier, variant] for variant in case['variants'] if (identifier, variant) in caps
                },
            )
        )
    evaluated = [row for row in result if row['dispatch_evaluation']]
    ratios = [row['ratio'] for row in evaluated if row['ratio'] is not None]
    previous_ratios = [row['previous_ratio'] for row in evaluated if row['previous_ratio'] is not None]
    feature_times = [row['seconds'] for row in records if row['event'] == 'features']
    cold_times = [row['seconds'] for row in records if row['event'] == 'compiled']
    cold_by_variant = defaultdict(list)
    for row in records:
        if row['event'] == 'compiled':
            cold_by_variant[row['variant']].append(row['seconds'])
    harvest_times = [row['seconds'] for row in harvested if row['event'] == 'features']
    population_times = [row['grid_population_seconds'] for row in features.values() if 'grid_population_seconds' in row]
    by_algorithm = {}
    for algorithm in (0, 1, 2):
        subset = [row for row in evaluated if row['algorithm'] == algorithm]
        by_algorithm[str(algorithm)] = dict(
            cases=len(subset),
            selected=regret_statistics([row['ratio'] for row in subset if row['ratio'] is not None]),
            previous=regret_statistics([row['previous_ratio'] for row in subset if row['previous_ratio'] is not None]),
            selected_growth_capped=sum(row['selected_growth_capped'] for row in subset),
        )
    return dict(
        batch=batch,
        evaluation='instrumented profiles; not dispatch-fit timings'
        if batch == 'profiles'
        else 'index comparison; not dispatch-fit timings'
        if batch.startswith('compaction') or batch in ('box_pilot', 'boxes', 'box_repeats', 'a1_tail')
        else 'recorded prospective selection on new parameters; repeats, scaling and profiles excluded'
        if batch == 'followup'
        else 'development fit using current policy'
        if development_fit
        else 'recorded prospective selection',
        planned_cases=len(cases),
        planned_attempts=len(planned),
        statuses=dict(effective_statuses),
        completed_growths=sum(len(values) for values in growths.values()),
        checked_identities=len(identities),
        source_archive_audit=source_audit,
        origin_identity_audit=history,
        selected_measured=len(ratios),
        selected_not_in_candidates=[row['case_id'] for row in evaluated if row['selected_in_candidates'] is False],
        selected_growth_capped=sum(row['selected_growth_capped'] for row in evaluated),
        previous_growth_capped=sum(row['previous_growth_capped'] for row in evaluated),
        selected_cap_lower_bounds_over_2x=sum(
            row['ratio_lower_bound'] is not None and row['ratio_lower_bound'] > 2 for row in evaluated
        ),
        median_ratio=statistics.median(ratios) if ratios else None,
        max_ratio=max(ratios) if ratios else None,
        losses_over_2x=sum(value > 2 for value in ratios),
        regret=regret_statistics(ratios),
        previous_regret=regret_statistics(previous_ratios),
        r1_regret=regret_statistics([row['r1_ratio'] for row in evaluated if row['r1_ratio'] is not None]),
        r1_growth_capped=sum(row['r1_growth_capped'] for row in evaluated),
        r1_not_in_candidates=[row['case_id'] for row in evaluated if row['r1_in_candidates'] is False],
        by_algorithm=by_algorithm,
        by_cohort={
            cohort: dict(
                cases=len(subset := [row for row in result if row['cohort'] == cohort]),
                dispatch_cases=sum(row['dispatch_evaluation'] for row in subset),
                selected=regret_statistics(
                    [row['ratio'] for row in subset if row['dispatch_evaluation'] and row['ratio'] is not None]
                ),
                selected_growth_capped=sum(
                    row['selected_growth_capped'] for row in subset if row['dispatch_evaluation']
                ),
            )
            for cohort in sorted({row['cohort'] for row in result})
        },
        previous_median_ratio=statistics.median(previous_ratios) if previous_ratios else None,
        previous_max_ratio=max(previous_ratios) if previous_ratios else None,
        median_features_seconds=statistics.median(feature_times) if feature_times else None,
        median_first_call_seconds=statistics.median(cold_times) if cold_times else None,
        first_call_medians={variant: statistics.median(times) for variant, times in cold_by_variant.items()},
        median_extended_control_features_seconds=statistics.median(harvest_times) if harvest_times else None,
        median_exact_population_seconds=statistics.median(population_times) if population_times else None,
        peak_rss_gib=max((row.get('peak_rss_bytes', 0) for row in attempts.values()), default=0) / 1024**3,
        cases=result,
    )


def write_tables(summaries, destination):
    lines = [
        '# Dispatch refinement timing tables',
        '',
        'Warm complete growth includes index construction. Caps are unfinished growths; a deadline cutoff is not a completed runtime or a nominal-cap lower bound. Selection ratios compare only attempted, completed candidates. See the manifests and ledgers for preparation, feature, first-call, and memory records.',
        '',
    ]
    for summary in summaries:
        lines += [
            f'## {summary["batch"]}',
            '',
            f'Evaluation: {summary["evaluation"]}. Outcomes: `{json.dumps(summary["statuses"], sort_keys=True)}`.',
            '',
        ]
        for algorithm in (0, 1, 2):
            cases = [row for row in summary['cases'] if row['algorithm'] == algorithm]
            variants = sorted(
                {variant for row in cases for variant in row['seconds']}
                | {variant for row in cases for variant in row['cap_seconds']}
            )
            if not cases or not variants:
                continue
            lines += [
                f'### {summary["batch"].capitalize()}: algorithm {algorithm}',
                '',
                '| Case | Cohort | ' + ' | '.join(variants) + ' | Selected / fastest |',
                '| --- | --- | ' + ' | '.join('---:' for _ in variants) + ' | ---: |',
            ]
            for row in cases:
                cells = []
                for variant in variants:
                    if variant in row['seconds']:
                        cells.append(f'{row["seconds"][variant]:.3f}')
                    elif variant in row['cap_seconds']:
                        cells.append(f'cap {row["cap_seconds"][variant]:g}')
                    else:
                        cells.append('—')
                ratio = f'{row["ratio"]:.3f}' if row['ratio'] is not None else '—'
                if row['ratio_lower_bound'] is not None:
                    ratio = f'> {row["ratio_lower_bound"]:.3f}'
                if not row['dispatch_evaluation']:
                    ratio = '—'
                lines.append(
                    '| `' + row['case_id'] + '` | ' + row['cohort'] + ' | ' + ' | '.join(cells) + f' | {ratio} |'
                )
            lines.append('')
    destination.write_text('\n'.join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        'batches',
        nargs='+',
        choices=[
            'controls',
            'development',
            'guard',
            'profiles',
            'scaling',
            'validation',
            'blocks',
            'followup',
            'compaction',
            'compaction_contrasts',
            'boxes',
            'box_repeats',
            'a1_tail',
            'completion',
        ],
    )
    parser.add_argument('--development-fit', action='store_true')
    args = parser.parse_args()
    summaries = [summarize(batch, development_fit=args.development_fit) for batch in args.batches]
    suffix = 'development_fit' if args.development_fit else 'summary'
    path = RESULTS / f'dispatch_refinement_{suffix}.json'
    path.write_text(json.dumps(dict(as_of=datetime.now(UTC).isoformat(), batches=summaries), indent=2) + '\n')
    if not args.development_fit:
        write_tables(summaries, RESULTS.parent / 'dispatch_refinement_timing_tables.md')
    for summary in summaries:
        print(json.dumps({key: value for key, value in summary.items() if key != 'cases'}))


if __name__ == '__main__':
    main()
