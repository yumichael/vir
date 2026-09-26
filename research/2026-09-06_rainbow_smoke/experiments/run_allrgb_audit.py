"""Declare the allrgb coverage audit and run serial, capped cohorts in the existing harness."""

import argparse
import copy
import hashlib
import json
import os
import random
import tarfile
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import allrgb_audit as worker
import run_selection_tail_followup as telemetry
from run_allrgb_strategy import corners, hue
from run_runtime_adversaries import DEFAULTS, RESULTS, write_json
from summarize_selection_tail_followup import manifest_matches_snapshot

PREFIX = 'allrgb_audit'
CUTOFF = datetime(2026, 9, 26, 7, 15, tzinfo=ZoneInfo('America/Los_Angeles')).timestamp()
REPORT_DEADLINE = datetime(2026, 9, 26, 7, 50, tzinfo=ZoneInfo('America/Los_Angeles')).timestamp()
REPRESENTATIVES = ('a', 'mn', 'mx', 'md', 'mr', 'x')


def orders(reserved=False):
    return [
        dict(kind='legacy', o='~'),
        dict(kind='legacy', o='ok_h~'),
        dict(kind='legacy', o='ok_c~'),
        hue(47 if reserved else 37, shuffled=True, phase=0.319 if reserved else 0.173),
        hue(60 if reserved else 40, blocks=True, shuffled=True, space='hsv', phase=0.413),
        corners(reverse=reserved),
        dict(kind='reference', point=[0, 0, 1] if reserved else [1, 0, 0], direction='toward'),
        dict(kind='reference', point=[1, 1, 1], direction='away' if reserved else 'toward'),
        dict(kind='spiral', turns=11 if reserved else 7),
        dict(kind='radial_modulo', point=[0.31, 0.67, 0.17], period=0.043 if reserved else 0.089),
    ]


def case(name, *, a, q, number, **extra):
    return (
        copy.deepcopy(DEFAULTS)
        | dict(
            id=f'{PREFIX}_{name}',
            a=a,
            q=q,
            x=19231,
            shape=[1024, 2048],
            cap=90,
            order=copy.deepcopy(orders()[number % len(orders())]),
        )
        | extra
    )


def metric_screen():
    result = []
    for metric in (1, 'inf'):
        for space in (0, 1):
            for algorithm, representative in [(0, 'a'), *[(1, nra) for nra in REPRESENTATIVES]]:
                number = len(result)
                result.append(
                    case(
                        f'metric{metric}_a{algorithm}_{representative}_q{space}',
                        a=algorithm,
                        q=space,
                        number=number,
                        cd=metric,
                        nra=representative,
                        g='e' if number % 4 == 3 else 'f',
                        cj=0 if number % 5 == 4 else 1e-9,
                        variants=['selected', 'audit_guard128_hierarchy', 'audit_guard128_tight', 'grid128_box'],
                    )
                )
    for metric in (1.5, 3):
        for space in (0, 1):
            for algorithm, representative in ((0, 'a'), (1, 'a'), (1, 'mn')):
                result.append(
                    case(
                        f'metric{metric}_a{algorithm}_{representative}_q{space}',
                        a=algorithm,
                        q=space,
                        number=len(result),
                        cd=metric,
                        nra=representative,
                        variants=['selected', 'tight'] if algorithm == 0 else ['selected', 'rebuild'],
                    )
                )
    return result


def euclidean_screen():
    result = []
    for space in (0, 1):
        for graph in ('f', 'e'):
            for choice in ('inf', 0, '-inf'):
                result.append(
                    case(
                        f'euclid_a0_q{space}_g{graph}_fcp{choice}',
                        a=0,
                        q=space,
                        number=len(result),
                        g=graph,
                        fcp=choice,
                        cj=0 if len(result) % 3 == 0 else 1e-9,
                    )
                )
            for representative in REPRESENTATIVES:
                result.append(
                    case(
                        f'euclid_a1_{representative}_q{space}_g{graph}',
                        a=1,
                        q=space,
                        number=len(result),
                        g=graph,
                        nra=representative,
                        cj=0 if len(result) % 3 == 0 else 1e-9,
                    )
                )
    for row in result:
        row['variants'] = [
            'selected',
            f'template4_grid{256 if row["q"] else 128}_box_o128',
            f'adaptive{256 if row["q"] else 128}_32',
        ]
    return result


