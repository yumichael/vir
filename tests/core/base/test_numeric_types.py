"""Scalar indexing requires a matching array rank and preserves its declared dtype."""

import json
import subprocess
import sys
from pathlib import Path
from typing import cast

import numpy as np
import pytest
from numba import njit

from vir.core.base.math import identity
from vir.core.base.numeric_types import (
    Array3D,
    Floating,
    Matrix,
    RealSequence,
    StandardFloat,
    StandardFloatType,
    StandardInt,
    StandardIntType,
    Vector,
    array_value,
    at1,
    at2,
    at3,
    iter_scalars,
)


def test_scalar_accessor_rank_contracts(tmp_path: Path) -> None:
    source = [
        'from typing import assert_type',
        'import numpy as np',
        'from vir.core.base.numeric_types import Array, Array3D, Matrix, Vector, at1, at2, at3, has_shape',
        '',
        'def check(',
        '    vector: Vector[np.float32],',
        '    matrix: Matrix[np.float64],',
        '    cube: Array3D[np.int64],',
        '    scalar: np.ndarray[tuple[()], np.dtype[np.float64]],',
        '    four_dims: np.ndarray[tuple[int, int, int, int], np.dtype[np.float64]],',
        '    unknown_rank: Array[np.float64],',
        '    objects: Vector[np.object_],',
        ') -> None:',
        '    assert_type(at1(vector, 0), np.float32)',
        '    assert_type(at2(matrix, 0, 0), np.float64)',
        '    assert_type(at3(cube, 0, 0, 0), np.int64)',
        '    assert_type(at1(objects, 0), object)',
        '    assert_type(at1([1.0], np.int32(0)), float)',
        '    assert_type(at1((1.0,), np.int64(0)), float)',
    ]
    rejected_lines: set[int] = set()
    for rank, valid in enumerate(('vector', 'matrix', 'cube'), 1):
        for argument in ('vector', 'matrix', 'cube', 'scalar', 'four_dims', 'unknown_rank'):
            if argument != valid:
                rejected_lines.add(len(source))
                source.append(f'    at{rank}({argument}, {", ".join(["0"] * rank)})')
    source.extend(
        [
            '',
            'def check_shape(values: Array[np.float32], expected: tuple[int, int]) -> None:',
            '    if has_shape(values, expected):',
            '        assert_type(values, Matrix[np.float32])',
            '    else:',
            '        assert_type(values, Array[np.float32])',
            '',
            'def check_other_size(values: Matrix[np.float32], expected: tuple[int, int]) -> bool:',
            '    if has_shape(values, expected):',
            '        return False',
            '    assert_type(values, Matrix[np.float32])',
            '    return True',
        ]
    )
    source_path = tmp_path / 'rank_contracts.py'
    source_path.write_text('\n'.join(source) + '\n')
    configuration = {
        'include': [source_path.name],
        'extraPaths': [str(Path(__file__).resolve().parents[3] / 'src')],
        'typeCheckingMode': 'all',
        'reportUnusedCallResult': 'none',
        'pythonVersion': '3.15',
        'pythonPlatform': 'All',
    }
    (tmp_path / 'pyrightconfig.json').write_text(json.dumps(configuration))
    result = subprocess.run(
        [sys.executable, '-m', 'basedpyright', '--project', str(tmp_path), '--outputjson'],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    # The checker emits JSON; inspect every diagnostic so accepted calls and
    # assert_type checks must also stay clean, without a baseline or ignores.
    data = cast(dict[str, object], json.loads(result.stdout))
    diagnostics = cast(list[dict[str, object]], data['generalDiagnostics'])
    actual: set[int] = set()
    for diagnostic in diagnostics:
        assert diagnostic['file'] == str(source_path), result.stdout
        assert diagnostic['rule'] in ('reportCallIssue', 'reportArgumentType'), result.stdout
        location = cast(dict[str, dict[str, int]], diagnostic['range'])
        actual.add(location['start']['line'])
    assert actual == rejected_lines, result.stdout


def test_python_scalar_iteration_preserves_numpy_scalars_and_arithmetic():
    for dtype in (np.float16, np.float32, np.float64, np.int32, np.int64):
        values = np.array([1, 2, 3], dtype=dtype)[::2]
        actual = list(iter_scalars(values))
        assert all(type(value) is dtype for value in actual)
        np.testing.assert_array_equal(actual, values)

    # Converting this float32 scalar to a Python float changes the next sum.
    value = next(iter_scalars(np.array([2**24], dtype=np.float32)))
    assert type(value + 1.0) is np.float32
    assert value + 1.0 == np.float32(2**24)


def test_python_scalar_iteration_preserves_object_identity():
    sentinel = object()
    values = np.array([sentinel], dtype=object)
    assert next(iter_scalars(values)) is sentinel


@njit
def _compiled_accessors(
    vector: Vector[StandardFloat | StandardInt],
    matrix: Matrix[StandardFloat | StandardInt],
    cube: Array3D[StandardFloat | StandardInt],
) -> Vector[StandardFloat | StandardInt]:
    return np.asarray([at1(vector, -1), at2(matrix, 1, 1), at3(cube, 0, 1, 1)])


@njit
def _compiled_iteration(vector: Vector[StandardFloat | StandardInt]) -> Vector[StandardFloat | StandardInt]:
    return np.asarray([identity(value) for value in iter_scalars(vector)])


@pytest.mark.parametrize('dtype', [np.float32, np.float64, np.int32, np.int64])
@pytest.mark.parametrize('readonly', [False, True])
def test_accessors_preserve_python_scalars_and_compiled_storage(
    dtype: StandardFloatType | StandardIntType, readonly: bool
):
    vector = np.arange(8, dtype=dtype)[::2]
    vector.flags.writeable = not readonly
    matrix, cube = vector.reshape(2, 2), vector.reshape(1, 2, 2)
    scalars = at1(vector, -1), at2(matrix, 1, 1), at3(cube, 0, 1, 1)
    assert all(type(value) is dtype for value in scalars)
    result = _compiled_accessors(vector, matrix, cube)
    assert result.dtype == vector.dtype
    np.testing.assert_array_equal(result, scalars)
    iteration = _compiled_iteration(vector)
    assert iteration.dtype == vector.dtype
    np.testing.assert_array_equal(iteration, vector)


def test_accessors_support_python_only_dtypes_and_index_errors():
    half = np.array([1, 2], dtype=np.float16)
    assert type(at1(half, 0)) is np.float16
    assert type(at2(half.reshape(1, 2), 0, 0)) is np.float16
    assert type(at3(half.reshape(1, 1, 2), 0, 0, 0)) is np.float16
    sentinel = object()
    objects = np.array([sentinel], dtype=object)
    assert at1(objects, 0) is sentinel
    assert at2(objects.reshape(1, 1), 0, 0) is sentinel
    assert at3(objects.reshape(1, 1, 1), 0, 0, 0) is sentinel
    with pytest.raises(IndexError):
        at1(half, 2)


@njit
def _compiled_rounding(values: Vector[np.float32]) -> Floating:
    return identity(at1(values, 0)) + np.float32(1)


def test_accessors_preserve_float32_arithmetic_before_outer_boxing():
    values = np.array([2**24], dtype=np.float32)
    result = at1(values, 0) + 1.0
    assert type(result) is np.float32
    assert result == np.float32(2**24)
    assert _compiled_rounding(values) == np.float32(2**24)


@njit
def _compiled_row_assignment(output: Matrix[np.float32], row: RealSequence) -> None:
    output[0] = array_value(row)


def test_identity_adapters_preserve_objects_and_compile_in_setters():
    row = (np.float32(1), np.float32(2))
    values = np.array(row, dtype=np.float32)
    assert array_value(row) is row
    assert array_value(values) is values
    assert identity(row) is row
    assert identity(values) is values
    assert identity(row[0]) is row[0]
    assert at1(row, np.int32(0)) is row[0]
    sequence = [row[0], row[1]]
    assert at1(sequence, np.int64(1)) is row[1]
    output = np.empty((1, 2), dtype=np.float32)
    _compiled_row_assignment(output, row)
    np.testing.assert_array_equal(output[0, :], values)
