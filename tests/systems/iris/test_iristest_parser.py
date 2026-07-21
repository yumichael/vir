from pathlib import Path

import iristest
import numpy as np
import pytest
from iristest import (
    ExpectedError,
    ExpectedPermutation,
    ExpectedVector,
    IrisTestSyntaxError,
    load_iristest,
    run_iristest_case,
)

from tori.systems.iris import CompileKind
from tori.systems.iris import TestDomain as IrisTestDomain

FIXTURE = Path(__file__).parent / "fixtures" / "smoke.iristest"


def test_load_iristest_smoke_cases():
    cases = load_iristest(FIXTURE)

    assert [case.pytest_id for case in cases] == ["smoke:5", "smoke:12", "smoke:19"]
    assert [case.kind for case in cases] == [
        CompileKind.TRANSFORMER,
        CompileKind.PERMUTER,
        CompileKind.GENERATOR,
    ]


def test_file_settings_preset_and_call_defaults_are_resolved():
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
settings: error_all count_dtype=int64 value_dtype=float64

<I
transformer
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
settings: error_all count_dtype=int64 value_dtype=float64

<I
transformer
ten(abc): {123} 456
=
ten(abc): 123 456
"""
    )

    with pytest.raises(IrisTestSyntaxError, match="atom markers must cover"):
        load_iristest(fixture)


def test_file_settings_can_be_omitted(tmp_path):
    fixture = tmp_path / "no_file_settings.iristest"
    fixture.write_text(
        """\
iristest: 1

<I
transformer: error_all count_dtype=int64 value_dtype=float64
ten(abc): 123
=
ten(abc): 123
"""
    )

    case = load_iristest(fixture)[0]
    assert case.settings_dict["count_dtype"] == "int64"
    assert case.settings_dict["value_dtype"] == "float64"


def test_empty_settings_and_empty_mode_colons_are_rejected(tmp_path):
    empty_settings = tmp_path / "empty_settings.iristest"
    empty_settings.write_text(
        """\
iristest: 1
settings:

<I
transformer: error_all count_dtype=int64 value_dtype=float64
ten(abc): 123
=
ten(abc): 123
"""
    )
    with pytest.raises(IrisTestSyntaxError, match="omit the settings directive"):
        load_iristest(empty_settings)

    empty_mode = tmp_path / "empty_mode.iristest"
    empty_mode.write_text(
        """\
iristest: 1
settings: error_all count_dtype=int64 value_dtype=float64

<I
transformer:
ten(abc): 123
=
ten(abc): 123
"""
    )
    with pytest.raises(IrisTestSyntaxError, match="omit the mode colon"):
        load_iristest(empty_mode)


def test_presets_and_explicit_case_settings_have_defined_precedence(tmp_path):
    fixture = tmp_path / "preset_precedence.iristest"
    fixture.write_text(
        """\
iristest: 1
settings: error_all count_dtype=int64 value_dtype=float64

<I
transformer: allow_all representative_read_policy=error
ten(abc): 123
=
ten(abc): 123
"""
    )

    case = load_iristest(fixture)[0]
    assert case.settings_dict == {
        "count_dtype": "int64",
        "inexact_index_policy": "allow",
        "nan_output_policy": "allow",
        "representative_read_policy": "error",
        "value_dtype": "float64",
    }


def test_file_settings_ignore_inapplicable_values_but_case_settings_reject_them(tmp_path):
    blanket = tmp_path / "blanket.iristest"
    blanket.write_text(
        """\
iristest: 1
settings: error_all count_dtype=int64 value_dtype=float64 nan_output_policy=allow

<I
permuter
ten(abc): 123
=
indices: 0
"""
    )

    case = load_iristest(blanket)[0]
    assert "nan_output_policy" not in case.settings_dict

    local = tmp_path / "local.iristest"
    local.write_text(
        """\
iristest: 1
settings: error_all count_dtype=int64 value_dtype=float64

<I
permuter: nan_output_policy=allow
ten(abc): 123
=
indices: 0
"""
    )
    with pytest.raises(IrisTestSyntaxError, match="settings do not apply to permuter: nan_output_policy"):
        load_iristest(local)


def test_settings_clause_accepts_at_most_one_preset(tmp_path):
    fixture = tmp_path / "conflicting_presets.iristest"
    fixture.write_text(
        """\