def canvas_screen():
    result = []
    for space in (0, 1):
        for metric in (1, 2, 'inf'):
            for spatial in (1, 2, 'inf'):
                number = len(result)
                result.append(
                    case(
                        f'canvas_q{space}_cd{metric}_pd{spatial}',
                        a=2,
                        q=space,
                        number=number,
                        cd=metric,
                        pd=spatial,
                        g='e' if number % 3 == 2 else 'f',
                        cj=0 if number % 4 == 3 else 1e-9,
                        variants=['selected', 'canvas_hybrid8', 'canvas_hybrid_scan128', 'canvas_aabb_int'],
                    )
                )
    for space in (0, 1):
        for metric in (1, 2, 'inf', 3):
            result.append(
                case(
                    f'color_a2_q{space}_cd{metric}',
                    a=2,
                    q=space,
                    number=len(result),
                    cd=metric,
                    variants=['selected', 'grid128_box', 'grid512_box', 'spread_tie']
                    if metric != 3
                    else ['selected', 'tight'],
                )
            )
    return result


def carryover_screen():
    result = []
    for number, graph in enumerate(('k', 'c', 't', 'k32', 'k41', 'k43', 'k52', 'k54')):
        for algorithm in (0, 1, 2):
            space = (number + algorithm) % 2
            variants = (
                ['selected', f'adaptive{256 if space else 128}_32']
                if algorithm != 2
                else ['selected', 'canvas_aabb_int']
            )
            result.append(
                case(
                    f'graph_{graph}_a{algorithm}_q{space}',
                    a=algorithm,
                    q=space,
                    number=len(result),
                    g=graph,
                    nra='mn' if number % 2 else 'mx',
                    variants=variants,
                )
            )
    for metric in (1.5, 3):
        for space in (0, 1):
            result.append(
                case(
                    f'pixel_lp{metric}_q{space}',
                    a=2,
                    q=space,
                    number=len(result),
                    pd=metric,
                    variants=['selected', 'tight'],
                )
            )
    for layout in ('ring', 'two_rings', 'diagonal', 'four_islands'):
        for algorithm in (0, 1, 2):
            space = algorithm % 2
            result.append(
                case(
                    f'layout_{layout}_a{algorithm}',
                    a=algorithm,
                    q=space,
                    number=len(result),
                    layout=layout,
                    nra='mn',
                    variants=['selected', f'adaptive{256 if space else 128}_32']
                    if algorithm != 2
                    else ['selected', 'canvas_hybrid_scan128'],
                )
            )
    return result


def reserved_inputs():
    result = []
    for metric in (1, 2, 'inf'):
        for space in (0, 1):
            for algorithm, representative in [(0, 'a'), *[(1, nra) for nra in REPRESENTATIVES], (2, 'a')]:
                number = len(result)
                result.append(
                    case(
                        f'reserved_cd{metric}_a{algorithm}_{representative}_q{space}',
                        a=algorithm,
                        q=space,
                        number=number,
                        cd=metric,
                        nra=representative,
                        shape=[4096, 4096],
                        x=28463,
                        g='e' if number % 4 == 1 else 'f',
                        cj=0 if number % 4 == 2 else 1e-9,
                        order=copy.deepcopy(orders(True)[number % len(orders(True))]),
                        variants=[],
                        cap=600,
                    )
                )
    return result


