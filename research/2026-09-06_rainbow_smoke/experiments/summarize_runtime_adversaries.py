"""Audit this research round using only recorded events and the predeclared policy mapping.

This uses the standard library and can run alongside a numerical worker. The JSON output is derived data;
ledgers, declarations, and source archives remain authoritative. Incomplete final ledger lines are reported.
"""

import argparse
import ast
import hashlib
import json
import re
import tarfile
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from statistics import median

from runtime_adversaries_policy_r7 import measured_variant

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parents[1]
RESULTS = PROJECT / 'results'
PREFIXES = ('runtime_adversaries', 'lattice_runtime', 'compacting_migration')
SUPERSEDED = {
    'runtime_adversaries_r5_pilot',
    'runtime_adversaries_r5_validation',
    'runtime_adversaries_validation_inputs',
}


def read_events(path):
    if not path.exists():
        return [], False
    lines = path.read_text().splitlines(keepends=True)
    partial = bool(lines and not lines[-1].endswith('\n'))
    return [json.loads(line) for line in (lines[:-1] if partial else lines)], partial


def read_batch(path):
    events, partial = read_events(path)
    attempts, active = [], None
    queue_deadline = None
    for event in events:
        if event['event'] == 'queue_started':
            queue_deadline = event.get('deadline')
        elif event['event'] == 'attempt_started':
            active = dict(start=event, events={}, queue_deadline=queue_deadline)
            attempts.append(active)
        elif active is not None:
            if event['event'] == 'attempt_finished':
                active['finish'] = event
                active = None
            else:
                active['events'][event['event']] = event
    manifest = path.with_name(path.stem + '_cases.json')
    if not manifest.exists():
        digest = next((r['manifest_sha256'] for r in events if r['event'] == 'queue_started'), None)
        manifest = next(
            (p for p in RESULTS.glob('*_cases.json') if hashlib.sha256(p.read_bytes()).hexdigest() == digest),
            manifest,
        )
    cases = json.loads(manifest.read_text()) if manifest.exists() else []
    by_id = {case['id']: case for case in cases}
    for attempt in attempts:
        status = attempt.get('finish', {}).get('status')
        if status not in ('growth_timeout', 'deadline') or 'growth' in attempt['events']:
            continue
        phase = attempt['events'].get('growth_started')
        if status == 'deadline' and phase is None:
            continue
        case = by_id.get(attempt['start']['case_id'], {})
        declared = case.get('cap')
        deadline = attempt['queue_deadline']
        if phase is None or declared is None or deadline is None:
            attempt['growth_censoring'] = dict(kind='unknown_limit')
            continue
        started = datetime.fromisoformat(phase.get('wall_time', phase['timestamp'])).timestamp()
        remaining = max(0.0, deadline - started)
        attempt['growth_censoring'] = dict(
            kind='queue_deadline' if remaining < declared else 'declared_cap',
            declared_seconds=declared,
            effective_seconds=min(declared, remaining),
        )
    expected = {
        (case['id'], variant, repeat)
        for case in cases
        for variant in case['variants']
        for repeat in range(case.get('repeats', 1))
    }
    latest = {(a['start']['case_id'], a['start']['variant'], a['start']['repeat']): a for a in attempts}
    statuses = Counter(a.get('finish', {}).get('status', 'running_or_interrupted') for a in attempts)
    summary = dict(
        ledger=str(path.relative_to(ROOT)),
        manifest=str(manifest.relative_to(ROOT)) if manifest.exists() else None,
        declared_attempts=len(expected),
        raw_attempts=len(attempts),
        raw_statuses=dict(statuses),
        latest_statuses=dict(
            Counter(a.get('finish', {}).get('status', 'running_or_interrupted') for a in latest.values())
        ),
        unstarted=len(expected - latest.keys()),
        retries=len(attempts) - len(latest),
        partial_final_line=partial,
        deadline_shortened_growth_caps=[
            attempt['start'] | attempt['growth_censoring']
            for attempt in latest.values()
            if attempt.get('growth_censoring', {}).get('kind') == 'queue_deadline'
        ],
        peak_rss_gib=max((a.get('finish', {}).get('peak_rss_bytes', 0) for a in attempts), default=0) / 1024**3,
        longest_completed_growth_seconds=max(
            (a['events']['growth']['seconds'] for a in attempts if a.get('finish', {}).get('status') == 'completed'),
            default=None,
        ),
    )
    return cases, latest, attempts, summary


