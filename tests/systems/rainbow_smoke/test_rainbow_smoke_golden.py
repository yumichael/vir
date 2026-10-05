"""Preparation and public-option goldens supplement forced runtime-route goldens."""

import numpy as np
import pytest

from tests.golden_support import GoldenStore
from tests.systems.rainbow_smoke.rainbow_smoke_golden_cases import CASES, RainbowSmokeCase
from tests.systems.rainbow_smoke_runtime.test_public_parity import assert_public_pair

# Reuse the same documented allocation-only intervention as the runtime tests.
from tests.systems.rainbow_smoke_runtime.test_public_parity import small_plans as small_plans
from vir.core.base.numeric_types import Matrix
from vir.systems.iris import ColorVectorSpace, VectorArray
from vir.systems.rainbow_smoke import rainbow_smoke_play


def palette(name: str) -> Matrix[np.float64]:
    i = np.arange(64, dtype=np.float64)
    if name == 'constant':
        return np.full((64, 3), 0.375)
    if name == 'repeated':
        return np.tile(np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0], [0.75, 0.25, 0.5], [0.25, 0.75, 0.5]]), (16, 1))
    if name == 'gray':
        return np.repeat((i / 63)[:, None], 3, axis=1)
    if name == 'line':
        return np.column_stack((i / 63, i / 126 + 0.125, 0.75 - i / 126))
    if name == 'clustered':
        return np.column_stack((i % 4, (i // 4) % 4, i // 16)) * 0.0001 + 0.49
    if name == 'sparse':
        result = np.full((64, 3), 0.125)
        result[::9] = np.column_stack((i[:8] / 8, (7 - i[:8]) / 8, i[:8] % 2))
        return result
    assert name == 'cube_corners'
    return np.column_stack((i % 2, (i // 2) % 2, (i // 4) % 2))


@pytest.mark.usefixtures('small_plans')
@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            case,
            id=case.name,
            # Every Hilbert case builds the full cube when run first.
            marks=(pytest.mark.large,) if case.name.startswith('hilbert_') else (),
        )
        for case in CASES
    ],
)
def test_public_artwork_golden(case: RainbowSmokeCase, monkeypatch: pytest.MonkeyPatch, golden: GoldenStore) -> None:
    if case.palette is not None:
        values = palette(case.palette)

        class Generator:
            def generate(self, length: int, *, rng_key: int) -> VectorArray:
                assert length == len(values) and rng_key == 19
                return VectorArray(values.copy(), ColorVectorSpace.SRGB)

        def compile_generator(_source: str, **_settings: object) -> Generator:
            return Generator()

        monkeypatch.setattr(rainbow_smoke_play, 'compile_generator', compile_generator)
    name = ''.join(c if c.isalnum() or c in '_-' else '_' for c in case.name)
    assert_public_pair(monkeypatch, case.parameters, golden=golden, case='public_' + name)
