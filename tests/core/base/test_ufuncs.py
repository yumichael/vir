"""Check the trusted ufunc declarations against NumPy, basedpyright, and Numba."""

import json
import subprocess
import sys
from pathlib import Path
from typing import cast

import numpy as np
import pytest

from vir.core.base import ufuncs as uf
from vir.core.base.jit import config, njit
from vir.core.base.numeric_types import Matrix, StandardFloat, StandardFloatType


def test_aliases_retain_numpy_objects() -> None:
    assert uf.cbrt is np.cbrt
    assert uf.hypot is np.hypot
    assert uf.sqrt is np.sqrt
    assert uf.rint is np.rint
    assert uf.floor is np.floor
    assert uf.sign is np.sign
    assert uf.log is np.log
    assert uf.log1p is np.log1p
    assert uf.exp is np.exp
    assert uf.sin is np.sin
    assert uf.cos is np.cos
    assert uf.arctan2 is np.arctan2


@pytest.mark.parametrize('dtype', [np.float16, np.float32, np.float64])
@pytest.mark.parametrize('shape', [(), (0,), (3,), (2, 3), (2, 1, 3), (1, 2, 1, 3)])
def test_unary_precision_and_rank(dtype: type[np.float16] | StandardFloatType, shape: tuple[int, ...]) -> None:
    scalar = dtype(0.25)
    values = np.full(shape, scalar, dtype=dtype)
    for operation in (uf.cbrt, uf.sqrt, uf.rint, uf.floor, uf.sign, uf.log, uf.log1p, uf.exp, uf.sin, uf.cos):
        scalar_result = operation(scalar)
        assert type(scalar_result) is dtype
        result = operation(values)
        if not shape:
            assert type(result) is dtype
            assert result == scalar_result
        else:
            assert isinstance(result, np.ndarray)
            assert result.shape == shape
            assert result.dtype == np.dtype(dtype)
            np.testing.assert_array_equal(result, np.full(shape, scalar_result, dtype=dtype))


def test_python_scalar_promotion() -> None:
    for operation in (uf.cbrt, uf.sqrt, uf.rint, uf.log, uf.log1p, uf.exp, uf.sin, uf.cos):
        assert type(operation(True)) is np.float16
        assert type(operation(1)) is np.float64
        assert type(operation(0.25)) is np.float64
        assert type(operation(np.float16(0.25))) is np.float16
    assert type(uf.floor(True)) is np.bool_
    for operation in (uf.floor, uf.sign):
        assert type(operation(2)) is np.intp
        assert type(operation(0.25)) is np.float64
        assert type(operation(np.int32(2))) is np.int32
        assert type(operation(np.int64(2))) is np.int64
        assert type(operation(1 << 63)) is np.ulonglong
        assert type(operation(1 << 64)) is int
        assert type(operation(-(1 << 63) - 1)) is int
    with pytest.raises(TypeError):
        uf.sign(True)


def test_integer_array_preservation() -> None:
    for dtype in (np.int32, np.int64):
        matrix = np.arange(6, dtype=dtype).reshape(2, 3)
        for operation in (uf.floor, uf.sign):
            result = operation(matrix)
            assert isinstance(result, np.ndarray)
            assert result.shape == matrix.shape
            assert result.dtype == matrix.dtype
        zero = np.array(2, dtype=dtype)
        assert type(uf.floor(zero)) is dtype
        assert type(uf.sign(zero)) is dtype
    flags = np.array([True, False])
    np.testing.assert_array_equal(uf.floor(flags), flags)


def test_binary_promotion() -> None:
    assert type(uf.hypot(np.float32(1), np.float32(2))) is np.float32
    assert type(uf.hypot(np.float32(1), np.float64(2))) is np.float64
    assert type(uf.hypot(True, False)) is np.float16
    assert type(uf.arctan2(np.float32(1), np.float32(2))) is np.float32
    assert type(uf.arctan2(np.float64(1), np.float64(2))) is np.float64
    assert type(uf.arctan2(np.float32(1), np.float64(2))) is np.float64
    assert type(uf.arctan2(np.float64(1), np.float32(2))) is np.float64
    assert type(uf.arctan2(np.float32(1), 2.0)) is np.float32
    assert type(uf.arctan2(1.0, np.float32(2))) is np.float32
    assert type(uf.arctan2(1.0, 2.0)) is np.float64
    assert type(uf.arctan2(True, False)) is np.float16
    # A variable annotated float can also hold a NumPy float64 subclass.
    strong: float = np.float64(2)
    assert type(uf.arctan2(np.float32(1), strong)) is np.float64


@njit
def _scalar_kernel(value: StandardFloat):
    return (
        uf.sqrt(value),
        uf.rint(value),
        uf.floor(value),
        uf.sign(value),
        uf.log(value),
        uf.log1p(value),
        uf.exp(value),
        uf.sin(value),
        uf.cos(value),
        uf.arctan2(value, value),
    )


@njit
def _array_kernel(values: Matrix[StandardFloat]):
    return uf.sqrt(values), uf.floor(values)


