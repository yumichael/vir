import math
from pathlib import Path

import numpy as np
import pytest

from tests.systems.iris.iristest import ExpectedVector, IrisTestSyntaxError, load_iristest
from vir.core.base.numeric_types import at2
from vir.systems.iris import AtomShape


def test_iristest_v1_parses_recursive_atoms_and_digits_nan(tmp_path: Path):
    fixture = tmp_path / "recursive.iristest"
    _ = fixture.write_text(
        """\
iristest: 1
environment: digits
settings: allow_all count_dtype=int64 value_dtype=float64

<I
transformer
ten(abc): [({{{1?3 456}} {???}})]
=
ten(abc): [({{{1?3 456}} {???}})]
"""
    )

    case = load_iristest(fixture)[0]

    assert case.input_array is not None
    assert np.array_equal(
        case.input_array.values,
        np.array([[1, math.nan, 3], [4, 5, 6], [math.nan, math.nan, math.nan]]),
        equal_nan=True,
    )
    assert case.input_array.division.atom_shapes == (AtomShape(3, (AtomShape(2, (AtomShape(2),)), AtomShape(1))),)
    assert isinstance(case.expected[0], ExpectedVector)


def test_iristest_v1_parses_iris_numbers_in_float_vectors(tmp_path: Path):
    fixture = tmp_path / "numbers.iristest"
    _ = fixture.write_text(
        """\
iristest: 1
environment: color
settings: allow_all count_dtype=int64 value_dtype=float64

<I
transformer
:color:s(rgb): <1/3 1/0 1/0'> <0/0 .5' 00>
=
:color:s(rgb): <1/3 1/0 1/0'> <0/0 .5' 00>
"""
    )

    case = load_iristest(fixture)[0]

    assert case.input_array is not None
    assert case.input_array.values[0, 0] == 1 / 3
    assert case.input_array.values[0, 1] == math.inf
    assert case.input_array.values[0, 2] == -math.inf
    assert math.isnan(at2(case.input_array.values, 1, 0))
    assert case.input_array.values[1, 1] == -0.5
    assert case.input_array.values[1, 2] == 0


def test_iristest_accepts_tagged_environment_and_general_float_entries_in_digits(tmp_path: Path):
    fixture = tmp_path / "tagged_environment.iristest"
    _ = fixture.write_text(
        """\
iristest: 1
environment: digits
settings: allow_all count_dtype=int64 value_dtype=float64

<I
transformer
:digits:ten(abc): <0.0 0.5 1.0> 123
=
:digits:ten(abc): <0.0 0.5 1.0> 123
"""
    )

    case = load_iristest(fixture)[0]

    assert case.input_array is not None
    assert np.array_equal(case.input_array.values, np.array([[0.0, 0.5, 1.0], [1.0, 2.0, 3.0]]))


def test_iristest_rejects_mismatched_tagged_environment(tmp_path: Path):
    fixture = tmp_path / "mismatched_environment.iristest"
    _ = fixture.write_text(
        """\
iristest: 1
environment: digits
settings: allow_all count_dtype=int64 value_dtype=float64

<I
transformer
:color:ten(abc): 123
=
"""
    )

    with pytest.raises(IrisTestSyntaxError, match="does not match fixture environment"):
        _ = load_iristest(fixture)


def test_iristest_rejects_unknown_version(tmp_path: Path):
    fixture = tmp_path / "unknown_version.iristest"
    _ = fixture.write_text(
        """\
iristest: 2
environment: digits
settings: error_all count_dtype=int64 value_dtype=float64

<I
transformer
ten(abc): 123
=
"""
    )

    with pytest.raises(IrisTestSyntaxError, match="unsupported iristest version '2'"):
        _ = load_iristest(fixture)
