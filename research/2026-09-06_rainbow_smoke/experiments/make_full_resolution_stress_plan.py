"""Prioritize measured outliers, slow-candidate repeats, and longer censored-case follow-ups."""

import hashlib
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from make_full_resolution_adaptive_plan import candidates
from run_full_resolution import completed_records
from summarize_color_orders import configuration, load_runs, unique_inputs

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    results = PROJECT / 'results'
    base = results / 'full_resolution_adaptive_plan.json'
    destination = results / 'full_resolution_stress_plan.json'
    if destination.exists():
        raise FileExistsError('Preserve the existing stress plan; use a fresh name for another revision.')
    plan = json.loads(base.read_text())
    cases = {case['id']: case for case in json.loads(base.with_name(plan['cases_file']).read_text())}
    core = set(plan['core_case_ids'])
    ledger = results / 'full_resolution_4096/runs.jsonl'
    records = completed_records(ledger)
    seen = {record['job']['id'] for record in records}
    by_case = defaultdict(lambda: defaultdict(list))
    for record in records:
        if record['status'] == 'completed' and record['job']['case_id'] in core:
            by_case[record['job']['case_id']][record['job']['variant']].append(record)
    times = {
        key: {
            variant: statistics.median(row['growth']['seconds'] for row in rows) for variant, rows in variants.items()
        }
        for key, variants in by_case.items()
    }

    screen = results / 'hue_screen_512.jsonl'
    _, measurements = load_runs(screen)
    groups = defaultdict(list)
    for row in unique_inputs(measurements):
        if row['case']['id'] in cases:
            groups[configuration(row['case'])].append(row)
    selected, reasons, evidence = {}, defaultdict(list), []
    for group_name, group in sorted(groups.items()):
        noncore = [row for row in group if row['case']['id'] not in core]
        hardest = sorted(noncore, key=lambda row: min(row['seconds'].values()), reverse=True)
        ranks = defaultdict(float)
        for rank, row in enumerate(hardest[:2]):
            key = row['case']['id']
            reasons[key].append('Among the two slowest noncore 512-square workloads even with the fastest index')
            ranks[key] += 100 - rank
        for variant in candidates(group[0]['case'], 'diversity'):
            eligible = [row for row in noncore if variant in row['seconds']]
            if not eligible:
                continue
            worst = max(eligible, key=lambda row: row['seconds'][variant] / min(row['seconds'].values()))
            key = worst['case']['id']
            penalty = worst['seconds'][variant] / min(worst['seconds'].values())
            reasons[key].append(f'Largest noncore 512-square slowdown for {variant}: {penalty:.3f}x')
            ranks[key] += 10 + penalty
        count = 4 if group[0]['case']['a'] == 0 else 3
        selected[group_name] = sorted(ranks, key=lambda key: (-ranks[key], key))[:count]
        for key in selected[group_name]:
            evidence.append(dict(case_id=key, reasons=reasons[key]))

    jobs, queued = [], set()

    def add(case_id, variant, phase, why, *, repeat=0, limit=None):
        case = cases[case_id]
        key = f'{case_id}__{variant}__r{repeat}'
        if key in queued or key in seen:
            return
        queued.add(key)
        random_contents = case['order']['id'] == 'shuffle' or case['order'].get('shuffle_within', False)
        default_limit = 180 if case['a'] == 1 and variant.startswith('grid') and not random_contents else 900
        jobs.append(
            dict(
                id=key,
                case_id=case_id,
                variant=variant,
                repeat=repeat,
                phase=phase,
                growth_limit_seconds=limit or default_limit,
                selection_reason=why,
            )
        )

    # Round-robin the eight configurations so neither a=0 nor a=1 monopolizes the remaining window.
    for rank in range(4):
        for group in selected.values():
            if rank >= len(group):
                continue
            key = group[rank]
            for variant in candidates(cases[key], 'diversity'):
                add(key, variant, 'stress', 'Full comparisons on a selected difficult 512-square order')

    repeated_pairs = set()
    for group in groups.values():
        case = group[0]['case']
        core_group = [key for key in core if configuration(cases[key]) == configuration(case)]
        variants = candidates(case, 'diversity') + (['tight', 'balanced'] if case['a'] == 0 else [])
        for variant in variants:
            eligible = [key for key in core_group if variant in times[key]]
            if not eligible:
                continue
            for metric, key in (
                ('largest absolute time', max(eligible, key=lambda key: times[key][variant])),
                (
                    'largest relative slowdown',
                    max(eligible, key=lambda key: times[key][variant] / min(times[key].values())),
                ),
            ):
                if (key, variant) in repeated_pairs:
                    continue
                repeated_pairs.add((key, variant))
                old = by_case[key][variant]
                evidence.append(
                    dict(case_id=key, variant=variant, reason=f'Full-size {metric}', median_seconds=times[key][variant])
                )
                next_repeat = max(row['job']['repeat'] for row in old) + 1
                for repeat in range(next_repeat, next_repeat + max(0, 3 - len(old))):
                    add(
                        key,
                        variant,
                        'stress_repeat',
                        f'Repeat full-size {metric} for {variant}',
                        repeat=repeat,
                        limit=900,
                    )

    extended = (
        ('a1_a_q0_oklab_hue', 'grid64'),
        ('a1_mn_q1_corners_nearest_away_binary', 'grid128'),
        ('a2_a_q1_shuffle', 'grid128'),
        ('a1_mn_q0_corners_rankings_toward_binary', 'grid64'),
        ('a1_a_q1_oklab_hue', 'grid128'),
        ('a2_a_q1_shuffle', 'octree64'),
    )
    for key, variant in extended:
        previous = [row for row in records if row['job']['case_id'] == key and row['job']['variant'] == variant]
        assert previous and all(row['status'] == 'growth_timeout' for row in previous)
        add(
            key,
            variant,
            'stress_extended',
            'Extend a previous growth timeout to a 30-minute phase limit',
            repeat=1,
            limit=1800,
        )

    # Preserve all original jobs, including their recorded phase for already completed observations.
    for job in plan['jobs']:
        if job['id'] not in queued:
            jobs.append(job)
            queued.add(job['id'])
    assert len(jobs) == len({job['id'] for job in jobs})
    old_runner = str((PROJECT / 'experiments/run_full_resolution.py').relative_to(ROOT))
    previous_runner = plan['source_sha256'][old_runner]
    assert (results / 'full_resolution_runner_sources' / f'{previous_runner}.py').exists()
    for name in ('run_full_resolution.py', 'make_full_resolution_stress_plan.py'):
        path = PROJECT / 'experiments' / name
        plan['source_sha256'][str(path.relative_to(ROOT))] = digest(path)
    plan.update(
        jobs=jobs,
        resumes_plan=base.name,
        phase_order=[
            'calibration',
            'core',
            'repeat',
            'stress',
            'stress_repeat',
            'stress_extended',
            'diversity',
            'probe',
            'seed',
            'connectivity',
        ],
        stress_selection=dict(
            basis='Worst cases receive equal importance to typical and fast cases; do not infer a worst-case guarantee from a sampled cohort.',
            prior_screen=screen.name,
            prior_screen_sha256=digest(screen),
            ledger_cutoff=records[-1]['timestamp'],
            source_ledger_sha256=digest(ledger),
            previous_runner_sha256=previous_runner,
            new_runner_change='Allow an explicit phase order without changing any measured implementation.',
            selected_noncore_cases=evidence,
            full_size_repeats='Bring completed absolute-time and slowdown outliers for competitive indexes, plus a=0 trees, to three observations.',
            extended_timeouts='Six 30-minute follow-ups; three hours of growth at most, subject to the unchanged absolute deadline.',
            deadline='Unchanged: September 8, 2026 at 23:22:45 UTC.',
        ),
    )
    destination.write_text(json.dumps(plan, indent=2) + '\n')
    pending = [job for job in jobs if job['id'] not in seen]
    repeat_estimate = sum(times[job['case_id']][job['variant']] for job in pending if job['phase'] == 'stress_repeat')
    print(
        json.dumps(
            dict(
                plan=str(destination),
                jobs=len(jobs),
                selected_difficult_cases=sum(map(len, selected.values())),
                pending_by_phase=dict(Counter(job['phase'] for job in pending)),
                stress_repeat_estimated_growth_seconds=repeat_estimate,
            )
        )
    )


if __name__ == '__main__':
    main()
