import numpy as np
import pytest

from vir.systems.iris import (
    CompileKind,
    CompileSettings,
    DigitsDomain,
    Division,
    StructuredVectorArray,
    VectorArray,
    compile_transformer,
)


def test_vector_array_accepts_noncontiguous_input():
    backing = np.arange(30, dtype=np.float64).reshape(10, 3)
    values = backing[::2]

    array = VectorArray(values, DigitsDomain.VectorSpace.TEN)

    assert len(array) == 5
    assert not array.values.flags.c_contiguous
    assert np.shares_memory(array.values, backing)


def test_vector_array_rejects_wrong_vector_dimension():
    with pytest.raises(ValueError, match="requires 3"):
        _ = VectorArray(np.empty((4, 2), dtype=np.float64), DigitsDomain.VectorSpace.TEN)


def test_division_from_counts_preserves_empty_and_multi_entry_atoms():
    division = Division.from_counts(
        segments_per_partition=[2, 1],
        atoms_per_segment=[1, 0, 1],
        entries_per_atom=[0, 3],
    )

    assert division.partition_count == 2
    assert division.segment_count == 3
    assert division.atom_count == 2
    assert division.entry_count == 3
    assert division == Division(
        np.array([0, 2, 3]),
        np.array([0, 1, 1, 2]),
        np.array([0, 0, 3]),
    )


def test_division_owns_readonly_offsets():
    partition_offsets = np.array([0, 1], dtype=np.int64)
    division = Division(
        partition_offsets,
        np.array([0, 1], dtype=np.int64),
        np.array([0, 2], dtype=np.int64),
    )
    partition_offsets[1] = 0

    assert division.partition_count == 1
    assert not division.partition_segment_offsets.flags.writeable


def test_structured_vector_array_requires_matching_entry_count():
    array = VectorArray(np.empty((2, 3), dtype=np.float64), DigitsDomain.VectorSpace.TEN)

    with pytest.raises(ValueError, match="division contains 3 entries"):
        _ = StructuredVectorArray(array, Division.default(3))


def test_compile_settings_use_mode_specific_defaults():
    transformer = CompileSettings.create(CompileKind.TRANSFORMER)
    permuter = CompileSettings.create(CompileKind.PERMUTER)

    assert transformer.nan_output_policy == "error"
    assert permuter.nan_output_policy is None


def test_compile_entry_points_accept_separate_environment_identifiers():
    result = compile_transformer("<I", environment="digits")

    assert result.source == "<I"
    assert result.environment == "digits"
    assert result.accepted_input_vector_spaces == frozenset(DigitsDomain.VectorSpace)

    with pytest.raises(ValueError, match="without whitespace"):
        _ = compile_transformer("<I", environment=" digits ")