def metric_adaptive_screen():
    rows = json.loads((RESULTS / f'{PREFIX}_metrics_cases.json').read_text())
    result = []
    for original in rows:
        if original['cd'] not in (1, 'inf'):
            continue
        row = copy.deepcopy(original)
        row.update(
            id=original['id'].replace(f'{PREFIX}_', f'{PREFIX}_adaptive_', 1),
            origin_case_id=original['id'],
            variants=[
                'audit_guard128_tight',
                'audit_guard128_adaptive',
                f'audit_guard{256 if row["q"] else 64}_adaptive',
                f'audit_adaptive{256 if row["q"] else 128}',
            ],
        )
        result.append(row)
    for metric in (1, 'inf'):
        for number, order in enumerate((orders()[0], orders()[1], orders()[3], orders()[5])):
            result.append(
                case(
                    f'additive_metric{metric}_order{number}',
                    a=2,
                    q=1,
                    number=number,
                    cd=metric,
                    cj=0 if number % 2 else 1e-9,
                    order=copy.deepcopy(order),
                    variants=['selected', 'grid512_box', 'audit_spreadguard128', 'audit_spreadguard512'],
                )
            )
    return result


def metric_full_screen():
    """Confirm consequential metric gaps at full size before using reserved inputs."""
    result = []
    for metric in (1, 'inf'):
        for number in (0, 3):
            result.append(
                case(
                    f'metric_full_cd{metric}_a0_q0_order{number}',
                    a=0,
                    q=0,
                    number=number,
                    cd=metric,
                    variants=[
                        'audit_guard64_adaptive',
                        'audit_guard128_adaptive',
                        'audit_guard128_tight',
                        'grid128_box',
                    ],
                )
            )
        result.append(
            case(
                f'metric_full_cd{metric}_a0_q1',
                a=0,
                q=1,
                number=3,
                cd=metric,
                variants=['selected', 'audit_guard128_adaptive', 'audit_guard256_adaptive', 'audit_guard128_tight'],
            )
        )
        for space, representative, number in (
            (0, 'mx' if metric == 1 else 'x', 3 if metric == 1 else 0),
            (1, 'md' if metric == 1 else 'mx', 1),
            (1, 'mn', 6),
        ):
            result.append(
                case(
                    f'metric_full_cd{metric}_a1_{representative}_q{space}',
                    a=1,
                    q=space,
                    number=number,
                    cd=metric,
                    nra=representative,
                    variants=[
                        'selected',
                        f'audit_guard{128 if space else 64}_adaptive',
                        f'audit_guard{256 if space else 128}_adaptive',
                        'audit_guard128_tight',
                    ],
                )
            )
        for jitter in (0, 1e-9):
            result.append(
                case(
                    f'metric_full_cd{metric}_a2_q1_j{jitter}',
                    a=2,
                    q=1,
                    number=3,
                    cd=metric,
                    cj=jitter,
                    variants=['selected', 'grid512_box', 'audit_spreadguard128', 'audit_spreadguard512'],
                )
            )
    for row in result:
        row.update(shape=[4096, 4096], cap=360, cohort='targeted_full_development')
    random.Random(92653).shuffle(result)
    return result


def lp_full_screen():
    return [
        case(
            f'lp_full_a0_q{space}_cd{metric}',
            a=0,
            q=space,
            number=3 if (space == 1) == (metric == 1.5) else 0,
            cd=metric,
            shape=[4096, 4096],
            cap=240,
            variants=['selected', 'tight', 'rebuild'],
            cohort='general_lp_full_development',
        )
        for metric in (1.5, 3)
        for space in (0, 1)
    ]


def linf_fallback_screen():
    rows = [
        case(
            f'linf_fallback_{representative}_{part}',
            a=1,
            q=1,
            number=2 * number + part,
            nra=representative,
            cd='inf',
            x=66173,
            g='e' if part else 'f',
        )
        for number, representative in enumerate(REPRESENTATIVES)
        for part in range(2)
    ]
    for representative, order in (
        ('mx', hue(53, shuffled=True, phase=0.271)),
        ('a', dict(kind='reference', point=[1, 0, 0], direction='toward')),
    ):
        rows.append(
            case(
                f'linf_fallback_{representative}_full',
                a=1,
                q=1,
                number=0,
                nra=representative,
                cd='inf',
                x=66173,
                order=order,
                shape=[4096, 4096],
                repeats=2,
                cap=240,
            )
        )
    for row in rows:
        row.update(
            variants=['audit_guard128_adaptive', 'audit_guard128_tight'],
            cohort='linf_fallback_development',
        )
    return rows


