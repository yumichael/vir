"""Confirm precision rankings when palette generation and permutation also use the requested dtype."""

import inspect
import json
import sys
from pathlib import Path

import precision_jitter_sources as sources

PRECISION = 'float64'
if __name__ == '__main__' and '--only' in sys.argv:
    name = sys.argv[sys.argv.index('--only') + 1]
    PRECISION = next(row for row in json.loads(Path(sys.argv[1]).read_text()) if row['id'] == name)['precision']
    if PRECISION == 'float32':
        sources.install()

import precision_jitter as previous  # noqa: E402

base = previous.base
previous.PRECISION = PRECISION
source = base.common.previous.replace(
    inspect.getsource(previous.ORIGINAL_CAPTURE),
    '                float=np.float64,',
    "                float=np.dtype(case['precision']).type,",
)
previous.ORIGINAL_CAPTURE = base.common.previous.compile_source(
    source, dict(previous.ORIGINAL_CAPTURE.__globals__), 'precision_native_preparation'
)['capture']


def hashes():
    path = Path(__file__)
    return previous.hashes() | {str(path.relative_to(base.previous.ROOT)): base.common.digest(path.read_bytes())}


def storage(index):
    result = base.base.base.storage(index)
    dtypes = {}

    def visit(value, prefix=''):
        for name in ('points', 'palette'):
            if hasattr(value, name):
                dtypes[prefix + name] = str(getattr(value, name).dtype)
        for name in ('grid', 'backup', 'forest', 'tree'):
            child = getattr(value, name, None)
            if child is not None:
                visit(child, prefix + name + '.')

    visit(index)
    if any(dtype != PRECISION for dtype in dtypes.values()):
        raise AssertionError(f'Coordinate dtype mismatch: {dtypes}')
    return result | dict(coordinate_dtypes=dtypes)


if __name__ == '__main__':
    base.configure()
    base.context.ORIGINAL_CAPTURE = previous.capture
    base.previous.compiled_grow = previous.compiled_grow
    base.previous.storage = storage
    base.study.hashes = hashes
    base.study.main(worker_script=Path(__file__))
