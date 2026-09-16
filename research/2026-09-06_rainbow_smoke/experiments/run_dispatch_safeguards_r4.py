"""Freeze the fourth proposal and its previously declared new inputs, then measure serially."""

import hashlib
import json
import tarfile
from pathlib import Path

from run_dispatch_safeguards import PROJECT, RESULTS, emit
from run_dispatch_safeguards_candidates import checked_pilot, stage
from run_dispatch_safeguards_validation import write_manifest


def candidates(case):
    q = case['q']
    fallback = 256 if q else 128
    if case['a'] == 1:
        side = 128 if q else 64
        guard = f'guard{side}_to{fallback}_p512_f16'
        alternative = 'guard256_to256_p512_f16' if q else guard + '_plain'
        return [guard, f'adaptive{fallback}_32', f'grid{side}_box', alternative]
    if case['c'] == 'allrgb':
        return ['guard512_to256_p512_f64', 'grid512_box', 'guard512_to256_p512_f16']
    if case['cohort'] == 'new_near_quantized_parameters':
        return ['spread', f'adaptive{fallback}_32', 'grid512_unique_box']
    return [
        'grid512_unique_box',
        'grid256_unique_box',
        f'guard512_to{fallback}_p512_f16',
        f'guard512_to{fallback}_p512_f64',
    ]


def declare():
    inputs = [RESULTS / f'dispatch_refinement_safeguards_r4{suffix}_inputs_cases.json' for suffix in ('', '_jitter')]
    cases = [case for path in inputs for case in json.loads(path.read_text())]
    declared = [case | dict(variants=candidates(case)) for case in cases]
    assert [{key: value for key, value in case.items() if key != 'variants'} for case in declared] == cases
    manifest = write_manifest('safeguards_r4', declared)
    pilots = json.loads((RESULTS / 'dispatch_refinement_safeguards_guard_followup_pilot_cases.json').read_text())
    for case in pilots:
        case['id'] = 'r4_' + case['id']
    pilot = write_manifest('safeguards_r4_pilot', pilots)
    paths = [
        Path(__file__),
        PROJECT / 'experiments/dispatch_refinement_policy_r4.py',
        PROJECT / 'experiments/dispatch_safeguards_r4.py',
        *inputs,
        manifest,
        pilot,
    ]
    destination = RESULTS / 'dispatch_safeguards_r4_declaration.tar.gz'
    with tarfile.open(destination, 'x:gz') as archive:
        for path in paths:
            archive.add(path, arcname=str(path.relative_to(PROJECT.parents[1])))
    emit(
        'r4_declarations_frozen',
        archive=destination.name,
        cases=len(declared),
        attempts=sum(len(case['variants']) for case in declared),
        sha256={
            str(path.relative_to(PROJECT.parents[1])): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths
        },
    )


def main():
    declare()
    checked_pilot('safeguards_r4_pilot', 'dispatch_safeguards_r4.py')
    stage('safeguards_r4', 120, worker='dispatch_safeguards_r4.py')
    emit('r4_pipeline_completed', next_stage='Audit prospective results and finish the research report.')


if __name__ == '__main__':
    main()
