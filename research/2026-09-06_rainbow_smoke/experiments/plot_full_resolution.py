"""Plot completed full-size timings and identify censored comparisons without inventing runtimes."""

import json
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter

PROJECT = Path(__file__).resolve().parents[1]
PANELS = (
    (
        'a0_a_q0_shuffle',
        'a=0 · RGB · shuffle',
        ('grid64', 'grid128', 'grid256', 'lattice', 'baseline', 'tight', 'balanced'),
    ),
    (
        'a0_a_q0_corners_rankings_toward_binary',
        'a=0 · RGB · interleaved corner rankings',
        ('grid64', 'grid128', 'grid256', 'lattice', 'baseline', 'tight', 'balanced'),
    ),
    ('a1_a_q0_oklab_hue', 'a=1 · RGB means · Oklab hue order', ('grid64', 'octree128', 'tight')),
    (
        'a1_mn_q0_corner7_toward',
        'a=1 · RGB minima · toward white',
        ('grid64', 'octree128', 'octree256', 'lattice', 'tight'),
    ),
    ('a1_mn_q1_corner1_away', 'a=1 · Oklab minima · away from blue', ('grid128', 'octree256', 'heap256', 'tight')),
    ('a2_a_q1_shuffle', 'a=2 · Oklab · shuffle', ('grid128', 'grid256', 'grid512', 'octree64', 'balanced')),
)


def color(variant):
    if variant.startswith('grid'):
        return '#227aab'
    if variant == 'lattice':
        return '#258164'
    if variant.startswith(('octree', 'heap')):
        return '#7e5ca5'
    return '#6e7379'


def main():
    summary = json.loads((PROJECT / 'results/full_resolution_summary.json').read_text())
    rows = {(row['case']['id'], row['variant']): row for row in summary['rows']}
    fig, axes = plt.subplots(2, 3, figsize=(16, 9))
    fig.subplots_adjust(left=0.075, right=0.98, bottom=0.115, top=0.86, wspace=0.30, hspace=0.48)
    fig.suptitle(
        'Full-size Rainbow Smoke: typical and difficult orders', x=0.075, ha='left', fontsize=19, weight='bold'
    )
    fig.text(
        0.075,
        0.913,
        '4096 x 4096 · all 256³ RGB colors · cd=2 · 25 random starts · four neighbors',
        fontsize=11,
        color='#444444',
    )
    for ax, (case_id, title, variants) in zip(axes.flat, PANELS, strict=True):
        measured = [(name, rows[(case_id, name)]) for name in variants if (case_id, name) in rows]
        ax.set_xscale('log')
        ax.set_xlim(5, 4500)
        ax.set_xticks([10, 30, 100, 300, 1000, 3000])
        ax.xaxis.set_major_formatter(ScalarFormatter())
        for position, (name, row) in enumerate(measured):
            value = row['median_seconds']
            if value is None:
                statuses = {entry['status'] for entry in row['censored']}
                label = (
                    'Deadline; no completed timing'
                    if 'deadline' in statuses
                    else f'Phase timeout: {max(entry["limit"] for entry in row["censored"]):g}s'
                )
                ax.text(
                    0.98,
                    position,
                    label,
                    ha='right',
                    va='center',
                    transform=ax.get_yaxis_transform(),
                    color='#a34425',
                    fontsize=9,
                )
                continue
            ax.barh(position, value, color=color(name), height=0.55, zorder=3)
            if row['observations'] > 1:
                ax.errorbar(
                    value,
                    position,
                    xerr=[[value - row['min_seconds']], [row['max_seconds'] - value]],
                    color='#202020',
                    capsize=3,
                    linewidth=1,
                    zorder=4,
                )
            ax.text(
                value / 1.15 if value > 1000 else max(value, row['max_seconds']) * 1.13,
                position,
                f'{value:.1f}s (n={row["observations"]})',
                va='center',
                ha='right' if value > 1000 else 'left',
                color='white' if value > 1000 else '#202020',
                fontsize=8.5,
            )
        ax.set_yticks(range(len(measured)), labels=[name for name, _ in measured])
        ax.set_ylim(len(measured) - 0.4, -0.7)
        ax.set_title(title, loc='left', fontsize=11, pad=12, weight='bold')
        ax.set_xlabel('Construction + growth, seconds (log scale)', fontsize=9)
        ax.grid(axis='x', alpha=0.16, zorder=0)
        ax.tick_params(axis='both', labelsize=8.5)
        ax.spines[['top', 'right', 'left']].set_visible(False)
    fig.text(
        0.075,
        0.055,
        'Bars: completed-run medians. Whiskers: observed range; n is the number of completed runs.',
        fontsize=10,
    )
    fig.text(
        0.075,
        0.031,
        'Timeout rows have no timing bar. Phase limits also include verification/delivery overhead. Reference-point ordering uses RGB.',
        fontsize=9,
        color='#555555',
    )
    destination = PROJECT / 'results/full_resolution_tradeoffs.png'
    fig.savefig(destination, dpi=175, facecolor='white')
    plt.close(fig)
    print(destination)


if __name__ == '__main__':
    main()