def validation_score(cases, latest):
    rows = []
    for case in cases:
        attempts = {variant: latest.get((case['id'], variant, 0)) for variant in case['variants']}
        features = next((a['events']['features'] for a in attempts.values() if a and 'features' in a['events']), None)
        completed = {
            variant: a['events']['growth']['seconds']
            for variant, a in attempts.items()
            if a and a.get('finish', {}).get('status') == 'completed'
        }
        best = min(completed.values(), default=None)
        mappings = dict(r4='r5' if case['a'] in (0, 1) else 'r4', r5='r5', r6='r6' if case['a'] in (0, 1) else 'r5')
        if features is not None:
            mappings['r7'] = measured_variant(case, features)
        choices = {}
        for policy, variant in mappings.items():
            attempt = attempts.get(variant)
            status = attempt.get('finish', {}).get('status', 'running_or_interrupted') if attempt else 'unstarted'
            seconds = completed.get(variant)
            resolved = (
                attempt['events'].get('resolved_selection', {}).get('resolved_variant', variant) if attempt else None
            )
            choices[policy] = dict(variant=variant, resolved_variant=resolved, status=status, seconds=seconds)
            if seconds is not None and best is not None:
                choices[policy]['regret_among_completed'] = seconds / best
            elif status == 'growth_timeout' and best is not None:
                limit = attempt.get('growth_censoring', {}).get('effective_seconds')
                if limit is not None:
                    choices[policy]['regret_lower_bound'] = limit / best
        rows.append(
            dict(
                case_id=case['id'],
                algorithm=case['a'],
                space=case['q'],
                representative=case['nra'],
                best_completed_seconds=best,
                completed_candidates=len(completed),
                declared_candidates=len(case['variants']),
                candidate_statuses={
                    variant: a.get('finish', {}).get('status', 'running_or_interrupted') if a else 'unstarted'
                    for variant, a in attempts.items()
                },
                policies=choices,
            )
        )
    summaries = {}
    for policy in ('r4', 'r5', 'r6', 'r7'):
        choices = [row['policies'][policy] for row in rows if policy in row['policies']]
        regrets = [choice['regret_among_completed'] for choice in choices if 'regret_among_completed' in choice]
        summaries[policy] = dict(
            statuses=dict(Counter(choice['status'] for choice in choices)),
            selection_not_yet_known=len(rows) - len(choices),
            completed_regret_cases=len(regrets),
            median_completed_regret=median(regrets) if regrets else None,
            maximum_completed_regret=max(regrets, default=None),
        )
    return dict(
        caveat='Ratios use only completed comparisons. Inspect candidate coverage, capped selections, and all-capped cases separately.',
        summaries=summaries,
        cases=rows,
    )


