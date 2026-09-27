"""Compare the allrgb rule at float32/float64 and larger jitter using frozen growth code."""

import json
import sys
import time
from pathlib import Path

import precision_jitter_sources as sources


def requested_precision():
    if '--only' not in sys.argv:
        return 'float64'
    manifest = json.loads(Path(sys.argv[1]).read_text())
    name = sys.argv[sys.argv.index('--only') + 1]
    return next(row for row in manifest if row['id'] == name)['precision']


PRECISION = requested_precision() if __name__ == '__main__' else 'float64'
if PRECISION == 'float32':
    sources.install()

import allrgb_audit_selected as selected  # noqa: E402
import numpy as np  # noqa: E402
import precision_jitter_reference as reference  # noqa: E402

base = selected.base
previous = base.previous
ORIGINAL_CAPTURE = selected.capture_factory()


def capture(case, *, warm=False):
    captured = ORIGINAL_CAPTURE(case, warm=warm)
    started = time.perf_counter()
    dtype = np.dtype(case['precision']).type
    values = captured['inputs']['colors']
    captured['inputs']['colors'] = values.astype(dtype)
    captured['factory']['float_type'] = dtype
    captured['prep_seconds'] += time.perf_counter() - started
    if not warm:
        base.common.previous.emit(
            dict(
                event='precision_prepared',
                case_id=case['id'],
                precision=case['precision'],
                coordinate_dtype=str(captured['inputs']['colors'].dtype),
                original_coordinate_dtype=str(values.dtype),
                coordinate_bytes=captured['inputs']['colors'].nbytes,
                maximum_cast_error=float(np.max(np.abs(values - captured['inputs']['colors']))),
                cast_seconds=time.perf_counter() - started,
            )
        )
    return captured


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant == 'precision_brute':
        values = dict(parameters)
        cls = reference.brute_class(values['float_type'], values['color_distance_metric'])
        original = base.common.get_grid_class
        base.common.get_grid_class = lambda **kwargs: cls
        try:
            grow = base.context.guards.boxes.ORIGINAL_GROW.__wrapped__(
                algorithm, parameters, 'grid64', settings_json, False
            )
        finally:
            base.common.get_grid_class = original
    else:
        grow = selected.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    base.common.previous.emit(dict(event='precision_sources', precision=PRECISION, transformed=sources.TRANSFORMED))
    return grow


def hashes():
    paths = [
        Path(__file__),
        Path(sources.__file__),
        Path(reference.__file__),
        Path(__file__).parents[1] / 'checks/test_precision_jitter.py',
    ]
    return selected.hashes() | {
        str(path.relative_to(previous.ROOT)): base.common.digest(path.read_bytes()) for path in paths
    }


if __name__ == '__main__':
    base.configure()
    original_storage = base.previous.storage

    def storage(index):
        result = original_storage(index)
        dtypes = {}

        def visit(value, prefix=''):
            for field in ('points', 'palette', 'bounds', 'tree_bounds'):
                if hasattr(value, field):
                    array = getattr(value, field)
                    if isinstance(array, np.ndarray):
                        dtypes[prefix + field] = str(array.dtype)
            for field in ('grid', 'backup', 'forest', 'tree'):
                child = getattr(value, field, None)
                if child is not None:
                    visit(child, prefix + field + '.')

        visit(index)
        if any(dtype != PRECISION for field, dtype in dtypes.items() if field.endswith(('points', 'palette'))):
            raise AssertionError(f'Coordinate storage does not match {PRECISION}: {dtypes}')
        return result | dict(coordinate_dtypes=dtypes)

    base.context.ORIGINAL_CAPTURE = capture
    base.previous.compiled_grow = compiled_grow
    base.previous.storage = storage
    base.study.hashes = hashes
    base.study.main(worker_script=Path(__file__))
