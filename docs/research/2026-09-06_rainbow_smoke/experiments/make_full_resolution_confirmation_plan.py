"""Confirm new full-size corner outliers without increasing the priority timeout budget."""

import hashlib
import json
from pathlib import Path

from run_full_resolution import completed_records

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parents[2]


def main():
    results = PROJECT / 'results'
    base = results / 'full_resolution_stress_plan.json'
    destination = results / 'full_resolution_confirmation_plan.json'
    if destination.exists():
        raise FileExistsError('Preserve the existing confirmation plan; use a fresh name for another revision.')
    plan = json.loads(base.read_text())
    records = completed_records(results / 'full_resolution_4096/runs.jsonl')
    jobs, evidence = [], []
    for case_id, octree, grid, deferred_case in (
        ('a1_mn_q0_corner7_toward', 'octree128', 'grid64', 'a1_mn_q0_corners_rankings_toward_binary'),
        ('a1_mn_q1_corner1_away', 'octree256', 'grid128', 'a1_mn_q1_corners_nearest_away_binary'),
    ):
        observations = [record for record in records if record['job']['case_id'] == case_id]
        assert len(observations) == 3
        for record in observations:
            variant = record['job']['variant']
            evidence.append(
                dict(
                    case_id=case_id,
                    variant=variant,
                    timestamp=record['timestamp'],
                    status=record['status'],
                    seconds=record['growth']['seconds'] if record['growth'] else None,
                    raw=record['raw'],
                )
            )
            if variant in (octree, 'tight'):
                assert record['status'] == 'completed'
                for repeat in (1, 2) if variant == octree else (1,):
                    jobs.append(
                        dict(
                            record['job'],
                            id=f'{case_id}__{variant}__r{repeat}',
                            repeat=repeat,
                            phase='stress_confirmation',
                            growth_limit_seconds=900,
                            selection_reason='Confirm a new full-size corner outlier; three octree observations and two tight-tree observations',
                        )
                    )
            else:
                assert variant == grid and record['status'] == 'growth_timeout'
                jobs.append(
                    dict(
                        record['job'],
                        id=f'{case_id}__{variant}__r1',
                        repeat=1,
                        phase='stress_extended',
                        growth_limit_seconds=1800,
                        selection_reason='Extend the grid timeout on a newly discovered difficult corner order',
                    )
                )
        deferred = next(job for job in plan['jobs'] if job['id'] == f'{deferred_case}__{grid}__r1')
        assert deferred['phase'] == 'stress_extended'
        deferred.update(
            phase='probe',
            selection_reason='Deferred behind the new corner outlier; attempt only if time remains after diversity',
        )
    # New corner follow-ups run before the remaining four originally prioritized extended cases.
    plan['jobs'] = jobs + plan['jobs']
    assert len(plan['jobs']) == len({job['id'] for job in plan['jobs']})
    assert sum(job['phase'] == 'stress_extended' for job in plan['jobs']) == 6
    plan['phase_order'].insert(plan['phase_order'].index('stress_extended'), 'stress_confirmation')
    source = Path(__file__).resolve()
    plan['source_sha256'][str(source.relative_to(ROOT))] = hashlib.sha256(source.read_bytes()).hexdigest()
    plan.update(
        resumes_plan=base.name,
        confirmation_selection=dict(
            basis='The stress cohort found new absolute-time outliers for coordinate minima: RGB toward white and Oklab away from RGB corner 1.',
            evidence=evidence,
            additional_runs='Six completed-outlier confirmations and two replacements for the prioritized extended grid attempts.',
            timeout_budget='Six priority 30-minute follow-ups remain; two previous core grid follow-ups move behind broader diversity.',
            deadline='Unchanged: September 8, 2026 at 23:22:45 UTC.',
        ),
    )
    destination.write_text(json.dumps(plan, indent=2) + '\n')
    print(json.dumps(dict(plan=str(destination), jobs=len(plan['jobs']), confirmations=6, priority_extended=6)))


if __name__ == '__main__':
    main()