def validation_markdown():
    cases, latest, _, batch = read_batch(RESULTS / 'runtime_adversaries_r6_validation.jsonl')
    score = validation_score(cases, latest)
    lines = [
        '# Adversarial runtime validation tables',
        '',
        'Generated from the frozen 48-input prospective comparison by `summarize_runtime_adversaries.py` '
        'with `--validation-markdown`. Each input has six candidate attempts at 4096x4096 with 24 starts. '
        'Times are complete growth, including index construction; preparation and image encoding are excluded. '
        'A capped time is a lower bound, not a completed render.',
        '',
        f'Attempt outcomes: `{json.dumps(batch["latest_statuses"], sort_keys=True)}`; '
        f'unstarted: {batch["unstarted"]}. Ratios below use completed comparisons only; selected caps remain explicit.',
        '',
        '| Policy | Selected completions | Selected caps | Median completed ratio | Worst completed ratio |',
        '| --- | ---: | ---: | ---: | ---: |',
    ]
    for policy, summary in score['summaries'].items():
        middle, worst = summary['median_completed_regret'], summary['maximum_completed_regret']
        middle = '—' if middle is None else f'{middle:.3f}'
        worst = '—' if worst is None else f'{worst:.3f}'
        lines.append(
            f'| {policy.upper()} | {summary["statuses"].get("completed", 0)} | '
            f'{summary["statuses"].get("growth_timeout", 0)} | {middle} | {worst} |'
        )
    lines += [
        '',
        'Classic R4 and R5 selections share the same measured R5 attempt. Algorithm 2 shares R5 with R6. '
        'R7 uses its predeclared mapping to R6, R5, or `spread_tie`; it does not select the fastest observed time. '
        'The resolved backend identifies aliases. Compilation/warm-up is logged separately and is not total setup '
        'time. Peak RSS covers the entire worker process.',
    ]
    scores = {row['case_id']: row for row in score['cases']}
    for case in sorted(cases, key=lambda case: (case['a'], case['id'])):
        row = scores[case['id']]
        chosen = row['policies'].get('r7', {})
        best = row['best_completed_seconds']
        best_text = 'No candidate completed.' if best is None else f'Fastest completed growth: {best:.3f} seconds.'
        lines += [
            '',
            f'## {case["id"]}',
            '',
            f'`a={case["a"]}`, `q={case["q"]}`, `nra={case["nra"]}`. {best_text} '
            f'R7 uses `{chosen.get("resolved_variant")}`; status: `{chosen.get("status", "unknown")}`.',
            '',
            '| Candidate | Resolved backend | Growth seconds | Compilation/warm-up seconds | Peak RSS GiB |',
            '| --- | --- | ---: | ---: | ---: |',
        ]
        for variant in case['variants']:
            attempt = latest.get((case['id'], variant, 0), {})
            events, finish = attempt.get('events', {}), attempt.get('finish', {})
            status = finish.get('status', 'unstarted' if not attempt else 'running or interrupted')
            resolved = events.get('resolved_selection', {}).get('resolved_variant', variant)
            growth = events.get('growth', {}).get('seconds')
            timing = f'{growth:.3f}' if status == 'completed' else status.replace('_', ' ')
            if status == 'growth_timeout':
                timing = f'>{case["cap"]}'
            compiled = events.get('compiled', {}).get('seconds')
            compiled_text = '—' if compiled is None else f'{compiled:.3f}'
            peak = finish.get('peak_rss_bytes')
            peak_text = '—' if peak is None else f'{peak / 1024**3:.3f}'
            lines.append(f'| `{variant}` | `{resolved}` | {timing} | {compiled_text} | {peak_text} |')
    return '\n'.join(lines) + '\n'


def manifest_formatting_audit():
    path = RESULTS / 'runtime_adversaries_manifest_formatting.json'
    if not path.exists():
        return None
    record = json.loads(path.read_text())
    archive = ROOT / record['archive']
    errors = []
    if hashlib.sha256(archive.read_bytes()).hexdigest() != record['archive_sha256']:
        errors.append('Original-manifest archive hash changed.')
    with tarfile.open(archive) as stream:
        for name, expected in record['files'].items():
            original = stream.extractfile(name).read()
            current = (ROOT / name).read_bytes()
            if (
                hashlib.sha256(original).hexdigest() != expected['original_sha256']
                or hashlib.sha256(current).hexdigest() != expected['formatted_sha256']
                or json.loads(original) != json.loads(current)
            ):
                errors.append(name)
    return dict(files_checked=len(record['files']), errors=errors)


def source_formatting_audit():
    record = json.loads((RESULTS / 'runtime_adversaries_source_formatting.json').read_text())
    verified = {}
    errors = []
    with tarfile.open(ROOT / record['archive']) as stream:
        for name, expected in record['files'].items():
            original = stream.extractfile(name).read()
            current = (ROOT / name).read_bytes()
            if (
                hashlib.sha256(original).hexdigest() == expected['before_sha256']
                and hashlib.sha256(current).hexdigest() == expected['after_sha256']
                and ast.dump(ast.parse(original)) == ast.dump(ast.parse(current))
            ):
                verified[name] = expected['before_sha256']
            else:
                errors.append(name)
    return dict(verified_before_sha256=verified, errors=errors)


