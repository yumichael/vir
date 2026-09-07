"""Render complete comparison tables from audited raw measurements."""

import argparse
from collections import defaultdict
from pathlib import Path

from summarize_color_orders import configuration, load_runs

PROJECT = Path(__file__).resolve().parents[1]
CORE = [
    'baseline',
    'tight',
    'balanced',
    'lattice',
    'grid16',
    'grid32',
    'grid64',
    'grid128',
    'grid256',
    'octree64',
    'heap64',
]
SWEEP = ['octree32', 'octree64', 'octree128', 'octree256', 'heap32', 'heap64', 'heap128', 'heap256']


def label(order):
    kind = order['kind']
    if kind == 'legacy':
        return order['id'].replace('_', ' ')
    if kind == 'hue_bands':
        shuffle = (
            'both shuffled'
            if order['shuffle_within'] and order['shuffle_bands']
            else 'contents shuffled'
            if order['shuffle_within']
            else 'bands shuffled'
            if order['shuffle_bands']
            else 'ordered'
        )
        return (
            f'{order["space"]} B{order["bands"]} {order["partition"]} '
            f'{order["direction"]} {order["schedule"]}; {shuffle}'
        )
    return order['id'].replace('_', ' ')


def table(rows, variants, *, mark_single=False):
    variants = [v for v in variants if any(v in row['timings'] for row in rows)]
    output = ['| Order | ' + ' | '.join(variants) + ' |', '| --- | ' + ' | '.join('---:' for _ in variants) + ' |']
    for row in rows:
        fields = []
        best = min(value['median'] for name, value in row['timings'].items() if name in variants)
        for name in variants:
            value = row['timings'].get(name)
            number = f'{value["median"]:.3f}' if value else '—'
            if value and mark_single and value['repeats'] == 1:
                number += '\N{DAGGER}'
            if value and value['median'] == best:
                number = f'**{number}**'
            fields.append(number)
        output.append('| ' + label(row['case']['order']) + ' | ' + ' | '.join(fields) + ' |')
    return output


def group_title(row):
    case = row['case']
    title = f'a={case["a"]}, q={case["q"]}'
    if case['a'] == 1:
        title += f', nra={case["nra"]}'
    return title


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('inputs', nargs='+', type=Path)
    args = parser.parse_args()
    output = [
        '# Hue-band and octree timing tables',
        '',
        'Part of the [hue-band and octree study](hue_bands_and_octrees.md). All values are seconds for '
        'construction plus complete growth after JIT warmup. Bold identifies the fastest displayed candidate '
        'in that row; a dash means unmeasured or ineligible. Different tables can contain different candidates. '
        'These are deliberately chosen workloads, not estimates of user-order frequencies.',
        '',
    ]
    for path in args.inputs:
        _, rows = load_runs(path)
        shape = rows[0]['case']['shape']
        repeats = sorted({v['repeats'] for row in rows for v in row['timings'].values()})
        link = path.resolve().relative_to(PROJECT).as_posix()
        output += [
            f'## {shape[0]}\N{MULTIPLICATION SIGN}{shape[1]}',
            '',
            f'[Raw records]({link}). Repetitions per candidate: {", ".join(map(str, repeats))}. '
            'Values are medians; with one repetition they are individual observations. '
            'When counts differ, a dagger marks a single observation. '
            'Named aliases remain visible here; aggregate analyses merge identical inputs.',
            '',
        ]
        groups = defaultdict(list)
        for row in rows:
            groups[configuration(row['case'])].append(row)
        for group in groups.values():
            output += [
                f'### {shape[0]}\N{MULTIPLICATION SIGN}{shape[1]}: {group_title(group[0])}',
                '',
                *table(group, CORE, mark_single=len(repeats) > 1),
                '',
            ]
        sweep = [row for row in rows if any(v in row['timings'] for v in ('octree32', 'octree128', 'octree256'))]
        if sweep:
            output += [
                f'### Octree resolution and traversal at {shape[0]}\N{MULTIPLICATION SIGN}{shape[1]}',
                '',
                'The following compares only the octree family. It does not identify the overall winner.',
                '',
            ]
            grouped = defaultdict(list)
            for row in sweep:
                grouped[configuration(row['case'])].append(row)
            for group in grouped.values():
                output += [
                    f'#### Octrees at {shape[0]}\N{MULTIPLICATION SIGN}{shape[1]}: {group_title(group[0])}',
                    '',
                    *table(group, SWEEP, mark_single=len(repeats) > 1),
                    '',
                ]
    args.output.write_text('\n'.join(output))


if __name__ == '__main__':
    main()
