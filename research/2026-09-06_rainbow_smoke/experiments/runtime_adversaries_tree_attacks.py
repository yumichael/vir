"""Challenge plain-tree admission with exact repetition concealed from deterministic feature samples."""

import argparse
import copy
import hashlib
import tarfile
from datetime import UTC, datetime
from pathlib import Path

import runtime_adversaries_r6_schedule as schedule
from run_runtime_adversaries import DEFAULTS, PROJECT, RESULTS, write_json


def declare():
    cases = []
    for name, geometry in (
        ('constant', dict(kind='clump', width=0.0)),
        ('eight_colors', dict(kind='quantized', levels=2)),
    ):
        for shape in ([512, 512], [4096, 4096]):
            cases.append(
                copy.deepcopy(DEFAULTS)
                | dict(
                    id=f'tree_decoy_{name}_{shape[0]}',
                    a=2,
                    q=1,
                    c='custom',
                    cj=0,
                    x=743,
                    shape=shape,
                    palette=dict(kind='uniform'),
                    order=dict(kind='legacy', o=''),
                    prepared_fixture=dict(
                        geometry=geometry,
                        decoy=dict(kind='uniform'),
                        decoy_prefixes=True,
                    ),
                    variants=['r4', 'spread_tie', 'grid256_unique_box'],
                    cap=30 if shape[0] == 512 else 180,
                    cohort='additional_development',
                )
            )
    manifest = RESULTS / 'runtime_adversaries_tree_attacks_cases.json'
    write_json(manifest, cases)
    root = PROJECT.parents[1]
    files = (Path(__file__), manifest)
    write_json(
        RESULTS / 'runtime_adversaries_tree_attacks_declaration.json',
        dict(
            timestamp=datetime.now(UTC).isoformat(),
            purpose='Test false distinctness from deterministic samples; do not revise R5/R6 from these inputs.',
            files_sha256={str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        ),
    )
    with tarfile.open(RESULTS / 'runtime_adversaries_tree_attacks_declaration.tar.gz', 'x:gz') as archive:
        for path in files:
            archive.add(path, arcname=str(path.relative_to(root)))


def pipeline():
    original = schedule.run_batch

    def run_batch(worker, batch, *, pilot=False):
        original(worker, batch, pilot=pilot)
        if batch == 'runtime_adversaries_r6_pilot':
            original('runtime_adversaries_r6.py', 'runtime_adversaries_tree_attacks')

    schedule.run_batch = run_batch
    schedule.pipeline()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--declare', action='store_true')
    parser.add_argument('--pipeline', action='store_true')
    args = parser.parse_args()
    if args.declare:
        declare()
    if args.pipeline:
        pipeline()
