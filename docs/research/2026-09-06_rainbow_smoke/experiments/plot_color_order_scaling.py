"""Plot measured grid-resolution scaling for three contrasting color-index workloads."""

import json
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from summarize_color_orders import load_runs

PROJECT = Path(__file__).resolve().parents[1]


def main():
    _, small = load_runs(PROJECT / 'results/hue_screen_512.jsonl')
    _, large = load_runs(PROJECT / 'results/hue_large_measurements.json')
    maps = [{r['case']['id']: r for r in rows} for rows in (small, large)]
    cases = [
        ('a0_a_q0_shuffle', 'a=0, RGB, shuffled', 'lattice', 'RGB lattice'),
        ('a1_a_q0_oklab_hue', 'a=1, RGB means, Oklab hue', 'tight', 'Tight tree'),
        ('a2_a_q1_corners_rankings_toward_binary', 'a=2, Oklab, corner rankings', 'balanced', 'Balanced tree'),
    ]
    extra = {}
    for line in (PROJECT / 'results/hue_bounded_2m.jsonl').read_text().splitlines():
        event = json.loads(line)
        if event['event'] == 'bounded_growth' and event['variant'].startswith('grid'):
            extra[(event['case_id'].split('__')[0], event['variant'])] = event['seconds']
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.1), layout='constrained')
    for ax, (case_id, title, reference, reference_label) in zip(axes, cases, strict=True):
        for i, (mapping, color, label) in enumerate(
            zip(maps, ('#3578af', '#d25a35'), ('512 by 512', '1024 by 2048'), strict=True)
        ):
            points = []
            for side in (16, 32, 64, 128, 256):
                variant = f'grid{side}'
                value = mapping[case_id]['timings'].get(variant)
                seconds = value['median'] if value else extra.get((case_id, variant)) if i else None
                if seconds is not None:
                    points.append((side, seconds))
            ax.plot([p[0] for p in points], [p[1] for p in points], 'o-', color=color, label=label, linewidth=1.8)
        ax.axhline(
            maps[1][case_id]['timings'][reference]['median'],
            color='#68796c',
            linestyle='--',
            label=f'{reference_label}, large',
        )
        if case_id.startswith('a1'):
            ax.axhline(
                maps[1][case_id]['timings']['octree64']['median'],
                color='#7e64a6',
                linestyle=':',
                label='Octree64, large',
            )
        ax.set_xscale('log', base=2)
        ax.set_yscale('log')
        ax.set_xticks([16, 32, 64, 128, 256], labels=['16', '32', '64', '128', '256'])
        ax.set_title(title, fontsize=11, pad=10)
        ax.set_xlabel('Buckets per axis')
        ax.set_ylabel('Construction + growth (seconds)')
        ax.grid(axis='y', alpha=0.18)
        ax.legend(fontsize=8, frameon=False)
        ax.spines[['top', 'right']].set_visible(False)
    fig.savefig(PROJECT / 'results/hue_grid_scaling.png', dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    main()
