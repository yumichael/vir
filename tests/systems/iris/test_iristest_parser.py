from pathlib import Path

import numpy as np
import pytest
from iristest import ExpectedPermutation, ExpectedVector, IrisTestSyntaxError, load_iristest

from tori.systems.iris import CompileKind
from tori.systems.iris import TestDomain as IrisTestDomain

FIXTURE = Path(__file__).parent / "fixtures" / "smoke.iristest"


def test_load_iristest_smoke_cases():
    cases = load_iristest(FIXTURE)

    assert [case.name for case in cases] == [
        "transformer identity",
        "reverse atoms",
        "test ramp",
    ]
    assert [case.kind for case in cases] == [
        CompileKind.TRANSFORMER,
        CompileKind.PERMUTER,
        CompileKind.GENERATOR,
    ]


def test_file_settings_profiles_and_call_defaults_are_resolved():
    transformer, permuter, generator = load_iristest(FIXTURE)

    assert transformer.settings_dict == {
        "count_dtype": "int64",
        "inexact_index_policy": "error",
        "nan_output_policy": "error",
        "representative_read_policy": "error",
        "value_dtype": "float64",
    }
    assert permuter.settings_dict == {
        "count_dtype": "int64",
        "inexact_index_policy": "error",
        "representative_read_policy": "error",
        "value_dtype": "float64",
    }
    assert transformer.call_dict == {"rng_key": 0}
    assert permuter.call_dict == {"rng_key": 0}
    assert generator.call_dict == {"length": 3, "rng_key": 0}


def test_arrays_and_expected_results_are_materialized():
    transformer, permuter, generator = load_iristest(FIXTURE)

    assert transformer.input_array is not None
    assert transformer.input_array.vector_space is IrisTestDomain.VectorSpace.TEN
    assert np.array_equal(
        transformer.input_array.values,
        np.array([[1, 2, 3], [4, 5, 6], [7, 8, 9]], dtype=np.float64),
    )
    assert isinstance(transformer.expected[0], ExpectedVector)
    assert isinstance(permuter.expected[0], ExpectedPermutation)
    assert np.array_equal(permuter.expected[0].indices, np.array([2, 1, 0]))
    assert isinstance(generator.expected[0], ExpectedVector)


def test_multi_entry_atoms_and_empty_segments_are_preserved(tmp_path):
    fixture = tmp_path / "division.iristest"
    fixture.write_text(
        """\
iristest: 1
settings: count_dtype=int64 value_dtype=float64

case: explicit division
:test:<I
transformer_error_all:
ten(abc): [{123 456}] [() ()]
=
ten(abc): [{123 456}] [() ()]
"""
    )

    case = load_iristest(fixture)[0]
    assert case.input_array is not None
    assert np.array_equal(case.input_array.division.partition_segment_offsets, np.array([0, 1, 3]))
    assert np.array_equal(case.input_array.division.segment_atom_offsets, np.array([0, 1, 1, 1]))
    assert np.array_equal(case.input_array.division.atom_entry_offsets, np.array([0, 2]))


def test_mixed_grouped_and_ungrouped_atoms_are_rejected(tmp_path):
    fixture = tmp_path / "invalid.iristest"
    fixture.write_text(
        """\
iristest: 1
settings: count_dtype=int64 value_dtype=float64

:test:<I
transformer_error_all:
ten(abc): {123} 456
=
ten(abc): 123 456
"""
    )

    with pytest.raises(IrisTestSyntaxError, match="atom markers must cover"):
        load_iristest(fixture)
