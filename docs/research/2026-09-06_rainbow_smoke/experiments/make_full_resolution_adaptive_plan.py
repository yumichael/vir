"""Carry competitive full-size indexes into the remaining diversity and sensitivity comparisons."""

import hashlib
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parents[2]


def candidates(case, phase):
    if case['a'] == 0:
        if case['q'] == 0:
            return ['grid64', 'grid128', 'lattice'] + (['octree64'] if phase == 'diversity' else [])
        return ['grid128', 'grid256', 'octree128']
    if case['a'] == 1:
        return ['octree128', 'grid64', 'tight'] if case['q'] == 0 else ['octree256', 'grid128', 'tight']
    return ['lattice', 'grid256', 'balanced'] if case['q'] == 0 else ['grid256', 'grid512', 'balanced']


def main():
    results = PROJECT / 'results'
    base = results / 'full_resolution_resume_plan.json'
    plan = json.loads(base.read_text())
    cases = {case['id']: case for case in json.loads(base.with_name(plan['cases_file']).read_text())}
    jobs, seen = [], set()
    for original in plan['jobs']:
        if original['phase'] not in ('diversity', 'connectivity', 'seed'):
            jobs.append(original)
            continue
        key = original['phase'], original['case_id']
        if key in seen:
            continue
        seen.add(key)
        case = cases[original['case_id']]
        for variant in candidates(case, original['phase']):
            random_contents = case['order']['id'] == 'shuffle' or case['order'].get('shuffle_within', False)
            limit = 180 if case['a'] == 1 and variant.startswith('grid') and not random_contents else 900
            jobs.append(dict(original, id=f'{case["id"]}__{variant}__r0', variant=variant, growth_limit_seconds=limit))
    plan.update(
        jobs=jobs,
        resumes_plan=base.name,
        adaptation={
            'basis': 'All 330 calibration/core jobs finished before this change; selected repeats are preserved.',
            'a0_rgb': 'Compare Grid64, Grid128, lattice, and Octree64 in the diversity cohort.',
            'a0_oklab': 'Compare Grid128, Grid256, and Octree128 in the diversity cohort.',
            'a0_tree_comparisons': 'Full tree comparisons remain in the 48 core configurations; diversity focuses on competitive indexes.',
            'a1': 'Use Octree128/Grid64 in RGB and Octree256/Grid128 in Oklab, retaining tight-tree comparisons.',
            'a2': 'Preserve the existing lattice/grid/balanced-tree comparisons.',
            'sensitivity': 'Carry the corresponding competitive candidates into eight-neighbor and extra-seed controls.',
            'deadline': 'Unchanged: September 8, 2026 at 23:22:45 UTC.',
        },
    )
    plan['source_sha256'][str(Path(__file__).relative_to(ROOT))] = hashlib.sha256(
        Path(__file__).read_bytes()
    ).hexdigest()
    destination = results / 'full_resolution_adaptive_plan.json'
    if destination.exists():
        raise FileExistsError('Preserve the existing adaptive plan; use a fresh name for another revision.')
    destination.write_text(json.dumps(plan, indent=2) + '\n')
    print(json.dumps(dict(plan=str(destination), initial_jobs=len(jobs), cases=len(cases))))


if __name__ == '__main__':
    main()