def pixel_l3_full_screen():
    rows = json.loads((RESULTS / f'{PREFIX}_carryover_warm512_cases.json').read_text())
    return [
        row
        | dict(
            id=f'{PREFIX}_pixel_l3_full_q{row["q"]}',
            origin_case_id=row['id'],
            shape=[4096, 4096],
            cap=240,
            repeats=2,
            variants=['selected', 'canvas_l3_scan32', 'canvas_l3_tree'],
            cohort='pixel_l3_full_development',
        )
        for row in rows
        if row['a'] == 2 and row['pd'] == 3
    ]


def selected_integration():
    result = []
    for metric in (1, 2, 'inf'):
        for spatial in (1.5, 3):
            result.append(
                case(
                    f'integration_a2_q1_cd{metric}_pd{spatial}',
                    a=2,
                    q=1,
                    number=len(result),
                    cd=metric,
                    pd=spatial,
                    cj=0,
                )
            )
    for metric in (1, 'inf'):
        result.append(case(f'integration_a2_q0_cd{metric}_pd3', a=2, q=0, number=3, cd=metric, pd=3))
    for algorithm, space, metric, graph in (
        (0, 1, 1.5, 'k52'),
        (1, 0, 3, 'k54'),
        (0, 0, 1, 'k52'),
        (1, 1, 'inf', 'k54'),
    ):
        result.append(
            case(
                f'integration_a{algorithm}_q{space}_cd{metric}_{graph}',
                a=algorithm,
                q=space,
                number=3,
                cd=metric,
                g=graph,
                nra='mx',
                fcp=0 if algorithm == 0 else 'inf',
            )
        )
    for row in result:
        row.update(shape=[64, 64], cap=60, variants=['audit_selected', 'selected'])
    return result


def selected_attack_replay():
    rows = json.loads((RESULTS / f'{PREFIX}_attacks_cases.json').read_text())
    return [
        row
        | dict(
            id=row['id'].replace('_attack_', '_selected_attack_', 1),
            origin_case_id=row['id'],
            variants=['audit_selected'],
            proposal_variant='audit_selected',
            policy_variants={'allrgb_audit': 'audit_selected'},
            cohort='development_attack_replay',
        )
        for row in rows
    ]


def final_confirmations():
    """Repeat the four >20% ordinary validation gaps and promote two canvas attacks."""
    rows = json.loads((RESULTS / f'{PREFIX}_validation_cases.json').read_text())
    alternatives = {
        f'{PREFIX}_reserved_cd2_a0_a_q0': 'template4_grid128_box_o128',
        f'{PREFIX}_reserved_cd1_a1_mx_q0': 'audit_guard64_tight',
        f'{PREFIX}_reserved_cd2_a1_mn_q1': 'template4_grid256_box_o128',
        f'{PREFIX}_reserved_cdinf_a0_a_q0': 'audit_guard128_adaptive',
    }
    result = [
        row
        | dict(
            id=row['id'].replace('_reserved_', '_confirmation_', 1),
            origin_case_id=row['id'],
            variants=['audit_selected', alternatives[row['id']]],
            repeats=2,
            cohort='targeted_validation_confirmation',
        )
        for row in rows
        if row['id'] in alternatives
    ]
    if len(result) != len(alternatives):
        raise RuntimeError('A confirmation input is missing from the reserved manifest.')
    attacks = json.loads((RESULTS / f'{PREFIX}_attacks_cases.json').read_text())
    for row in attacks:
        if row['id'] in (
            f'{PREFIX}_attack_checkerboard_a2_q0_cd2',
            f'{PREFIX}_attack_shell_zipper_a2_q0_cdinf',
        ):
            result.append(
                row
                | dict(
                    id=row['id'].replace('_attack_', '_canvas_attack_full_', 1),
                    origin_case_id=row['id'],
                    shape=[4096, 4096],
                    variants=['audit_selected', 'canvas_hybrid_scan128', 'audit_canvas_tree'],
                    cap=300,
                    repeats=2,
                    cohort='canvas_attack_full_development',
                )
            )
    if len(result) != 6:
        raise RuntimeError('A canvas attack input is missing.')
    return result