iristest: 1
settings: count_dtype=int64 value_dtype=float64

<I
transformer: error_all allow_all
ten(abc): 123
=
ten(abc): 123
"""
    )

    with pytest.raises(IrisTestSyntaxError, match="at most one preset"):
        load_iristest(fixture)


def test_case_without_results_is_parsed_as_incomplete(tmp_path):
    fixture = tmp_path / "incomplete.iristest"
    fixture.write_text(
        """\
iristest: 1
settings: error_all count_dtype=int64 value_dtype=float64

<I
transformer
ten(abc): 123
=
"""
    )

    case = load_iristest(fixture)[0]
    assert not case.is_complete
    assert case.expected == ()
    with pytest.raises(ValueError, match="cannot run a case without expected results"):
        run_iristest_case(case)


def test_outputs_and_multiple_errors_are_independent_alternatives(tmp_path, monkeypatch):
    fixture = tmp_path / "alternatives.iristest"
    fixture.write_text(
        """\
iristest: 1
settings: error_all count_dtype=int64 value_dtype=float64

<I
transformer
ten(abc): 123
=
compile_error: COMPILE_ONE
compile_error: COMPILE_TWO
runtime_error: RUNTIME_ONE
runtime_error: RUNTIME_TWO
ten(abc): 123
"""
    )
    case = load_iristest(fixture)[0]

    assert [(item.stage, item.code) for item in case.expected if isinstance(item, ExpectedError)] == [
        ("compile", "COMPILE_ONE"),
        ("compile", "COMPILE_TWO"),
        ("runtime", "RUNTIME_ONE"),
        ("runtime", "RUNTIME_TWO"),
    ]
    assert isinstance(case.expected[-1], ExpectedVector)

    class Diagnostic(Exception):
        def __init__(self, code):
            self.code = code

    class IdentityResult:
        def apply_structured(self, input_array, *, rng_key):
            return input_array

    class RuntimeErrorResult:
        def apply_structured(self, input_array, *, rng_key):
            raise Diagnostic("RUNTIME_TWO")

    def raise_compile_error(source, **settings):
        raise Diagnostic("COMPILE_TWO")

    monkeypatch.setattr(iristest, "compile_transformer", raise_compile_error)
    run_iristest_case(case)

    monkeypatch.setattr(iristest, "compile_transformer", lambda source, **settings: RuntimeErrorResult())
    run_iristest_case(case)

    monkeypatch.setattr(iristest, "compile_transformer", lambda source, **settings: IdentityResult())
    run_iristest_case(case)


def test_bare_error_results_accept_any_error_at_their_stage(tmp_path, monkeypatch):
    fixture = tmp_path / "any_errors.iristest"
    fixture.write_text(
        """\
iristest: 1
settings: error_all count_dtype=int64 value_dtype=float64

<I
transformer
ten(abc): 123
=
compile_error
runtime_error
"""
    )
    case = load_iristest(fixture)[0]

    assert [(item.stage, item.code) for item in case.expected if isinstance(item, ExpectedError)] == [
        ("compile", None),
        ("runtime", None),
    ]

    def raise_compile_error(source, **settings):
        raise LookupError("any compile error is accepted")

    class RuntimeErrorResult:
        def apply_structured(self, input_array, *, rng_key):
            raise ArithmeticError("any runtime error is accepted")

    monkeypatch.setattr(iristest, "compile_transformer", raise_compile_error)
    run_iristest_case(case)

    monkeypatch.setattr(iristest, "compile_transformer", lambda source, **settings: RuntimeErrorResult())
    run_iristest_case(case)


def test_error_result_accepts_exactly_one_code(tmp_path):
    fixture = tmp_path / "multiple_codes.iristest"
    fixture.write_text(
        """\
iristest: 1
settings: error_all count_dtype=int64 value_dtype=float64

<I
transformer
ten(abc): 123
=
compile_error: FIRST SECOND
"""
    )

    with pytest.raises(IrisTestSyntaxError, match="exactly one uppercase diagnostic code"):
        load_iristest(fixture)
