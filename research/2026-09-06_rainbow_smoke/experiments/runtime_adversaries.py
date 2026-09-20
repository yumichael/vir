"""Measure the frozen R4 choice and comparison candidates on explicit adversarial prepared inputs."""

import json
import time
from pathlib import Path

import dispatch_refinement_policy_r4 as policy
import dispatch_safeguards_r4 as prior
import runtime_adversaries_inputs as inputs

guards = prior.previous.guards
study = prior.study
ORIGINAL_CAPTURE = study.previous.gallery_inputs.capture
CURRENT = {}


def capture(case, *, warm=False):
    # The explicit fixture supplies the final order. Its empty order marker prevents the selector from taking
    # the literal-shuffle shortcut; prepare the underlying palette through the valid shuffle implementation.
    preparation = case | dict(order=dict(kind='legacy', o='~')) if 'prepared_fixture' in case else case
    captured = ORIGINAL_CAPTURE(preparation, warm=warm)
    if not warm:
        started = time.perf_counter()
        if 'prepared_fixture' in case:
            captured['inputs']['colors'] = inputs.prepare(
                captured['inputs']['colors'], case['prepared_fixture'], case['x'], allrgb=case['c'] == 'allrgb'
            )
        captured['prep_seconds'] += time.perf_counter() - started
        CURRENT['case'] = case
    return captured


def selection(case, features):
    chosen = policy.select_index(case, features)
    CURRENT['selected'] = chosen[0]
    return chosen


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant == 'r4':
        variant = CURRENT['selected']
        settings = study.previous.common.settings_for(CURRENT['case'], variant)
        settings_json = json.dumps(settings, sort_keys=True)
        study.previous.common.previous.emit(
            dict(event='resolved_selection', case_id=CURRENT['case']['id'], variant='r4', resolved_variant=variant)
        )
    return guards.compiled_grow(algorithm, parameters, variant, settings_json, instrument)


def hashes():
    return prior.hashes() | {
        str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())
        for path in (Path(__file__), Path(inputs.__file__), Path(__file__).with_name('run_runtime_adversaries.py'))
    }


def configure():
    study.previous.gallery_inputs.capture = capture
    study.features = guards.features
    study.refined_selection = selection
    study.hashes = hashes
    study.previous.compiled_grow = compiled_grow
    study.previous.storage = guards.storage


if __name__ == '__main__':
    configure()
    study.main(worker_script=Path(__file__))
