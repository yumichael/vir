from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest

from tests.systems.iris import iristest
from tests.systems.iris.iristest import (
    ExpectedError,
    ExpectedPermutation,
    ExpectedVector,
    IrisTestSyntaxError,
    load_iristest,
    run_iristest_case,
)
from vir.core.base.numeric_types import at2
from vir.systems.iris import ColorDomain, CompileKind, DigitsDomain, StructuredVectorArray, VectorArray


def _constant_result[T](result: T) -> Callable[..., T]:
    def compile_result(*_args: object, **_kwargs: object) -> T:
        return result

    return compile_result


FIXTURE = Path(__file__).parent / "fixtures" / "digits" / "smoke.iristest"


def test_load_iristest_smoke_cases():
    cases = load_iristest(FIXTURE)

    assert [case.pytest_id for case in cases] == ["smoke:6", "smoke:13", "smoke:20"]
    assert [case.kind for case in cases] == [
        CompileKind.TRANSFORMER,
        CompileKind.PERMUTER,
        CompileKind.GENERATOR,
    ]


def test_file_settings_preset_and_call_defaults_are_resolved():
    transformer, permuter, generator = load_iristest(FIXTURE)

    assert transformer.environment == "digits"
    assert permuter.environment == "digits"
    assert generator.environment == "digits"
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
    assert transformer.input_array.vector_space is DigitsDomain.VectorSpace.TEN
    assert np.array_equal(
        transformer.input_array.values,
        np.array([[1, 2, 3], [4, 5, 6], [7, 8, 9]], dtype=np.float64),
    )
    assert isinstance(transformer.expected[0], ExpectedVector)
    assert isinstance(permuter.expected[0], ExpectedPermutation)
    assert np.array_equal(permuter.expected[0].indices, np.array([0, 1, 2]))
    assert isinstance(generator.expected[0], ExpectedVector)


def test_color_float_entries_and_division_are_materialized(tmp_path: Path):
    fixture = tmp_path / "color.iristest"
    _ = fixture.write_text(
        """\
iristest: 1
environment: color
settings: allow_all count_dtype=int64 value_dtype=float64

<I
transformer
s(rgb): [{<0.5 1.0 -2.25> <inf nan 3e-09>}{<4.0 5.0 6.0>}]
=
s(rgb): [{<0.5 1.0 -2.25> <inf nan 3e-09>}{<4.0 5.0 6.0>}]
"""
    )

    case = load_iristest(fixture)[0]
    assert case.environment == "color"
    assert case.input_array is not None
    assert case.input_array.vector_space is ColorDomain.VectorSpace.SRGB
    assert np.array_equal(
        case.input_array.values,
        np.array(
            [
                [0.5, 1.0, -2.25],
                [np.inf, np.nan, 3e-09],
                [4.0, 5.0, 6.0],
            ],
        ),
        equal_nan=True,
    )
    assert np.array_equal(case.input_array.division.partition_segment_offsets, np.array([0, 1]))
    assert np.array_equal(case.input_array.division.segment_atom_offsets, np.array([0, 2]))
    assert np.array_equal(case.input_array.division.atom_entry_offsets, np.array([0, 2, 3]))


def test_environment_is_required_and_must_be_supported(tmp_path: Path):
    missing = tmp_path / "missing_environment.iristest"
    _ = missing.write_text(
        """\
iristest: 1
settings: error_all count_dtype=int64 value_dtype=float64

<I
transformer
ten(abc): 123
=
ten(abc): 123
"""
    )
    with pytest.raises(IrisTestSyntaxError, match="preamble requires environment"):
        _ = load_iristest(missing)

    unsupported = tmp_path / "unsupported_environment.iristest"
    _ = unsupported.write_text(
        """\
iristest: 1
environment: Color
settings: error_all count_dtype=int64 value_dtype=float64

<I
transformer
s(rgb): <0.0 0.0 0.0>
=
s(rgb): <0.0 0.0 0.0>
"""
    )
    with pytest.raises(IrisTestSyntaxError, match="unsupported environment 'Color'"):
        _ = load_iristest(unsupported)


@pytest.mark.parametrize("source", ("<12", "<1 2", "<.5", "<0.5", "<1/2", "<1/", "</2", "<5."))
def test_digits_source_rejects_non_single_digit_numeric_spellings(tmp_path: Path, source: str):
    fixture = tmp_path / "digits_numeric_spelling.iristest"
    _ = fixture.write_text(
        f"""\
iristest: 1
environment: digits
settings: error_all count_dtype=int64 value_dtype=float64

{source}
transformer
ten(abc): 123
=
"""
    )

    with pytest.raises(IrisTestSyntaxError, match="violates the single-digit source convention"):
        _ = load_iristest(fixture)


