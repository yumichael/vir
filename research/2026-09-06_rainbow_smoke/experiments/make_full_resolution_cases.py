"""Prioritize full all-RGB confirmations, hue diversity, repeats, and expensive probes."""

import argparse
import json
import random
from pathlib import Path

from compare_color_orders import DEFAULTS, PROJECT, ROOT, digest, hashes
from make_color_order_cases import BAND_COUNTS, configurations, orders
from select_color_order_cases import fixed_orders

CORE_ORDERS = (
    'shuffle',
    'oklab_hue',
    'hsv_b8_population_ascending_interleave_w0_b0',
    'oklab_b8_angle_descending_interleave_w1_b1',
    'corners_nearest_away_binary',
    'corners_rankings_toward_binary',
)


def primary(case):
    a, q = case['a'], case['q']
    if a == 0:
        return ['grid32', 'lattice', 'balanced'] if q == 0 else ['grid128', 'grid256', 'balanced']
    if a == 1:
        return ['octree64', 'grid32', 'tight'] if q == 0 else ['octree128', 'grid128', 'tight']
    return ['lattice', 'grid256', 'balanced'] if q == 0 else ['grid256', 'grid512', 'balanced']


def secondary(case):
    a, q = case['a'], case['q']
    if a == 0:
        return (
            ['baseline', 'tight', 'grid64', 'grid128', 'octree64', 'octree128']
            if q == 0
            else ['baseline', 'tight', 'grid64', 'octree64', 'octree128']
        )
    if a == 1:
        return ['grid64', 'octree32', 'octree128'] if q == 0 else ['grid64', 'octree64', 'octree256']
    return (
        ['grid128', 'octree128', 'octree256']
        if q == 0
        else ['grid128', 'octree64', 'octree128', 'octree256', 'heap256']
    )


