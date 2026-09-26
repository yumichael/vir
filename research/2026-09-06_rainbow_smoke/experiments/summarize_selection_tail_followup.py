"""Audit this round's selected outcomes, repetitions, CPU diagnostics, and unfinished comparisons."""

import argparse
import hashlib
import json
import tarfile
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from statistics import median

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parents[1]
RESULTS = PROJECT / 'results'
PREFIX = 'selection_tail_followup'


def manifest_matches_snapshot(path, expected, archive_path):
    """Allow JSON formatting while verifying the original bytes against their recorded hash."""
    current = path.read_bytes()
    if hashlib.sha256(current).hexdigest() == expected:
        return True
    with tarfile.open(archive_path) as archive:
        member = archive.extractfile(str(path.relative_to(ROOT)))
        if member is None:
            return False
        original = member.read()
    return hashlib.sha256(original).hexdigest() == expected and json.dumps(
        json.loads(current), sort_keys=True
    ) == json.dumps(json.loads(original), sort_keys=True)


def records(path):
    if not path.exists():
        return []
    lines = path.read_text().splitlines(keepends=True)
    return [json.loads(line) for line in lines if line.endswith('\n')]


def policy_summaries(comparisons):
    """Score the prospectively named policies without counting shared measurements twice."""
    grouped = defaultdict(list)
    for row in comparisons:
        if row['batch'].endswith('_pilot'):
            continue
        for policy, variant in row['case'].get('policy_variants', {}).items():
            grouped[row['batch'], policy].append((row, variant))
    summaries = []
    for (batch, policy), rows in grouped.items():
        ratios, hot, statuses = [], [], Counter()
        completed = partial = unstarted = incomplete_pools = 0
        for row, variant in rows:
            candidate = row['candidates'][variant]
            statuses.update(candidate['statuses'])
            if not candidate['samples']:
                unstarted += 1
            elif candidate['all_repeats_completed']:
                completed += 1
                hot.append(candidate['hot_median'])
                fastest = row['fastest_all_repeats_completed']
                if fastest is not None:
                    ratios.append(
                        (candidate['hot_median'] / row['candidates'][fastest]['hot_median'], row['case']['id'])
                    )
            else:
                partial += 1
            incomplete_pools += not all(item['all_repeats_completed'] for item in row['candidates'].values())
        worst = max(ratios, default=None)
        summaries.append(
            dict(
                batch=batch,
                policy=policy,
                declared_inputs=len(rows),
                completed_inputs=completed,
                partial_or_failed_inputs=partial,
                unstarted_inputs=unstarted,
                input_pools_with_unfinished_comparators=incomplete_pools,
                chosen_attempt_outcomes=dict(statuses),
                complete_choice_ratio_count=len(ratios),
                ratio_denominator='Fastest candidate whose declared repetitions all completed; unfinished choices have no numeric regret.',
                median_complete_choice_ratio=median(value for value, _ in ratios) if ratios else None,
                worst_complete_choice_ratio=worst[0] if worst else None,
                worst_complete_choice_input=worst[1] if worst else None,
                complete_hot_range=[min(hot), max(hot)] if hot else None,
            )
        )
    return summaries