def wild_reserved_inputs():
    specifications = [
        (0, 0, 1, 'a', dict(kind='hollow', core_fraction=0.47, center=[0.61, 0.29, 0.43])),
        (
            0,
            0,
            'inf',
            'a',
            dict(kind='late', fraction=0.91, tail=dict(kind='digital', bits=8, gray=True, axes=[1, 0, 2])),
        ),
        (0, 1, 1, 'a', dict(kind='projection', direction=[-11, 7, 19], period=0.0073)),
        (0, 1, 'inf', 'a', dict(kind='checkerboard', side=61)),
        (1, 0, 1, 'mn', dict(kind='shell_zipper', block=131071, center=[0.61, 0.29, 0.43])),
        (1, 1, 'inf', 'mx', dict(kind='hollow', core_fraction=0.11, center=[0.17, 0.63, 0.71])),
        (2, 1, 1, 'a', dict(kind='digital', bits=8, gray=True, reverse_bits=True, axes=[2, 1, 0])),
        (
            2,
            1,
            'inf',
            'a',
            dict(kind='late', fraction=0.0037, tail=dict(kind='projection', direction=[-5, 17, 9], period=0.029)),
        ),
    ]
    return [
        case(
            f'wild_reserved_{number}_a{algorithm}_q{space}_cd{metric}',
            a=algorithm,
            q=space,
            number=number,
            cd=metric,
            nra=representative,
            x=54371,
            cj=0 if number in (2, 4) else 1e-9,
            g='e' if number in (3, 5) else 'f',
            shape=[4096, 4096],
            cap=360,
            order=dict(kind='legacy', o=''),
            prepared_fixture=dict(order=fixture),
            variants=[],
        )
        for number, (algorithm, space, metric, representative, fixture) in enumerate(specifications)
    ]


