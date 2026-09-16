"""Audit the safeguards phase without rewriting the preceding study's aggregate evidence."""

import argparse
import hashlib
import json
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

import summarize_dispatch_refinement as previous
from dispatch_refinement_policy_r2 import select_index as r2_selection
from dispatch_refinement_policy_r3 import select_index as r3_selection

RESULTS = previous.RESULTS
ORIGINS = {
    'box_coverage': ['dispatch_refinement_followup.jsonl'],
    'safeguards_box_rechecks': ['dispatch_refinement_box_coverage.jsonl'],
    'combined_compaction': ['dispatch_refinement_compaction.jsonl'],
    'safeguards_tail': ['dispatch_refinement_a1_tail.jsonl'],
    'safeguards_allowance': [
        'dispatch_refinement_safeguards_migration.jsonl',
        'dispatch_refinement_safeguards_tail.jsonl',
    ],
    'safeguards_allowance_jitter': ['dispatch_refinement_safeguards_migration.jsonl'],
    'safeguards_jitter_tree': ['dispatch_refinement_combined_compaction.jsonl'],
    'safeguards_root_profile': ['dispatch_refinement_safeguards_root_bounds.jsonl'],
    'safeguards_guard_controls': ['dispatch_refinement_box_coverage.jsonl'],
    'safeguards_guard_followup': [
        'dispatch_refinement_box_coverage.jsonl',
        'dispatch_refinement_safeguards_validation.jsonl',
    ],
    'safeguards_plain_guard': ['dispatch_refinement_box_coverage.jsonl'],
    'safeguards_completion': ['dispatch_refinement_safeguards_eligibility.jsonl'],
    'safeguards_root_bounds': [
        'dispatch_refinement_combined_compaction.jsonl',
        'dispatch_refinement_safeguards_tail.jsonl',
        'dispatch_refinement_safeguards_migration.jsonl',
    ],
    'safeguards_migration': [
        'dispatch_refinement_box_coverage.jsonl',
        'dispatch_refinement_followup.jsonl',
        'dispatch_refinement_validation.jsonl',
        'dispatch_refinement_completion.jsonl',
        'dispatch_refinement_combined_compaction.jsonl',
    ],
}


def compare_policy(raw, cases, records, revision, select_index):
    """Compare a frozen earlier policy and the recorded prospective choice against the same candidate pool."""
    metadata = json.loads((RESULTS / f'dispatch_refinement_{raw["batch"]}_metadata.json').read_text())
    policy = Path(__file__).with_name(f'dispatch_refinement_policy_{revision}.py')
    relative = str(policy.relative_to(RESULTS.parents[2]))
    if hashlib.sha256(policy.read_bytes()).hexdigest() != metadata['source_sha256'][relative]:
        raise AssertionError(f'{revision} must match the policy archived with the prospective measurements.')
    features = {row['case_id']: row for row in records if row['event'] == 'features'}
    declarations = {case['id']: case for case in cases}
    for row in raw['cases']:
        if row['case_id'] not in features:
            continue
        case = declarations[row['case_id']]
        selected, _ = select_index(case, features[row['case_id']])
        times, fastest = row['seconds'], row['fastest']
        row[revision] = selected
        row[f'{revision}_in_candidates'] = selected in case['variants']
        row[f'{revision}_ratio'] = times[selected] / times[fastest] if selected in times else None
        row[f'{revision}_growth_capped'] = selected in row['cap_seconds']
        row[f'{revision}_ratio_lower_bound'] = (
            row['cap_seconds'][selected] / times[fastest] if fastest and row[f'{revision}_growth_capped'] else None
        )
        row[f'selected_over_{revision}'] = (
            times[row['selected']] / times[selected] if row['selected'] in times and selected in times else None
        )
    measured = [row for row in raw['cases'] if revision in row]
    raw[f'{revision}_comparison'] = dict(
        regret=previous.regret_statistics(
            [row[f'{revision}_ratio'] for row in measured if row[f'{revision}_ratio'] is not None]
        ),
        selected_over_reference=previous.regret_statistics(
            [row[f'selected_over_{revision}'] for row in measured if row[f'selected_over_{revision}'] is not None]
        ),
        selected_growth_capped=sum(row[f'{revision}_growth_capped'] for row in measured),
        selected_not_in_candidates=[row['case_id'] for row in measured if not row[f'{revision}_in_candidates']],
        capped_lower_bounds={
            row['case_id']: row[f'{revision}_ratio_lower_bound'] for row in measured if row[f'{revision}_growth_capped']
        },
    )

    raw[f'{revision}_comparison'][f'selected_over_{revision}'] = raw[f'{revision}_comparison'].pop(
        'selected_over_reference'
    )