def audit():
    errors, batches, comparisons = [], {}, []
    source_checks = {}
    for manifest in sorted(RESULTS.glob(f'{PREFIX}_*_cases.json')):
        cases = json.loads(manifest.read_text())
        if not cases or not any(case['variants'] for case in cases):
            continue
        batch = manifest.stem.removesuffix('_cases')
        metadata_path = RESULTS / f'{batch}_metadata.json'
        if metadata_path.exists():
            metadata = json.loads(metadata_path.read_text())
            if not manifest_matches_snapshot(
                manifest, metadata['manifest_sha256'], RESULTS / f'{batch}_sources.tar.gz'
            ):
                errors.append(f'Manifest changed: {batch}')
            for name, expected in metadata['source_sha256'].items():
                if (name, expected) not in source_checks:
                    actual = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                    source_checks[name, expected] = actual == expected
                if not source_checks[name, expected]:
                    errors.append(f'Measured source changed: {batch}: {name}')
        attempts, current = {}, None
        phase_deadline = float('inf')
        phase_limits = {case['id']: case['cap'] for case in cases}
        raw_outcomes = Counter()
        identity = defaultdict(set)
        for row in records(RESULTS / f'{batch}.jsonl'):
            kind = row['event']
            if kind == 'queue_started':
                phase_deadline = row['deadline']
            if kind == 'attempt_started':
                current = row['case_id'], row['variant'], row['repeat']
                attempts[current] = dict(status='running', started=row['timestamp'])
            if current is None:
                continue
            result = attempts[current]
            if kind == 'prepared':
                result['preparation_seconds'] = row['seconds']
                identity[current[0], kind].add(
                    tuple(row[k] for k in ('colors_sha256', 'starts_sha256', 'initial_rng_sha256'))
                )
            elif kind == 'compiled':
                result['first_call_seconds'] = row['seconds']
                if not all(row.get(key, False) for key in ('complete_unique', 'same_paint', 'same_rng')):
                    errors.append(f'Compilation pilot disagreement: {batch}: {current}')
            elif kind == 'phase_factory_prepared':
                result['template_seconds'] = row['seconds']
            elif kind == 'resolved_selection':
                result.setdefault('resolution', []).append({k: row[k] for k in ('variant', 'resolved_variant')})
            elif kind == 'growth_started':
                result['growth_started'] = row.get('wall_time', row['timestamp'])
                result['cpu_start'] = row.get('process_cpu_seconds')
                result['effective_growth_phase_limit_seconds'] = max(
                    0,
                    min(
                        phase_limits[current[0]],
                        phase_deadline - datetime.fromisoformat(result['growth_started']).timestamp(),
                    ),
                )
            elif kind == 'growth':
                result['hot_seconds'] = row['seconds']
                result['migration'] = row.get('migration')
                result['tree_guard'] = row.get('tree_guard')
                result['forest_work'] = row.get('forest_work')
                result['kd_query_work'] = row.get('kd_query_work')
                result['query_work'] = row.get('stats')
                if not all(row.get(key, False) for key in ('complete_unique', 'same_paint', 'same_rng')):
                    errors.append(f'Growth disagreement: {batch}: {current}')
                identity[current[0], kind].add((row['paint_sha256'], row['rng_sha256']))
                if result.get('cpu_start') is not None:
                    interval = (
                        datetime.fromisoformat(row['wall_time']) - datetime.fromisoformat(result['growth_started'])
                    ).total_seconds()
                    cpu = row['process_cpu_seconds'] - result['cpu_start']
                    result['growth_verification_cpu_seconds'] = cpu
                    result['growth_verification_wall_seconds'] = interval
                    result['growth_verification_cpu_fraction'] = cpu / interval if interval else None
            elif kind == 'attempt_finished':
                raw_outcomes[row['status']] += 1
                result.update(
                    status=row['status'],
                    attempt_wall_seconds=row['seconds'],
                    peak_rss_gib=row['peak_rss_bytes'] / 1024**3,
                    error=row.get('error'),
                )
                current = None
        for key, signatures in identity.items():
            if len(signatures) > 1:
                errors.append(f'Identity disagreement: {batch}: {key}')
        expected = sum(len(case['variants']) * case.get('repeats', 1) for case in cases)
        statuses = Counter(item['status'] for item in attempts.values())
        batches[batch] = dict(
            expected_attempts=expected,
            outcomes=dict(statuses),
            raw_outcomes=dict(raw_outcomes),
            unstarted=expected - len(attempts),
        )
        for case in cases:
            candidates = {}
            for variant in case['variants']:
                samples = [
                    attempts[case['id'], variant, repeat]
                    for repeat in range(case.get('repeats', 1))
                    if (case['id'], variant, repeat) in attempts
                ]
                hot = [item['hot_seconds'] for item in samples if item['status'] == 'completed']
                candidates[variant] = dict(
                    hot_median=median(hot) if hot else None,
                    hot_range=[min(hot), max(hot)] if hot else None,
                    repeat_ratio=max(hot) / min(hot) if hot and min(hot) else None,
                    all_repeats_completed=len(hot) == case.get('repeats', 1),
                    nominal_growth_phase_limit_seconds=case['cap'],
                    statuses=dict(Counter(item['status'] for item in samples)),
                    samples=samples,
                )
            finished = {name: item['hot_median'] for name, item in candidates.items() if item['hot_median'] is not None}
            fastest = min(finished, key=finished.get) if finished else None
            complete = {name: item['hot_median'] for name, item in candidates.items() if item['all_repeats_completed']}
            fastest_complete = min(complete, key=complete.get) if complete else None
            chosen = candidates.get('selected', {}).get('hot_median')
            proposal = case.get('proposal_variant', 'selected')
            comparisons.append(
                dict(
                    batch=batch,
                    case=case,
                    candidates=candidates,
                    fastest_completed=fastest,
                    selected_completed_ratio=chosen / finished[fastest] if chosen and fastest else None,
                    fastest_all_repeats_completed=fastest_complete,
                    selected_complete_comparison_ratio=(
                        complete['selected'] / complete[fastest_complete]
                        if 'selected' in complete and fastest_complete
                        else None
                    ),
                    proposal_variant=proposal,
                    proposal_complete_comparison_ratio=(
                        complete[proposal] / complete[fastest_complete]
                        if proposal in complete and fastest_complete
                        else None
                    ),
                    proposal_over_selected_ratio=(
                        complete[proposal] / complete['selected']
                        if proposal in complete and 'selected' in complete
                        else None
                    ),
                )
            )
    return dict(
        timestamp=datetime.now(UTC).isoformat(),
        audit_errors=sorted(set(errors)),
        checked_source_versions=len(source_checks),
        batches=batches,
        policy_summaries=policy_summaries(comparisons),
        comparisons=comparisons,
    )


