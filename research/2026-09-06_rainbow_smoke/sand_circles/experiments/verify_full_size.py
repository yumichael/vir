"""Reproduce the two full-size RGB cases and compare with the archived PNGs."""

import argparse
import gc
import json
import time
from pathlib import Path

import numpy as np
from benchmark import RESULTS, emit, inputs, paint_checks, require_matching_paint
from PIL import Image
from rgb_lattice import make_lattice_grow


def archive_cases(archive):
    cases = [json.loads(line) for line in (RESULTS / 'full_size.jsonl').read_text().splitlines()]
    cases = [case for case in cases if case['event'] == 'growth']
    for case in cases:
        path = archive / case['archive_file']
        with Image.open(path) as image:
            if image.mode != 'RGB' or image.size != (case['side'], case['side']):
                raise ValueError(f'Expected an RGB image with the recorded dimensions: {path}')
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--archive',
        type=Path,
        required=True,
        help='Directory containing the two PNGs listed in results/full_size.jsonl.',
    )
    args = parser.parse_args()
    archive = args.archive.expanduser().resolve()
    cases = archive_cases(archive)
    grow = make_lattice_grow(map_reset=False)
    warm, _ = inputs(8, '~')
    grow(**warm)
    del warm
    for recorded in cases:
        side, order, start = recorded['side'], recorded['order'], recorded['start']
        filename = recorded['archive_file']
        emit(dict(event='starting', side=side, order=order, start=start))
        case, prep = inputs(side, order, start=start)
        started = time.perf_counter()
        paint, counts, frontier = grow(**case)
        elapsed = time.perf_counter() - started
        emit(dict(event='growth_finished', side=side, order=order, seconds=elapsed, prep_seconds=prep))
        image = np.rint(case['colors'][paint].reshape(side, side, 3) * 255).astype(np.uint8)
        with Image.open(archive / filename) as archived:
            reference = np.asarray(archived.convert('RGB'))
        differing = int(np.count_nonzero(np.any(image != reference, axis=2)))
        checks = paint_checks(paint)
        checks.pop('same_paint')
        checks['archive_equal'] = differing == 0
        emit(
            dict(
                event='growth',
                side=side,
                order=order,
                start=start,
                variant='lattice_no_map_reset',
                seconds=elapsed,
                prep_seconds=prep,
                **checks,
                color_probe_stats=dict(
                    zip(
                        ['offsets', 'fallback_queries', 'fallback_points'],
                        map(int, counts),
                        strict=True,
                    )
                ),
                archive_file=filename,
                differing_pixels=differing,
            )
        )
        require_matching_paint(checks)
        del case, paint, counts, frontier, image, reference
        gc.collect()


if __name__ == '__main__':
    main()
