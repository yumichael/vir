"""Freeze R3 and candidate pools before measuring the separately declared prospective inputs."""

import hashlib
import json
import subprocess
import tarfile
from pathlib import Path

from run_dispatch_safeguards import PROJECT, RESULTS, emit
from run_dispatch_safeguards_candidates import checked_pilot, stage


def candidates(case):
    """The comparison pool may use recipe metadata; the dispatcher must not."""
    algorithm, space = case['a'], case['q']
    adaptive = f'adaptive{256 if space else 128}_32'
    fallback = 256 if space else 128
    if case['c'] == 'allrgb':
        shuffle = case['order'] == {'kind': 'legacy', 'o': '~'}
        if algorithm == 2:
            return ['guard512_to256_p512_f16', 'grid512_box', 'grid512', 'grid512_unique_box', adaptive]
        if algorithm == 0 or (space == 0 and shuffle):
            side = (64 if space == 0 else 128) * (1 if shuffle else 2)
            guard = f'guard{side}_to{fallback}_p512_f16'
            return list(
                dict.fromkeys(
                    [guard + ('_plain' if space == 0 else ''), f'grid{side}', f'grid{side}_box', guard, adaptive]
                )
            )
        if space == 0:
            return [adaptive, 'grid64', 'guard64_to128_p512_f16_plain', 'grid128_box', 'guard128_to128_p512_f16']
        return [adaptive, 'grid128_box', 'guard128_to256_p512_f16', 'grid256_box', 'guard256_to256_p512_f16', 'tight']
    if algorithm == 2:
        if case['palette']['kind'] == 'quantized':
            return ['grid256_unique_box', 'grid512_unique_box', adaptive, 'spread_tie', 'grid512', 'grid512_box']
        if case['palette']['kind'] == 'power_volume':
            return ['guard512_to256_p512_f16', 'spread', 'grid512_box', 'grid512', adaptive]
        return [
            'grid512_unique_box',
            'grid256_unique_box',
            f'guard512_to{fallback}_p512_f16',
            'grid512_box',
            'grid512',
            adaptive,
            'spread_tie',
            'spread',
        ]
    if algorithm == 0:
        return ['guard256_to256_p512_f16', 'grid256_box', 'grid256', adaptive, 'spread_tie', 'tight']
    return [adaptive, 'tight', 'grid128_box', 'guard128_to256_p512_f16', 'grid256_box', 'guard256_to256_p512_f16']


def write_manifest(batch, cases):
    path = RESULTS / f'dispatch_refinement_{batch}_cases.json'
    with path.open('x') as output:
        output.write(json.dumps(cases, indent=2) + '\n')
    subprocess.run([str(PROJECT.parents[1] / 'scripts/run-prettier'), '--write', str(path)], check=True)
    return path


def declare():
    inputs = [
        RESULTS / f'dispatch_refinement_safeguards_validation{suffix}_inputs_cases.json' for suffix in ('', '_mixture')
    ]
    cases = [case for path in inputs for case in json.loads(path.read_text())]
    declared = [case | dict(variants=candidates(case)) for case in cases]
    assert [{key: value for key, value in case.items() if key != 'variants'} for case in declared] == cases
    manifest = write_manifest('safeguards_validation', declared)
    training = json.loads((RESULTS / 'dispatch_refinement_safeguards_migration_cases.json').read_text())
    pilots = []
    seen = set()
    for case in training:
        key = case['a'], case['nra']
        if key in seen:
            continue
        seen.add(key)
        pilots.append(
            case
            | dict(
                id='r3_pilot_' + case['id'],
                shape=[8, 8],
                cap=20,
                variants=[
                    'grid8_unique_box' if case['a'] == 2 else 'grid8_box',
                    'guard8_to8_p0_f16',
                    'guard8_to8_p0_f16_plain',
                ],
            )
        )
    pilot = write_manifest('safeguards_validation_pilot', pilots)
    paths = [
        Path(__file__),
        PROJECT / 'experiments/dispatch_refinement_policy_r3.py',
        PROJECT / 'experiments/dispatch_safeguards_validation.py',
        *inputs,
        manifest,
        pilot,
    ]
    destination = RESULTS / 'dispatch_safeguards_r3_declaration.tar.gz'
    with tarfile.open(destination, 'x:gz') as archive:
        for path in paths:
            archive.add(path, arcname=str(path.relative_to(PROJECT.parents[1])))
    emit(
        'r3_declarations_frozen',
        archive=destination.name,
        cases=len(declared),
        attempts=sum(len(case['variants']) for case in declared),
        sha256={
            str(path.relative_to(PROJECT.parents[1])): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths
        },
    )


def main():
    declare()
    checked_pilot('safeguards_validation_pilot', 'dispatch_safeguards_validation.py')
    stage('safeguards_validation', 90, worker='dispatch_safeguards_validation.py')
    emit('r3_validation_pipeline_completed', next_stage='Audit selection, caps, exact identities, and remaining tails.')


if __name__ == '__main__':
    main()