def reserve_wild():
    path = RESULTS / f'{PREFIX}_wild_reserved_inputs_cases.json'
    if path.exists():
        raise RuntimeError('The wild input reservation already exists.')
    rows = wild_reserved_inputs()
    write_json(path, rows)
    write_json(
        RESULTS / f'{PREFIX}_wild_reserved_inputs_declaration.json',
        dict(
            timestamp=datetime.now(UTC).isoformat(),
            inputs=len(rows),
            manifest_sha256={
                str(path.relative_to(worker.previous.ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            },
            purpose='Reserve new full-size permutations before the development attacks run. Freeze the final policy and pools before measuring them.',
        ),
    )


def selected_validation(reservation='reserved_inputs'):
    """Preserve reserved input parameters while adding a prospectively fixed comparison pool."""
    from allrgb_audit_selected import select_index

    path = RESULTS / f'{PREFIX}_{reservation}_cases.json'
    declaration = json.loads((RESULTS / f'{PREFIX}_{reservation}_declaration.json').read_text())
    expected = declaration['manifest_sha256'][str(path.relative_to(worker.previous.ROOT))]
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise RuntimeError('The reserved input declaration changed.')
    rows = json.loads(path.read_text())
    for row in rows:
        if row['variants']:
            raise RuntimeError('Reserved inputs already contain candidate choices.')
        space, metric = row['q'], float(row['cd'])
        if row['a'] in (0, 1):
            if metric == 2:
                alternatives = [
                    f'template4_grid{256 if space else 128}_box_o128',
                    f'adaptive{256 if space else 128}_32',
                ]
            else:
                coarse = 128 if space else 64
                opposite = 'adaptive' if select_index(row).endswith('_tight') else 'tight'
                alternatives = [
                    f'audit_guard{coarse}_{opposite}',
                    f'audit_guard{256 if space else 128}_adaptive',
                ]
        elif space == 0:
            alternatives = ['grid128_box']
        else:
            alternatives = ['grid512_box']
        if row['a'] == 2:
            alternatives.append('audit_canvas_tree')
        row.update(
            variants=['audit_selected', *alternatives],
            proposal_variant='audit_selected',
            policy_variants={'allrgb_audit': 'audit_selected'},
            cohort='reserved_validation' if reservation == 'reserved_inputs' else 'wild_reserved_validation',
        )
    random.Random(92689).shuffle(rows)
    return rows


def freeze(stage, rows, *, worker_name='allrgb_audit'):
    module = __import__(worker_name)
    paths = []
    for name, values in (
        (stage, rows),
        (stage + '_pilot', [row | dict(shape=[16, 32], cap=45, repeats=1) for row in rows]),
    ):
        path = RESULTS / f'{PREFIX}_{name}_cases.json'
        write_json(path, values)
        paths.append(path)
    declaration = dict(
        timestamp=datetime.now(UTC).isoformat(),
        numerical_cutoff=CUTOFF,
        report_deadline=REPORT_DEADLINE,
        stage=stage,
        worker=worker_name,
        inputs=len(rows),
        attempts=sum(len(row['variants']) * row.get('repeats', 1) for row in rows),
        source_sha256=module.hashes(),
        manifest_sha256={
            str(path.relative_to(worker.previous.ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths
        },
    )
    path = RESULTS / f'{PREFIX}_{stage}_declaration.json'
    write_json(path, declaration)
    with tarfile.open(path.with_suffix('.tar.gz'), 'x:gz') as archive:
        for name in declaration['source_sha256']:
            archive.add(worker.previous.ROOT / name, arcname=name)
        for member in [*paths, path, Path(__file__)]:
            archive.add(member, arcname=str(member.relative_to(worker.previous.ROOT)))
    return declaration


def check_candidate(worker_name, check_file, event_name):
    import fcntl
    import subprocess

    candidate = __import__(worker_name)

    with (RESULTS / 'palette_dispatch_runtime/run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for task, flags in (('test', []), ('test-jit', ['--jit'])):
            command = [
                'uv',
                'run',
                '--no-sync',
                'poe',
                task,
                str(Path(__file__).parents[1] / 'checks' / check_file),
                '-q',
                *flags,
            ]
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=300,
                env=os.environ | dict(NUMBA_BOUNDSCHECK='1'),
            )
            event = dict(
                timestamp=datetime.now(UTC).isoformat(),
                event=event_name,
                mode=task,
                returncode=result.returncode,
                output=result.stdout + result.stderr,
                source_sha256=candidate.hashes(),
            )
            with (RESULTS / f'{PREFIX}_control.jsonl').open('a') as output:
                output.write(json.dumps(event) + '\n')
            print(result.stdout + result.stderr, flush=True)
            result.check_returncode()


def declare():
    reserved = RESULTS / f'{PREFIX}_reserved_inputs_cases.json'
    write_json(reserved, reserved_inputs())
    write_json(
        RESULTS / f'{PREFIX}_reserved_inputs_declaration.json',
        dict(
            timestamp=datetime.now(UTC).isoformat(),
            inputs=len(reserved_inputs()),
            manifest_sha256={
                str(reserved.relative_to(worker.previous.ROOT)): hashlib.sha256(reserved.read_bytes()).hexdigest()
            },
            purpose='Reserve new full-size input parameters before development. Freeze policy and comparison pools before measuring these inputs.',
        ),
    )
    stages = dict(
        metrics=metric_screen(), euclidean=euclidean_screen(), canvas=canvas_screen(), carryover=carryover_screen()
    )
    for number, (name, rows) in enumerate(stages.items()):
        random.Random(92601 + number).shuffle(rows)
        for row in rows:
            row['cohort'] = name
        print(json.dumps(freeze(name, rows) | dict(source_sha256='recorded', manifest_sha256='recorded')), flush=True)


def run(stages):
    import runtime_adversaries_validation as runner

    runner.DEADLINE = CUTOFF
    telemetry.NUMERICAL_CUTOFF = CUTOFF
    state = RESULTS / f'palette_dispatch_runtime/{PREFIX}_state.json'
    stop = threading.Event()
    observer = threading.Thread(
        target=telemetry.observe_load, args=(stop, RESULTS / f'{PREFIX}_host_load.jsonl'), daemon=True
    )
    observer.start()
    try:
        for stage in stages:
            declaration_path = RESULTS / f'{PREFIX}_{stage}_declaration.json'
            declaration = json.loads(declaration_path.read_text())
            module = __import__(declaration['worker'])
            if module.hashes() != declaration['source_sha256']:
                raise RuntimeError('Measured sources changed.')
            for name, digest in declaration['manifest_sha256'].items():
                if not manifest_matches_snapshot(
                    worker.previous.ROOT / name, digest, declaration_path.with_suffix('.tar.gz')
                ):
                    raise RuntimeError(f'Declared cases changed: {name}')
            for name, pilot in ((stage + '_pilot', True), (stage, False)):
                if time.time() >= CUTOFF:
                    return
                state.write_text(
                    json.dumps(dict(stage=name, timestamp=datetime.now(UTC).isoformat(), pid=os.getpid())) + '\n'
                )
                runner.run_batch(declaration['worker'] + '.py', f'{PREFIX}_{name}', pilot=pilot)
    finally:
        stop.set()
        observer.join(timeout=2)
        state.write_text(
            json.dumps(dict(stage='stopped', timestamp=datetime.now(UTC).isoformat(), pid=os.getpid())) + '\n'
        )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--declare', action='store_true')
    parser.add_argument(
        '--metric-adaptive', action='store_true', help='Check and freeze the metric fallback comparison.'
    )
    parser.add_argument('--metric-full', action='store_true', help='Freeze full-size metric development controls.')
    parser.add_argument('--lp-full', action='store_true', help='Freeze full-size general-Lp algorithm-0 controls.')
    parser.add_argument('--linf-fallback', action='store_true', help='Freeze fresh Oklab L-infinity fallback checks.')
    parser.add_argument('--pixel-l3', action='store_true', help='Check and freeze the integer L3 canvas extension.')
    parser.add_argument('--pixel-l3-growth', action='store_true', help='Check and freeze the explicit L3 constructor.')
    parser.add_argument('--reserve-wild', action='store_true', help='Reserve fresh full-size metric attack inputs.')
    parser.add_argument(
        '--selected-validation',
        action='store_true',
        help='After finalizing the rule, check it and freeze integration and reserved comparisons.',
    )
    parser.add_argument('--run', nargs='+')
    parser.add_argument(
        '--confirmations', action='store_true', help='Freeze reversed-repeat selection and canvas controls.'
    )
    parser.add_argument(
        '--numerical-cutoff', type=float, help='Override the original cutoff after an authorized extension.'
    )
    parser.add_argument('--report-deadline', type=float, help='Reporting checkpoint associated with the extension.')
    args = parser.parse_args()
    if args.numerical_cutoff is not None:
        CUTOFF = args.numerical_cutoff
        REPORT_DEADLINE = args.report_deadline if args.report_deadline is not None else CUTOFF + 2100
        with (RESULTS / f'{PREFIX}_control.jsonl').open('a') as output:
            output.write(
                json.dumps(
                    dict(
                        timestamp=datetime.now(UTC).isoformat(),
                        event='authorized_extension',
                        numerical_cutoff=CUTOFF,
                        report_deadline=REPORT_DEADLINE,
                    )
                )
                + '\n'
            )
    for name in (
        'OMP_NUM_THREADS',
        'OPENBLAS_NUM_THREADS',
        'MKL_NUM_THREADS',
        'VECLIB_MAXIMUM_THREADS',
        'NUMBA_NUM_THREADS',
    ):
        os.environ[name] = '1'
    if args.declare:
        declare()
    if args.metric_adaptive:
        declaration_path = RESULTS / f'{PREFIX}_metric_adaptive_declaration.json'
        if declaration_path.exists():
            import allrgb_metric_adaptive as candidate

            if candidate.hashes() != json.loads(declaration_path.read_text())['source_sha256']:
                raise RuntimeError('The declared metric-adaptive candidate changed.')
        else:
            check_candidate('allrgb_metric_adaptive', 'test_allrgb_metric_adaptive.py', 'metric_adaptive_checks')
            freeze('metric_adaptive', metric_adaptive_screen(), worker_name='allrgb_metric_adaptive')
    if args.metric_full:
        declaration_path = RESULTS / f'{PREFIX}_metric_full_declaration.json'
        if declaration_path.exists():
            raise RuntimeError('The full-size metric declaration already exists.')
        freeze('metric_full', metric_full_screen(), worker_name='allrgb_metric_adaptive')
    if args.lp_full:
        if (RESULTS / f'{PREFIX}_lp_full_declaration.json').exists():
            raise RuntimeError('The full-size general-Lp declaration already exists.')
        freeze('lp_full', lp_full_screen())
    if args.linf_fallback:
        if (RESULTS / f'{PREFIX}_linf_fallback_declaration.json').exists():
            raise RuntimeError('The L-infinity fallback declaration already exists.')
        freeze('linf_fallback', linf_fallback_screen(), worker_name='allrgb_metric_adaptive')
    if args.pixel_l3:
        if (RESULTS / f'{PREFIX}_pixel_l3_full_declaration.json').exists():
            raise RuntimeError('The L3 pixel declaration already exists.')
        check_candidate('allrgb_pixel_l3', 'test_allrgb_pixel_l3.py', 'pixel_l3_checks')
        freeze('pixel_l3_full', pixel_l3_full_screen(), worker_name='allrgb_pixel_l3')
    if args.pixel_l3_growth:
        if (RESULTS / f'{PREFIX}_pixel_l3_growth_full_declaration.json').exists():
            raise RuntimeError('The L3 growth-constructor declaration already exists.')
        check_candidate('allrgb_pixel_l3_growth', 'test_allrgb_pixel_l3_growth.py', 'pixel_l3_growth_checks')
        rows = [
            row
            | dict(
                id=row['id'].replace('_pixel_l3_full_', '_pixel_l3_growth_full_', 1),
                origin_case_id=row['id'],
            )
            for row in pixel_l3_full_screen()
        ]
        freeze('pixel_l3_growth_full', rows, worker_name='allrgb_pixel_l3_growth')
    if args.reserve_wild:
        reserve_wild()
    if args.selected_validation:
        if any(
            (RESULTS / f'{PREFIX}_{stage}_declaration.json').exists()
            for stage in ('selected_integration', 'selected_attacks', 'validation', 'validation_wild')
        ):
            raise RuntimeError('Selected-path declarations already exist.')
        rows = selected_validation()
        wild = selected_validation('wild_reserved_inputs')
        check_candidate('allrgb_audit_selected', 'test_allrgb_audit_selected.py', 'selected_checks')
        freeze('selected_integration', selected_integration(), worker_name='allrgb_audit_selected')
        freeze('selected_attacks', selected_attack_replay(), worker_name='allrgb_audit_selected')
        freeze('validation', rows, worker_name='allrgb_audit_selected')
        freeze('validation_wild', wild, worker_name='allrgb_audit_selected')
    if args.confirmations:
        if (RESULTS / f'{PREFIX}_confirmations_declaration.json').exists():
            raise RuntimeError('Final confirmations already exist.')
        freeze('confirmations', final_confirmations(), worker_name='allrgb_audit_selected')
    if args.run:
        run(args.run)