@pytest.mark.parametrize("source", ("<5", "<^3", "<[1,0,2]", "<1./2", "<1//2", "<#/4", "<5.F"))
def test_digits_source_allows_single_digit_literals_around_other_syntax(tmp_path: Path, source: str):
    fixture = tmp_path / "digits_single_digit_literals.iristest"
    _ = fixture.write_text(
        f"""\
iristest: 1
environment: digits
settings: error_all count_dtype=int64 value_dtype=float64

{source}
transformer
ten(abc): 123
=
"""
    )

    assert load_iristest(fixture)[0].source == source


def test_environment_controls_vector_spaces_and_float_coordinate_count(tmp_path: Path):
    wrong_space = tmp_path / "wrong_space.iristest"
    _ = wrong_space.write_text(
        """\
iristest: 1
environment: color
settings: error_all count_dtype=int64 value_dtype=float64

<I
transformer
ten(abc): 123
=
compile_error
"""
    )
    with pytest.raises(IrisTestSyntaxError, match="not registered in environment 'color'"):
        _ = load_iristest(wrong_space)

    wrong_dimension = tmp_path / "wrong_dimension.iristest"
    _ = wrong_dimension.write_text(
        """\
iristest: 1
environment: color
settings: error_all count_dtype=int64 value_dtype=float64

<I
transformer
s(rgb): <0.0 1.0>
=
s(rgb): <0.0 1.0 2.0>
"""
    )
    with pytest.raises(IrisTestSyntaxError, match="has 2 coordinates; expected 3"):
        _ = load_iristest(wrong_dimension)


