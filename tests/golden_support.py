"""Exact artwork baselines and an opt-in recorder for reviewable proposals."""

import hashlib
import json
import platform
import subprocess
import sys
from collections.abc import Mapping
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Protocol, cast

import numpy as np
from numpy.typing import NDArray

from vir.core.base.jit import nb

type Array = NDArray[np.generic]
type Arrays = dict[str, Array]

ROOT = Path(__file__).resolve().parents[1]


def invoke(function: object, /, *args: object, **kwargs: object) -> object:
    """Narrow the older unannotated system APIs at the test boundary."""
    assert callable(function)
    return function(*args, **kwargs)


def array(value: object) -> Array:
    assert isinstance(value, np.ndarray), type(value)
    # Runtime validation excludes non-array values; dtype is checked by the oracle.
    return cast(Array, value)


def mapping(value: object) -> dict[str, object]:
    assert isinstance(value, dict)
    return {str(key): item for key, item in cast(dict[object, object], value).items()}


def serializable(value: object) -> object:
    if isinstance(value, Mapping):
        return {str(k): serializable(v) for k, v in cast(Mapping[object, object], value).items()}
    if isinstance(value, (tuple, list)):
        return [serializable(v) for v in cast(tuple[object, ...] | list[object], value)]
    if isinstance(value, type):
        return value.__name__
    if isinstance(value, float) and not np.isfinite(value):
        return str(value)
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise TypeError(f'Unsupported manifest value: {type(value)}')


def json_bytes(value: object) -> NDArray[np.uint8]:
    return np.frombuffer(json.dumps(value, sort_keys=True).encode(), dtype=np.uint8).copy()


def assert_arrays_equal(expected: Mapping[str, Array], actual: Mapping[str, Array], context: str) -> None:
    assert actual.keys() == expected.keys(), f'{context}: array names differ'
    for name, result in actual.items():
        reference = expected[name]
        label = f'{context}: {name}'
        assert result.dtype == reference.dtype, f'{label}: {result.dtype} != {reference.dtype}'
        assert result.shape == reference.shape, f'{label}: {result.shape} != {reference.shape}'
        np.testing.assert_array_equal(result, reference, err_msg=label, strict=True)


class _Archive(Protocol):
    files: list[str]

    def __getitem__(self, name: str) -> object: ...
    def close(self) -> None: ...


def load_arrays(path: Path) -> Arrays:
    # np.load's return type mixes arrays and archives. These files are NPZ only.
    stored = cast(_Archive, np.load(path, allow_pickle=False))
    try:
        return {name: array(stored[name]) for name in stored.files}
    finally:
        stored.close()


class GoldenStore:
    def __init__(self, proposal: Path | None) -> None:
        self.proposal: Path | None = proposal
        self.records: dict[str, dict[str, dict[str, object]]] = {}
        if proposal is not None:
            if proposal.resolve().is_relative_to(ROOT):
                raise ValueError('Record proposals outside the repository; install reviewed fixtures explicitly.')
            proposal.mkdir(parents=True, exist_ok=False)

    def check(
        self,
        system: str,
        case: str,
        actual: Mapping[str, Array],
        *,
        parameters: Mapping[str, object],
        covers: tuple[str, ...],
        mode_reason: str | None = None,
    ) -> None:
        assert system in ('rainbow_smoke', 'grid_trees')
        assert case and all(c.isalnum() or c in '_-' for c in case)
        assert actual and covers
        assert all(not item.dtype.hasobject for item in actual.values())
        if mode_reason is not None:
            case += '__python' if nb.config.DISABLE_JIT else '__numba'
        directory = (
            ROOT / 'tests' / 'systems' / system / 'fixtures' / 'golden'
            if self.proposal is None
            else self.proposal / system
        )
        path = directory / f'{case}.npz'
        description = f'{system}/{case}; parameters={parameters}'
        if self.proposal is None:
            assert path.exists(), f'Missing golden fixture: {path}. Record and review a proposal explicitly.'
            assert_arrays_equal(load_arrays(path), actual, description)
            return
        directory.mkdir(exist_ok=True)
        if path.exists():
            # Shared or repeated cases must agree; never make the last run the oracle.
            assert_arrays_equal(load_arrays(path), actual, description)
        else:
            np.savez_compressed(path, allow_pickle=False, **actual)
        cases = self.records.setdefault(system, {})
        descriptor = dict(parameters=serializable(parameters), covers=list(covers), mode_reason=mode_reason)
        if case in cases:
            assert cases[case] == descriptor, f'Conflicting descriptors for {case}'
        cases[case] = descriptor

    def finish(self) -> None:
        if self.proposal is None:
            return
        commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        environment = dict(
            captured_at=datetime.now(UTC).isoformat(),
            commit=commit,
            python=sys.version,
            platform=platform.platform(),
            machine=platform.machine(),
            jit_enabled=not nb.config.DISABLE_JIT,
            packages={
                name: version(name)
                for name in ('numpy', 'numba', 'llvmlite', 'pillow', 'imageio', 'matplotlib', 'cmasher', 'pytest')
            },
            lock_sha256=hashlib.sha256((ROOT / 'uv.lock').read_bytes()).hexdigest(),
            source_sha256={
                str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in sorted((ROOT / 'src' / 'vir').rglob('*.py'))
                if '_vendor' not in path.parts
            },
        )
        for system, cases in self.records.items():
            manifest = dict(format_version=1, environment=environment, cases=dict(sorted(cases.items())))
            _ = (self.proposal / system / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