def summarize(batch):
    raw = previous.summarize(batch)
    cases = json.loads((RESULTS / f'dispatch_refinement_{batch}_cases.json').read_text())
    records = previous.read(RESULTS / f'dispatch_refinement_{batch}.jsonl')
    if batch in ORIGINS:
        available = {
            row['case_id']
            for source in ORIGINS[batch]
            for row in previous.read(RESULTS / source)
            if row['event'] == 'prepared'
        }
        eligible = [case for case in cases if case.get('origin_case_id') in available]
        raw['origin_identity_audit'] = previous.check_origins(
            eligible, records, ORIGINS[batch], allow_missing_growth=True
        ) | {
            'unavailable_input_origins': sorted(
                {case['origin_case_id'] for case in cases if 'origin_case_id' in case} - available
            )
        }
    prospective = batch in ('safeguards_validation', 'safeguards_r4')
    if prospective:
        compare_policy(raw, cases, records, 'r2', r2_selection)
        if batch == 'safeguards_r4':
            compare_policy(raw, cases, records, 'r3', r3_selection)
    else:
        raw['evaluation'] = 'candidate comparison; not prospective dispatcher validation'
        for case in raw['cases']:
            case['dispatch_evaluation'] = False
        # Keep only candidate evidence; the old selectors' presence in a comparison is not validation.
        keep = (
            'batch',
            'evaluation',
            'planned_cases',
            'planned_attempts',
            'statuses',
            'completed_growths',
            'checked_identities',
            'source_archive_audit',
            'origin_identity_audit',
            'median_features_seconds',
            'median_first_call_seconds',
            'first_call_medians',
            'median_exact_population_seconds',
            'peak_rss_gib',
            'cases',
        )
        raw = {key: raw[key] for key in keep}
    pairs = []
    for case in raw['cases']:
        for variant, seconds in case['seconds'].items():
            ordinary = variant.removesuffix('_box')
            if ordinary != variant and ordinary in case['seconds']:
                pairs.append(
                    dict(
                        case_id=case['case_id'],
                        ordinary=ordinary,
                        boxed=variant,
                        ordinary_seconds=case['seconds'][ordinary],
                        boxed_seconds=seconds,
                        boxed_over_ordinary=seconds / case['seconds'][ordinary],
                    )
                )
    raw['box_pairs'] = pairs
    raw['box_pair_ratios'] = previous.regret_statistics([row['boxed_over_ordinary'] for row in pairs])
    raw['migrations'] = [
        dict(case_id=row['case_id'], variant=row['variant'], **row['migration'])
        for row in records
        if row['event'] == 'growth' and 'migration' in row
    ]
    return raw


def audit_across_batches(batches):
    """Join repeated workloads by their prepared bytes and growth settings, even when case IDs differ."""
    outputs, origins = {}, {}
    variants = defaultdict(set)
    growths = cross_batch_matches = 0
    parameters = ('a', 'q', 'cd', 'g', 'fcp', 'pd', 'nra', 'shape')
    for batch in batches:
        cases = {
            case['id']: case for case in json.loads((RESULTS / f'dispatch_refinement_{batch}_cases.json').read_text())
        }
        prepared = {}
        for row in previous.read(RESULTS / f'dispatch_refinement_{batch}.jsonl'):
            if row['event'] == 'prepared':
                settings = json.dumps({key: cases[row['case_id']][key] for key in parameters}, sort_keys=True)
                prepared[row['case_id']] = (
                    settings,
                    row['colors_sha256'],
                    row['starts_sha256'],
                    row['initial_rng_sha256'],
                )
            elif row['event'] == 'growth':
                key = prepared[row['case_id']]
                value = row['paint_sha256'], row['rng_sha256']
                if key in outputs:
                    if outputs[key] != value:
                        raise AssertionError(
                            f'Cross-batch output mismatch: {origins[key]} and {batch}/{row["case_id"]}'
                        )
                    cross_batch_matches += origins[key][0] != batch
                else:
                    outputs[key] = value
                    origins[key] = batch, row['case_id']
                variants[key].add(row['variant'])
                growths += 1
    return dict(
        completed_growths=growths,
        prepared_workloads=len(outputs),
        cross_batch_matches=cross_batch_matches,
        single_backend_workloads=[origins[key] for key, values in variants.items() if len(values) < 2],
        mismatches=[],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batches', nargs='+')
    args = parser.parse_args()
    summaries = [summarize(batch) for batch in args.batches]
    (RESULTS / 'dispatch_safeguards_summary.json').write_text(
        json.dumps(
            dict(
                as_of=datetime.now(UTC).isoformat(),
                cross_batch_identity_audit=audit_across_batches(args.batches),
                batches=summaries,
            ),
            indent=2,
        )
        + '\n'
    )
    destination = RESULTS.parent / 'dispatch_safeguards_timing_tables.md'
    previous.write_tables(summaries, destination)
    destination.write_text(
        destination.read_text().replace('# Dispatch refinement timing tables', '# Dispatch safeguards timing tables', 1)
    )
    for summary in summaries:
        print(
            json.dumps(
                {key: value for key, value in summary.items() if key not in ('cases', 'box_pairs', 'migrations')}
            )
        )


if __name__ == '__main__':
    main()