def comparison_rows(batches):
    """Combine predeclared companion candidates without choosing a policy from their measured times."""
    rows = {}
    for batch in batches:
        cases, latest, _, _ = read_batch(RESULTS / f'{batch}.jsonl')
        for case in cases:
            row = rows.setdefault(
                case['id'], dict(case_id=case['id'], algorithm=case['a'], space=case['q'], candidates={})
            )
            for variant in case['variants']:
                attempt = latest.get((case['id'], variant, 0), {})
                events, finish = attempt.get('events', {}), attempt.get('finish', {})
                growth = events.get('growth', {})
                row['candidates'][variant] = dict(
                    status=finish.get('status', 'running_or_interrupted' if attempt else 'unstarted'),
                    growth_seconds=growth.get('seconds'),
                    warmup_seconds=events.get('compiled', {}).get('seconds'),
                    resolved_variant=events.get('resolved_selection', {}).get('resolved_variant', variant),
                    migration=growth.get('migration'),
                    peak_rss_gib=finish.get('peak_rss_bytes', 0) / 1024**3 if finish else None,
                    censoring=attempt.get('growth_censoring'),
                )
    for row in rows.values():
        completed = [c['growth_seconds'] for c in row['candidates'].values() if c['status'] == 'completed']
        best = min(completed, default=None)
        row['best_completed_seconds'] = best
        for value in row['candidates'].values():
            if value['status'] == 'completed':
                value['ratio_among_completed'] = value['growth_seconds'] / best
            elif best and value['censoring'] and 'effective_seconds' in value['censoring']:
                value['ratio_lower_bound'] = value['censoring']['effective_seconds'] / best
    return list(rows.values())