@pytest.mark.parametrize('dtype', [np.float32, np.float64])
def test_numba_module_calls_preserve_precision(dtype: StandardFloatType) -> None:
    actual = _scalar_kernel(dtype(0.25))
    expected = (
        uf.sqrt(dtype(0.25)),
        uf.rint(dtype(0.25)),
        uf.floor(dtype(0.25)),
        uf.sign(dtype(0.25)),
        uf.log(dtype(0.25)),
        uf.log1p(dtype(0.25)),
        uf.exp(dtype(0.25)),
        uf.sin(dtype(0.25)),
        uf.cos(dtype(0.25)),
        uf.arctan2(dtype(0.25), dtype(0.25)),
    )
    np.testing.assert_allclose(actual, expected, rtol=4 * float(np.finfo(dtype).eps))
    # Numba boxes native float32 results as Python floats. Inspect its compiled
    # signature, rather than confusing the box with the calculation precision.
    if not config.DISABLE_JIT:
        assert any(f'UniTuple({np.dtype(dtype).name} x 10)' in str(s) for s in _scalar_kernel.nopython_signatures)
    values = np.full((2, 3), 0.25, dtype=dtype)
    for result in _array_kernel(values):
        assert result.shape == (2, 3)
        assert result.dtype == np.dtype(dtype)


def test_static_contracts(tmp_path: Path) -> None:
    source = [
        'from typing import assert_type',
        'import numpy as np',
        'from vir.core.base import ufuncs as uf',
        'from vir.core.base.numeric_types import Array, Array3D, StandardFloat, Integer, Matrix, Vector',
        '',
        'def check(',
        '    f16: np.float16, f32: np.float32, f64: np.float64,',
        '    i32: np.int32, i64: np.int64, py: float, integer: int, boolean: bool,',
        '    vector: Vector[np.float32], matrix: Matrix[np.float64],',
        '    cube: Array3D[np.float32], integers: Matrix[np.int32],',
        '    zero: np.ndarray[tuple[()], np.dtype[np.float32]],',
        '    four: np.ndarray[tuple[int, int, int, int], np.dtype[np.float64]],',
        '    unknown: Array[np.float32],',
        ') -> None:',
    ]
    for name in ('cbrt', 'sqrt', 'rint', 'floor', 'sign', 'log', 'log1p', 'exp', 'sin', 'cos'):
        cases = (
            ('f16', 'np.float16'),
            ('f32', 'np.float32'),
            ('f64', 'np.float64'),
            ('vector', 'Vector[np.float32]'),
            ('matrix', 'Matrix[np.float64]'),
            ('cube', 'Array3D[np.float32]'),
            ('zero', 'np.float32'),
            ('four', 'np.ndarray[tuple[int, int, int, int], np.dtype[np.float64]]'),
            ('unknown', 'Array[np.float32] | np.float32'),
        )
        for argument, result_type in cases:
            source.append(f'    assert_type(uf.{name}({argument}), {result_type})')
    for name in ('floor', 'sign'):
        for argument, result_type in (
            ('i32', 'np.int32'),
            ('i64', 'np.int64'),
            ('integers', 'Matrix[np.int32]'),
            ('integer', 'Integer | np.longlong | np.ulonglong | np.bool_'),
            ('py', 'np.float64 | Integer | np.longlong | np.ulonglong | np.bool_'),
        ):
            source.append(f'    assert_type(uf.{name}({argument}), {result_type})')
    for expression, result_type in (
        ('uf.sqrt(py)', 'np.float16 | np.float64'),
        ('uf.sqrt(boolean)', 'np.float16'),
        ('uf.floor(boolean)', 'np.bool_'),
        ('uf.arctan2(f32, f32)', 'np.float32'),
        ('uf.arctan2(f64, f32)', 'np.float64'),
        ('uf.arctan2(f32, f64)', 'np.float64'),
        ('uf.arctan2(f64, f64)', 'np.float64'),
        ('uf.arctan2(f32, py)', 'StandardFloat'),
        ('uf.arctan2(py, f32)', 'StandardFloat'),
        ('uf.arctan2(py, py)', 'np.float16 | np.float64'),
        ('uf.arctan2(boolean, boolean)', 'np.float16'),
    ):
        source.append(f'    assert_type({expression}, {result_type})')
    rejected_lines: set[int] = set()
    for expression in (
        'uf.sqrt("bad")',
        'uf.sqrt(1j)',
        'uf.sqrt(integers)',
        'uf.sqrt(vector, dtype=np.float64)',
        'uf.sqrt(vector, out=vector)',
        'uf.sqrt(vector, where=True)',
        'uf.sqrt(vector, vector)',
        'uf.arctan2(vector, vector)',
    ):
        rejected_lines.add(len(source))
        source.append(f'    {expression}')
    (tmp_path / 'contracts.py').write_text('\n'.join(source) + '\n')
    configuration = dict(
        include=['contracts.py'],
        extraPaths=[str(Path(__file__).resolve().parents[3] / 'src')],
        typeCheckingMode='all',
        reportUnusedCallResult='none',
        pythonVersion='3.15',
        pythonPlatform='All',
    )
    (tmp_path / 'pyrightconfig.json').write_text(json.dumps(configuration))
    result = subprocess.run(
        [sys.executable, '-m', 'basedpyright', '--project', str(tmp_path), '--outputjson'],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    data = cast(dict[str, object], json.loads(result.stdout))
    diagnostics = cast(list[dict[str, object]], data['generalDiagnostics'])
    actual_lines: set[int] = set()
    for diagnostic in diagnostics:
        assert diagnostic['rule'] in ('reportCallIssue', 'reportArgumentType', 'reportUnknownVariableType'), (
            result.stdout
        )
        location = cast(dict[str, dict[str, int]], diagnostic['range'])
        actual_lines.add(location['start']['line'])
    assert actual_lines == rejected_lines, result.stdout