def tables(summary):
    lines = [
        '# Selection tails: measured candidate times',
        '',
        'Generated from the frozen manifests and ledgers. Times are hot growth seconds, using medians where repetitions exist. A capped or unstarted choice has no completed runtime. Growth-phase limits also cover verification and hashing, so a timeout is not a strict lower bound on isolated hot growth. Candidate CPU diagnostics cover that same larger event interval.',
        '',
        '| Input | Shape | Candidate | Hot median | Repeat range | Outcomes |',
        '| ----- | ----- | --------- | ---------: | -----------: | -------- |',
    ]
    for comparison in summary['comparisons']:
        if comparison['batch'].endswith('_pilot'):
            continue
        case = comparison['case']
        for name, candidate in comparison['candidates'].items():
            value, limits = candidate['hot_median'], candidate['hot_range']
            hot = '—' if value is None else f'{value:.3f}'
            extent = '—' if limits is None else f'{limits[0]:.3f}-{limits[1]:.3f}'
            outcomes = ', '.join(f'{n} {state}' for state, n in candidate['statuses'].items()) or 'unstarted'
            capped = [
                row['effective_growth_phase_limit_seconds']
                for row in candidate['samples']
                if row['status'] in ('growth_timeout', 'deadline') and 'effective_growth_phase_limit_seconds' in row
            ]
            if capped:
                outcomes += f'; phase limits {min(capped):.2f}-{max(capped):.2f}s'
            lines.append(
                f'| `{case["id"]}` | {case["shape"][0]}x{case["shape"][1]} | `{name}` | {hot} | {extent} | {outcomes} |'
            )
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--tables', type=Path)
    args = parser.parse_args()
    summary = audit()
    if args.output:
        args.output.write_text(json.dumps(summary, indent=2) + '\n')
    if args.tables:
        args.tables.write_text(tables(summary))
    print(json.dumps({key: value for key, value in summary.items() if key != 'comparisons'}, indent=2))