def audit():
    batches, signatures, failures = {}, defaultdict(set), []
    signature_counts = defaultdict(int)
    offset_budget_checks, offset_budget_violations = 0, []
    validation = None
    paths = {p for prefix in PREFIXES for p in RESULTS.glob(prefix + '*.jsonl')}
    paths = {p for p in paths if not p.name.endswith('_control.jsonl')}
    paths.update(
        p.with_name(p.stem.removesuffix('_cases') + '.jsonl')
        for prefix in PREFIXES
        for p in RESULTS.glob(prefix + '*_cases.json')
        if p.stem.removesuffix('_cases') not in SUPERSEDED
    )
    for path in sorted(paths):
        cases, latest, attempts, summary = read_batch(path)
        if not attempts and not cases:
            continue
        batches[path.stem] = summary
        for attempt in attempts:
            events = attempt['events']
            if 'prepared' in events and 'growth' in events:
                prepared, growth = events['prepared'], events['growth']
                case = events['case_started']['case']
                key = tuple(prepared[name] for name in ('colors_sha256', 'starts_sha256', 'initial_rng_sha256'))
                key += tuple(str(case.get(name)) for name in ('a', 'q', 'cd', 'pd', 'nra', 'fcp', 'g', 'shape'))
                signatures[key].add((growth['paint_sha256'], growth['rng_sha256']))
                signature_counts[key] += 1
                if not all(growth.get(name) for name in ('complete_unique', 'same_paint', 'same_rng')):
                    failures.append(dict(ledger=path.name, attempt=attempt['start']))
                selected = events.get('resolved_selection', {}).get('resolved_variant', '')
                budget = re.search(r'_p(\d+)_', selected) if selected.startswith('image_offset_') else None
                migration = growth.get('migration')
                if budget is not None and migration is not None:
                    capacity = case['shape'][0] * case['shape'][1]
                    ceiling = int(budget[1]) * capacity + 256
                    offset_budget_checks += 1
                    if migration['grid_offsets'] > ceiling:
                        offset_budget_violations.append(
                            dict(
                                ledger=path.name,
                                attempt=attempt['start'],
                                observed=migration['grid_offsets'],
                                ceiling=ceiling,
                            )
                        )
        if path.stem == 'runtime_adversaries_r6_validation':
            validation = validation_score(cases, latest)
    controls, _ = read_events(RESULTS / 'runtime_adversaries_control.jsonl')
    source_audits = {}
    source_formatting = source_formatting_audit()
    for revision in (
        'r5',
        'r6',
        'r7',
        'tree_fallback',
        'spread_migration',
        'lifted',
        'image_budget',
        'image_budget_rebuild',
        'hierarchy_fallback',
        'protected_kd',
        'random_equal_kd',
    ):
        declaration = json.loads((RESULTS / f'runtime_adversaries_{revision}_declaration.json').read_text())
        source_audits[revision] = {
            name: (
                'missing'
                if not (ROOT / name).exists()
                else 'formatting_only'
                if source_formatting['verified_before_sha256'].get(name) == expected
                else 'changed'
            )
            for name, expected in declaration['source_sha256'].items()
            if not (ROOT / name).exists() or hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected
        }
    repair = json.loads((RESULTS / 'runtime_adversaries_image_budget_preflight_repair.json').read_text())
    repair_changes = {
        name: 'missing' if not (ROOT / name).exists() else 'changed'
        for name, expected in repair['corrected_sha256'].items()
        if not (ROOT / name).exists() or hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected
    }
    tie_repair = json.loads((RESULTS / 'runtime_adversaries_fallback_ties_pilot_repair.json').read_text())
    corrected_manifests = repair['corrected_sha256'] | tie_repair['corrected_sha256']
    resumed_manifests = {}
    for cohort in (
        'image_budget',
        'image_budget_rebuild',
        'crowding',
        'fallback_ties',
        'hierarchy_fallback',
        'protected_kd',
        'random_equal_kd',
    ):
        declaration = json.loads((RESULTS / f'runtime_adversaries_{cohort}_declaration.json').read_text())
        expected_hashes = {
            name: corrected_manifests.get(name, expected) for name, expected in declaration['manifest_sha256'].items()
        }
        resumed_manifests[cohort] = {
            name: 'missing' if not (ROOT / name).exists() else 'changed'
            for name, expected in expected_hashes.items()
            if not (ROOT / name).exists() or hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected
        }
    return dict(
        timestamp=datetime.now(UTC).isoformat(),
        batches=batches,
        validation=validation,
        exactness=dict(
            input_groups=len(signatures),
            groups_with_multiple_growths=sum(count > 1 for count in signature_counts.values()),
            growth_records=sum(signature_counts.values()),
            mismatching_output_groups=sum(len(v) != 1 for v in signatures.values()),
            failed_growth_flags=failures,
        ),
        intentional_interruptions=[r for r in controls if r['event'] == 'intentional_interruption'],
        candidate_source_changes=source_audits,
        source_formatting=source_formatting,
        image_offset_accounting=dict(checked_growths=offset_budget_checks, violations=offset_budget_violations),
        image_budget_preflight_repair_changes=repair_changes,
        resumed_manifest_changes=resumed_manifests,
        manifest_formatting=manifest_formatting_audit(),
        image_budget_development=comparison_rows(
            ('runtime_adversaries_image_budget_development', 'runtime_adversaries_image_budget_rebuild_development')
        ),
        image_budget_validation=comparison_rows(
            ('runtime_adversaries_image_budget_validation', 'runtime_adversaries_image_budget_rebuild_validation')
        ),
        crowding_stress=comparison_rows(('runtime_adversaries_crowding_full',)),
        fallback_tie_stress=comparison_rows(
            ('runtime_adversaries_fallback_ties_full', 'runtime_adversaries_hierarchy_fallback_ties')
        ),
        hierarchy_fallback_validation=comparison_rows(('runtime_adversaries_hierarchy_fallback_validation',)),
        protected_kd_comparisons=comparison_rows(
            (
                'runtime_adversaries_tree_fallback_development',
                'runtime_adversaries_hierarchy_fallback_revisit',
                'runtime_adversaries_fallback_ties_full',
                'runtime_adversaries_hierarchy_fallback_ties',
                'runtime_adversaries_protected_kd_development',
                'runtime_adversaries_random_equal_kd_development',
            )
        ),
        protected_kd_validation=comparison_rows(('runtime_adversaries_protected_kd_validation',)),
        random_equal_kd_validation=comparison_rows(('runtime_adversaries_random_equal_kd_validation',)),
        protected_kd_controls=comparison_rows(
            (
                'runtime_adversaries_hierarchy_fallback_validation',
                'runtime_adversaries_protected_kd_controls',
                'runtime_adversaries_random_equal_kd_controls',
            )
        ),
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--validation-markdown', type=Path)
    args = parser.parse_args()
    text = json.dumps(audit(), indent=2) + '\n'
    if args.output:
        args.output.write_text(text)
    else:
        print(text, end='')
    if args.validation_markdown:
        args.validation_markdown.write_text(validation_markdown())