def test_multi_entry_atoms_and_empty_segments_are_preserved(tmp_path: Path):
    fixture = tmp_path / "division.iristest"
    _ = fixture.write_text(
        """\
iristest: 1
environment: digits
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


def test_mixed_grouped_and_ungrouped_atoms_are_rejected(tmp_path: Path):
    fixture = tmp_path / "invalid.iristest"
    _ = fixture.write_text(
        """\
iristest: 1
environment: digits
settings: error_all count_dtype=int64 value_dtype=float64

<I
transformer
ten(abc): {123} 456
=
ten(abc): 123 456
"""
    )

    with pytest.raises(IrisTestSyntaxError, match="atom markers must cover"):
        _ = load_iristest(fixture)


def test_file_settings_can_be_omitted(tmp_path: Path):
    fixture = tmp_path / "no_file_settings.iristest"
    _ = fixture.write_text(
        """\
iristest: 1
environment: digits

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


def test_empty_settings_and_empty_mode_colons_are_rejected(tmp_path: Path):
    empty_settings = tmp_path / "empty_settings.iristest"
    _ = empty_settings.write_text(
        """\
iristest: 1
environment: digits
settings:

<I
transformer: error_all count_dtype=int64 value_dtype=float64
ten(abc): 123
=
ten(abc): 123
"""
    )
    with pytest.raises(IrisTestSyntaxError, match="omit the settings directive"):
        _ = load_iristest(empty_settings)

    empty_mode = tmp_path / "empty_mode.iristest"
    _ = empty_mode.write_text(
        """\
iristest: 1
environment: digits
settings: error_all count_dtype=int64 value_dtype=float64

<I
transformer:
ten(abc): 123
=
ten(abc): 123
"""
    )
    with pytest.raises(IrisTestSyntaxError, match="omit the mode colon"):
        _ = load_iristest(empty_mode)


def test_presets_and_explicit_case_settings_have_defined_precedence(tmp_path: Path):
    fixture = tmp_path / "preset_precedence.iristest"
    _ = fixture.write_text(
        """\
iristest: 1
environment: digits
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


def test_file_settings_ignore_inapplicable_values_but_case_settings_reject_them(tmp_path: Path):
    blanket = tmp_path / "blanket.iristest"
    _ = blanket.write_text(
        """\
iristest: 1
environment: digits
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
    _ = local.write_text(
        """\
iristest: 1
environment: digits
settings: error_all count_dtype=int64 value_dtype=float64

<I
permuter: nan_output_policy=allow
ten(abc): 123
=
indices: 0
"""
    )
    with pytest.raises(IrisTestSyntaxError, match="settings do not apply to permuter: nan_output_policy"):
        _ = load_iristest(local)


def test_settings_clause_accepts_at_most_one_preset(tmp_path: Path):
    fixture = tmp_path / "conflicting_presets.iristest"
    _ = fixture.write_text(
        """\
iristest: 1
environment: digits
settings: count_dtype=int64 value_dtype=float64

<I
transformer: error_all allow_all
ten(abc): 123
=
ten(abc): 123
"""
    )

    with pytest.raises(IrisTestSyntaxError, match="at most one preset"):
        _ = load_iristest(fixture)


def test_case_without_results_is_parsed_as_incomplete(tmp_path: Path):
    fixture = tmp_path / "incomplete.iristest"
    _ = fixture.write_text(
        """\
iristest: 1
environment: digits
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


def test_source_is_verbatim_environment_is_separate_and_coordinates_are_exact(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    fixture = tmp_path / "comparison.iristest"
    _ = fixture.write_text(
        """\
iristest: 1
environment: color
settings: allow_all count_dtype=int64 value_dtype=float64

:color:<I
transformer
s(rgb): <0.5 nan inf>
=
s(rgb): <0.5 nan inf>
"""
    )
    case = load_iristest(fixture)[0]
    calls: list[tuple[str, dict[str, object]]] = []

    class IdentityResult:
        def apply_structured(self, input_array: StructuredVectorArray, *, rng_key: int):
            _ = rng_key
            return input_array

    def compile_identity(source: str, **settings: object):
        calls.append((source, settings))
        return IdentityResult()

    monkeypatch.setattr(iristest, "compile_transformer", compile_identity)
    run_iristest_case(case)

    assert calls == [
        (
            ":color:<I",
            {
                "environment": "color",
                "count_dtype": "int64",
                "value_dtype": "float64",
                "inexact_index_policy": "allow",
                "representative_read_policy": "allow",
                "nan_output_policy": "allow",
            },
        )
    ]

    class PerturbedResult:
        def apply_structured(self, input_array: StructuredVectorArray, *, rng_key: int):
            _ = rng_key
            values = input_array.values.copy()
            values[0, 0] = np.nextafter(at2(values, 0, 0), np.inf)
            return StructuredVectorArray(VectorArray(values, input_array.vector_space), input_array.division)

    monkeypatch.setattr(iristest, "compile_transformer", _constant_result(PerturbedResult()))
    with pytest.raises(AssertionError, match="vector result did not match"):
        run_iristest_case(case)


def test_outputs_and_multiple_errors_are_independent_alternatives(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    fixture = tmp_path / "alternatives.iristest"
    _ = fixture.write_text(
        """\
iristest: 1
environment: digits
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
        def __init__(self, code: str):
            super().__init__(code)
            self.code: str = code

    class IdentityResult:
        def apply_structured(self, input_array: StructuredVectorArray, *, rng_key: int):
            _ = rng_key
            return input_array

    class RuntimeErrorResult:
        def apply_structured(self, input_array: StructuredVectorArray, *, rng_key: int):
            _ = input_array, rng_key
            raise Diagnostic("RUNTIME_TWO")

    def raise_compile_error(_source: str, **_settings: object):
        raise Diagnostic("COMPILE_TWO")

    monkeypatch.setattr(iristest, "compile_transformer", raise_compile_error)
    run_iristest_case(case)

    monkeypatch.setattr(iristest, "compile_transformer", _constant_result(RuntimeErrorResult()))
    run_iristest_case(case)

    monkeypatch.setattr(iristest, "compile_transformer", _constant_result(IdentityResult()))
    run_iristest_case(case)


def test_bare_error_results_accept_any_error_at_their_stage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    fixture = tmp_path / "any_errors.iristest"
    _ = fixture.write_text(
        """\
iristest: 1
environment: digits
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

    def raise_compile_error(_source: str, **_settings: object):
        raise LookupError("any compile error is accepted")

    class RuntimeErrorResult:
        def apply_structured(self, input_array: StructuredVectorArray, *, rng_key: int):
            _ = input_array, rng_key
            raise ArithmeticError("any runtime error is accepted")

    monkeypatch.setattr(iristest, "compile_transformer", raise_compile_error)
    run_iristest_case(case)

    monkeypatch.setattr(iristest, "compile_transformer", _constant_result(RuntimeErrorResult()))
    run_iristest_case(case)


def test_error_result_accepts_exactly_one_code(tmp_path: Path):
    fixture = tmp_path / "multiple_codes.iristest"
    _ = fixture.write_text(
        """\
iristest: 1
environment: digits
settings: error_all count_dtype=int64 value_dtype=float64

<I
transformer
ten(abc): 123
=
compile_error: FIRST SECOND
"""
    )

    with pytest.raises(IrisTestSyntaxError, match="exactly one uppercase diagnostic code"):
        _ = load_iristest(fixture)
