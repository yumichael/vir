"""Reuse the complete source/identity audit and expose this round's parameter coverage."""

import argparse
import json
from collections import Counter, defaultdict
from statistics import median

import summarize_selection_tail_followup as previous


def audit():
    old = previous.PREFIX
    previous.PREFIX = 'allrgb_audit'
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
    bookkeeping = {
        'id',
        'variants',
        'cap',
        'repeats',
        'cohort',
        'origin_case_id',
        'source_case_id',
        'policy_variants',
        'proposal_variant',
    }
    identities = defaultdict(lambda: dict(batches=set(), names=set(), prepared=set(), growth=set()))
    case_keys = {}
    for row in result['comparisons']:
        case = row['case']
        key = json.dumps({name: value for name, value in case.items() if name not in bookkeeping}, sort_keys=True)
        case_keys[row['batch'], case['id']] = key
    for batch in result['batches']:
        current = None
        for event in previous.records(previous.RESULTS / f'{batch}.jsonl'):
            if event['event'] == 'attempt_started':
                current = batch, event['case_id'], event['variant'], event['timestamp']
            elif event['event'] == 'complete_factory_prepared' and current in samples:
                sample = samples[current]
                sample['complete_factory_seconds'] = event['seconds']
                if 'first_call_seconds' in sample:
                    sample['factory_plus_first_call_seconds'] = event['seconds'] + sample['first_call_seconds']
            elif event['event'] == 'attempt_finished':
                current = None
            if event['event'] in ('prepared', 'growth'):
                key = case_keys[batch, event['case_id']]
                group = identities[key]
                group['batches'].add(batch)
                group['names'].add(event['case_id'])
                fields = (
                    ('colors_sha256', 'starts_sha256', 'initial_rng_sha256')
                    if event['event'] == 'prepared'
                    else ('paint_sha256', 'rng_sha256')
                )
                group[event['event']].add(tuple(event[field] for field in fields))
    cross_batch = [group for group in identities.values() if len(group['batches']) > 1]
    for group in cross_batch:
        for kind in ('prepared', 'growth'):
            if len(group[kind]) > 1:
                result['audit_errors'].append(f'Cross-batch {kind} disagreement: {sorted(group["names"])}')
    result['cross_batch_identity_groups'] = len(cross_batch)
    result['measured_input_configurations'] = len(identities)
    groups = defaultdict(lambda: dict(comparisons=0, inputs=set(), outcomes=Counter(), choices=Counter()))
    for row in result['comparisons']:
        case = row['case']
        size = 'pilot' if row['batch'].endswith('_pilot') else 'full' if case['shape'] == [4096, 4096] else 'medium'
        key = (
            size,
            case['a'],
            case['q'],
            str(case['cd']),
            case['nra'] if case['a'] == 1 else None,
            str(case['pd']) if case['a'] == 2 else None,
            case['g'],
            case['cj'],
        )
        group = groups[key]
        group['comparisons'] += len(row['candidates'])
        group['inputs'].add(case['id'])
        for name, candidate in row['candidates'].items():
            group['outcomes'].update(candidate['statuses'])
            if name in ('selected', 'audit_proposed', 'audit_selected'):
                for sample in candidate['samples']:
                    for resolution in sample.get('resolution', []):
                        group['choices'][resolution['resolved_variant']] += 1
    result['parameter_coverage'] = [
        dict(
            size=key[0],
            a=key[1],
            q=key[2],
            cd=key[3],
            nra=key[4],
            pd=key[5],
            g=key[6],
            cj=key[7],
            inputs=len(value['inputs']),
            comparisons=value['comparisons'],
            outcomes=dict(value['outcomes']),
            recorded_choices=dict(value['choices']),
        )
        for key, value in groups.items()
    ]
    development = {row['case']['id']: row for row in result['comparisons'] if row['batch'] == 'allrgb_audit_attacks'}
    replay = []
    for row in result['comparisons']:
        if row['batch'] != 'allrgb_audit_selected_attacks':
            continue
        original = development[row['case']['origin_case_id']]
        chosen = row['candidates']['audit_selected']
        if not chosen['all_repeats_completed']:
            continue
        controls = {
            name: candidate['hot_median']
            for name, candidate in original['candidates'].items()
            if candidate['all_repeats_completed']
        }
        fastest = min(controls, key=controls.__getitem__)
        replay.append(
            dict(
                case_id=row['case']['id'],
                control_case_id=original['case']['id'],
                hot_seconds=chosen['hot_median'],
                fastest_prior_control=fastest,
                fastest_prior_control_seconds=controls[fastest],
                ratio_to_fastest_completed=chosen['hot_median'] / min(controls[fastest], chosen['hot_median']),
            )
        )
    ratios = [row['ratio_to_fastest_completed'] for row in replay]
    result['matched_development_replay'] = dict(
        interpretation='Development replay compared across batches with prior exact-input controls; not independent validation.',
        completed_inputs=len(replay),
        median_ratio=median(ratios) if ratios else None,
        worst_ratio=max(ratios) if ratios else None,
        inputs=replay,
    )
    return result


def tables(result):
    lines = [
        previous.tables(result).replace('# Selection tails:', '# Allrgb audit:', 1),
        '## Full-size setup and resource observations',
        '',
        'First call includes compilation and small growth. Factory setup is separately recorded by the final integration adapter; a dash means unavailable, not zero. Preparation includes palette and order generation. First-call, factory and preparation columns use medians of recorded samples; RSS is the largest worker peak and includes preparation/compilation. CPU fraction covers growth plus verification, so it cannot diagnose CPU frequency or memory stalls.',
        '',
        '| Input | Candidate | First call (s) | Factory (s) | Preparation (s) | Peak RSS (GiB) | CPU fraction |',
        '| --- | --- | ---: | ---: | ---: | ---: | ---: |',
    ]
    for row in result['comparisons']:
        if row['batch'].endswith('_pilot') or row['case']['shape'] != [4096, 4096]:
            continue
        for name, candidate in row['candidates'].items():
            values = []
            for key in (
                'first_call_seconds',
                'complete_factory_seconds',
                'preparation_seconds',
                'peak_rss_gib',
                'growth_verification_cpu_fraction',
            ):
                samples = [s[key] for s in candidate['samples'] if s.get(key) is not None]
                aggregate = max if key == 'peak_rss_gib' else median
                values.append(f'{aggregate(samples):.3f}' if samples else '—')
            lines.append(f'| `{row["case"]["id"]}` | `{name}` | {" | ".join(values)} |')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=previous.Path, required=True)
    parser.add_argument('--tables', type=previous.Path)
    args = parser.parse_args()
    result = audit()
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    if args.tables:
        args.tables.write_text(tables(result))
    print(
        json.dumps(
            dict(
                audit_errors=result['audit_errors'],
                checked_source_versions=result['checked_source_versions'],
                batches=result['batches'],
            )
        )
    )
