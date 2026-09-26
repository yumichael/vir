"""Use a warm-up canvas large enough for the declared longer knight neighborhoods."""

import inspect
from pathlib import Path

import allrgb_audit as base


def capture_factory():
    original = base.context.ORIGINAL_CAPTURE
    source = base.common.previous.replace(
        inspect.getsource(original),
        "    shape = [8, 8] if warm else case['shape']",
        "    shape = [16, 32] if warm else case['shape']",
    )
    return base.common.previous.compile_source(source, dict(original.__globals__), 'allrgb_neighborhood_capture')[
        'capture'
    ]


def hashes():
    path = Path(__file__)
    return base.hashes() | {str(path.relative_to(base.previous.ROOT)): base.common.digest(path.read_bytes())}


if __name__ == '__main__':
    base.configure()
    base.context.ORIGINAL_CAPTURE = capture_factory()
    base.study.hashes = hashes
    base.study.main(worker_script=Path(__file__))
