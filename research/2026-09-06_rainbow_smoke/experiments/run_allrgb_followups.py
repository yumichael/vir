"""Declare targeted allrgb follow-ups; run only after the initial serial pipeline completes."""

import argparse
import hashlib
import json
import random
import tarfile
import time
from datetime import UTC, datetime

from run_runtime_adversaries import RESULTS, write_json


def declare():
    import allrgb_unchanged_updates as candidate

    development = json.loads((RESULTS / 'allrgb_strategy_development_cases.json').read_text())
    selected = [
        c
        for c in development
        if c['a'] == 1
        and (
            (c['nra'] in ('mn', 'mx') and c['family'].startswith(('shuffle_', 'corners_', 'chroma_')))
            or c['family'] == 'hue_a'
        )
    ]
    updates = []
    for c in selected:
        variants = ['incumbent', 'skip_incumbent']
        if c['family'].startswith('corners_'):
            variants += [f'adaptive{256 if c["q"] else 128}_32', f'skip_adaptive{256 if c["q"] else 128}_32']
        updates.append(
            c | dict(id=c['id'].replace('_development_', '_updates_'), cohort='updates', variants=variants, cap=240)
        )
    fallbacks = []
    for c in selected:
        if not c['family'].startswith(('corners_', 'hue_a')):
            continue
        fallbacks.append(
            c
            | dict(
                id=c['id'].replace('_development_', '_fallbacks_'),
                cohort='fallbacks',
                variants=['incumbent', 'rebuild', 'tight', 'adaptive64_32', 'adaptive128_32']
                if c['q']
                else ['incumbent', 'rebuild', 'tight', 'adaptive64_32', 'adaptive256_32'],
                cap=240,
            )
        )
    # Different readers, both spaces, all measured reducers, and eight-neighbor growth retain independent outputs.
    pilot = []
    for number, c in enumerate(c for c in selected if c['family'].startswith('corners_') or c['family'] == 'hue_a'):
        direct = 'tight' if number % 2 else 'adaptive8_32'
        variants = [
            direct,
            f'skip_{direct}',
            'grid8_box',
            'skip_grid8_box',
            'image_guard8_to8_p0_f16',
            'skip_image_guard8_to8_p0_f16',
        ]
        pilot.append(
            c
            | dict(
                id=c['id'].replace('_development_', '_updates_pilot_'),
                cohort='updates_pilot',
                shape=[16, 32],
                g='e' if number % 2 else 'f',
                cj=0 if number % 2 else 1e-9,
                variants=variants,
                cap=30,
            )
        )
    rng = random.Random(2026092201)
    batches = dict(updates_pilot=pilot, updates=updates, fallbacks=fallbacks)
    paths = []
    for name, cases in batches.items():
        rng.shuffle(cases)
        for c in cases:
            rng.shuffle(c['variants'])
        path = RESULTS / f'allrgb_strategy_{name}_cases.json'
        write_json(path, cases)
        paths.append(path)
    root = candidate.study.previous.ROOT
    sources = candidate.hashes()
    declaration = dict(
        timestamp=datetime.now(UTC).isoformat(),
        proposal='Test omission of unchanged representative remove/set pairs, with identical representative arithmetic and RNG calls.',
        motivation='Early full-size corner maxima confirm grid-tail failures. The original growth loop removes and reinserts even identical representatives.',
        hypothesis='Omitting redundant updates can lower maintenance costs, particularly for coordinate minima and maxima, without extra stored coordinates.',
        fallback_question='Compare existing rebuilt and tight KD trees and alternative adaptive sizes before proposing a different migration target.',
        status='Exploratory development; validation inputs remain untouched.',
        source_sha256=sources,
        manifest_sha256={str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        attempts={name: sum(len(c['variants']) for c in cases) for name, cases in batches.items()},
    )
    write_json(RESULTS / 'allrgb_strategy_followups_declaration.json', declaration)
    with tarfile.open(RESULTS / 'allrgb_strategy_followups_declaration.tar.gz', 'x:gz') as archive:
        for name in sorted(sources):
            archive.add(root / name, arcname=name)
        for path in paths:
            archive.add(path, arcname=str(path.relative_to(root)))
    print(json.dumps(dict(event='allrgb_followups_declared', attempts=declaration['attempts'])), flush=True)


def run(deadline):
    import runtime_adversaries_validation as runner

    initial = RESULTS / 'allrgb_strategy_carryover.jsonl'
    if not initial.exists() or not any(
        json.loads(line)['event'] == 'queue_completed' for line in initial.read_text().splitlines()
    ):
        raise RuntimeError('The initial allrgb pipeline must finish before starting this controller.')
    runner.DEADLINE = deadline
    for batch in ('updates_pilot', 'updates', 'fallbacks'):
        if time.time() >= deadline:
            break
        runner.run_batch('allrgb_unchanged_updates.py', f'allrgb_strategy_{batch}', pilot=batch == 'updates_pilot')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--declare', action='store_true')
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--deadline', type=float)
    args = parser.parse_args()
    if args.declare:
        declare()
    if args.run:
        if args.deadline is None:
            parser.error('--run requires an explicit numerical cutoff timestamp')
        run(args.deadline)