def growth_limit(case, variant):
    random_contents = case['order']['id'] == 'shuffle' or case['order'].get('shuffle_within', False)
    return 180 if case['a'] == 1 and variant.startswith('grid') and not random_contents else 900


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix', default='full_resolution')
    args = parser.parse_args()
    result_dir = PROJECT / 'results'
    catalog = {order['id']: order for order in orders()}
    selected = {}

    def add(case, reason):
        key = case['id']
        if key not in selected:
            selected[key] = DEFAULTS | case | dict(shape=[4096, 4096], repeats=1, selection_reasons=[])
            selected[key].pop('variants', None)
        selected[key]['selection_reasons'].append(reason)

    for case in configurations([catalog[name] for name in CORE_ORDERS], (4096, 4096)):
        add(case, 'Full-size anchor across all eight algorithm/representative/colorspace configurations')
    core_ids = list(selected)
    for case in json.loads((result_dir / 'hue_512_cases.json').read_text()):
        add(case, 'Replicate the previous 512-square family and outlier cohort at full size')
    for case in configurations(list(catalog.values()), (4096, 4096)):
        name, a = case['order']['id'], case['a']
        if name in fixed_orders(a) or name in ('oklab_chroma', 'oklab_chroma_down'):
            add(case, 'Prespecified hue/reference coverage and chroma controls')
        spec = case['order']
        if a == 0 and spec['kind'] == 'hue_bands' and spec['schedule'] == 'interleave':
            # Cover every band count and both hue coordinates without repeating the full factorial screen.
            band_position = BAND_COUNTS.index(spec['bands'])
            if (
                spec['partition'] == ('population' if band_position % 2 == 0 else 'angle')
                and spec['direction'] == ('ascending' if band_position % 3 else 'descending')
                and spec['shuffle_bands'] == bool(band_position % 2)
            ):
                add(case, 'Additional a=0 coverage of every band count with sorted and shuffled band contents')

    jobs, seen = [], set()

    def job(case, variant, phase, *, repeat=0, limit=None):
        key = f'{case["id"]}__{variant}__r{repeat}'
        if key in seen:
            return
        seen.add(key)
        jobs.append(
            dict(
                id=key,
                case_id=case['id'],
                variant=variant,
                repeat=repeat,
                phase=phase,
                growth_limit_seconds=limit or growth_limit(case, variant),
            )
        )

    rng = random.Random(762301)
    core = [selected[key] for key in core_ids]
    # First obtain full-size memory and timing observations for every algorithm configuration.
    for case in core:
        if case['order']['id'] == 'shuffle':
            for variant in primary(case):
                job(case, variant, 'calibration')
    for rank in range(3):
        order = core.copy()
        rng.shuffle(order)
        for case in order:
            job(case, primary(case)[rank], 'core')
    # Run the depth/resolution alternatives before deciding which candidates deserve repeats.
    for rank in range(6):
        order = core.copy()
        rng.shuffle(order)
        for case in order:
            variants = secondary(case)
            if rank < len(variants):
                job(case, variants[rank], 'core')

    diversity = [case for key, case in selected.items() if key not in core_ids]
    rng.shuffle(diversity)
    # a=0 gets the first pass, followed by the other workloads. Candidates remain within one serial queue.
    diversity.sort(key=lambda case: 0 if case['a'] == 0 else 1)
    for case in diversity:
        for variant in primary(case):
            job(case, variant, 'diversity')

    # These establish full-size lower bounds if flat-grid fallbacks become prohibitively slow.
    for case in core:
        if case['order']['id'] not in ('shuffle', 'oklab_hue', 'corners_rankings_toward_binary'):
            continue
        probes = ['heap64']
        if case['a'] == 0:
            probes += ['grid256'] if case['q'] == 0 else ['grid32']
        elif case['a'] == 1:
            probes += (
                ['baseline', 'grid16', 'grid128', 'grid256'] if case['q'] == 0 else ['baseline', 'grid32', 'grid256']
            )
            if case['q'] == 0 and case['nra'] == 'mn':
                probes += ['lattice']
        else:
            probes += ['grid32', 'grid64']
        for variant in probes:
            job(case, variant, 'probe', limit=300)

    for seed in (1, 2):
        for case in core:
            if case['order']['id'] not in ('shuffle', 'oklab_b8_angle_descending_interleave_w1_b1'):
                continue
            extra = dict(case, id=f'{case["id"]}__seed{seed}', x=seed, selection_reasons=['Additional random starts'])
            selected[extra['id']] = extra
            for variant in primary(extra):
                job(extra, variant, 'seed')

    for case in core:
        if case['order']['id'] not in ('shuffle', 'oklab_b8_angle_descending_interleave_w1_b1'):
            continue
        if case['a'] == 1 and case['nra'] != 'mn':
            continue
        extra = dict(case, id=f'{case["id"]}__eight', g='e', selection_reasons=['Limited eight-neighbor controls'])
        selected[extra['id']] = extra
        for variant in primary(extra):
            job(extra, variant, 'connectivity')

    sources = hashes()
    for name in ('full_resolution_worker.py', 'make_full_resolution_cases.py', 'run_full_resolution.py'):
        path = Path(__file__).with_name(name)
        sources[str(path.relative_to(ROOT))] = digest(path.read_bytes())
    cases_path = result_dir / f'{args.prefix}_cases.json'
    cases_path.write_text(json.dumps(list(selected.values()), indent=2) + '\n')
    plan = dict(
        cases_file=cases_path.name,
        source_sha256=sources,
        shape=[4096, 4096],
        starts_count=25,
        memory_limit_gib=16,
        setup_limit_seconds=900,
        core_case_ids=core_ids,
        repeat_policy=dict(observations=3, candidates=2, maximum_slowdown=2.0),
        jobs=jobs,
    )
    plan_path = result_dir / f'{args.prefix}_plan.json'
    plan_path.write_text(json.dumps(plan, indent=2) + '\n')
    print(json.dumps(dict(cases=len(selected), core_cases=len(core_ids), jobs=len(jobs), plan=str(plan_path))))


if __name__ == '__main__':
    main()
