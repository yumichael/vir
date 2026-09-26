"""Vary starts and hue offset while retaining the declared allrgb audit candidates."""

import inspect
from pathlib import Path

import allrgb_audit as base


def capture_factory():
    original = base.context.ORIGINAL_CAPTURE
    source = inspect.getsource(original)
    replace = base.common.previous.replace
    source = replace(
        source,
        "    if warm or case.get('layout', 'random') == 'random':\n        extra['sn'] = 24",
        """    if not warm and case.get('audit_start_mode') == 'center':
        extra['ss'] = [(shape[0] // 2, shape[1] // 2)]
    elif warm or case.get('layout', 'random') == 'random':
        extra['sn'] = 24 if warm else case.get('audit_starts_count', 24)""",
    )
    source = replace(
        source,
        "                q=case['q'],",
        "                q=case['q'],\n                h=case.get('audit_hue_offset', 0.0),",
    )
    source = replace(
        source,
        "    if len(saved['inputs']['starts']) != 24 or len(np.unique(saved['inputs']['starts'])) != 24:\n        raise AssertionError('Expected 24 distinct starting pixels.')",
        """    expected = 24 if warm else len(extra['ss']) if 'ss' in extra else extra['sn']
    if len(saved['inputs']['starts']) != expected or len(np.unique(saved['inputs']['starts'])) != expected:
        raise AssertionError('Expected the declared number of distinct starting pixels.')""",
    )
    return base.common.previous.compile_source(source, dict(original.__globals__), 'allrgb_audit_capture')['capture']


def hashes():
    path = Path(__file__)
    return base.hashes() | {str(path.relative_to(base.previous.ROOT)): base.common.digest(path.read_bytes())}


if __name__ == '__main__':
    base.configure()
    base.context.ORIGINAL_CAPTURE = capture_factory()
    base.study.hashes = hashes
    base.study.main(worker_script=Path(__file__))
