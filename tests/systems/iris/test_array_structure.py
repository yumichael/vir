import math

import numpy as np
import pytest

from tori.systems.iris import (
    AmbiguousGroupingError,
    ArrayTextSyntaxError,
    AtomShape,
    Division,
    EntrySpan,
    ParenthesisGroupingFrame,
    UnbalancedGroupingError,
    format_array_structure,
    format_digits_entry,
    format_iris_float,
    parse_array_structure,
    parse_digits_entry,
    parse_iris_float,
    validate_grouping_ambiguity,
    validate_grouping_delimiters,
)


def test_entry_spans_cover_current_and_latent_atoms():
    shape = AtomShape(3, (AtomShape(2, (AtomShape(2),)), AtomShape(1)))
    division = Division.from_counts([1], [1], [3], atom_shapes=[shape])

    assert division.partition_entry_spans == (EntrySpan(0, 3),)
    assert division.segment_entry_spans == (EntrySpan(0, 3),)
    assert division.atom_entry_spans == (EntrySpan(0, 3),)
    assert division.latent_atom_entry_spans(1) == (EntrySpan(0, 2), EntrySpan(2, 3))
    assert division.latent_atom_entry_spans(2) == (EntrySpan(0, 2), EntrySpan(2, 3))


def test_distinct_empty_atoms_can_share_an_entry_span():
    division = Division.from_counts([1], [2], [0, 0])

    assert division.atom_entry_spans == (EntrySpan(0, 0), EntrySpan(0, 0))


def test_implicit_latent_tail_reaches_entries_and_then_repeats():
    shape = AtomShape(3)

    assert shape.atoms_at_depth(1) == (AtomShape(1), AtomShape(1), AtomShape(1))
    assert shape.atoms_at_depth(20) == (AtomShape(1), AtomShape(1), AtomShape(1))
    assert AtomShape(0).atoms_at_depth(20) == ()


def test_canonical_explicit_singleton_tail_normalizes_to_implicit():
    explicit = AtomShape(2, (AtomShape(1), AtomShape(1)))

    assert explicit == AtomShape(2)
    assert not explicit.has_explicit_latent_atomization


def test_atom_layout_congruence_ignores_segmentation_but_compares_latent_shape():
    shape = AtomShape(2, (AtomShape(2),))
    left = Division.from_counts([2], [1, 1], [2, 1], atom_shapes=[shape, AtomShape(1)])
    right = Division.from_counts([1], [2], [2, 1], atom_shapes=[shape, AtomShape(1)])
    different = Division.from_counts([1], [2], [2, 1])

    assert left.atom_layout_congruent(right)
    assert not left.atom_layout_congruent(different)
    assert left != right


def test_recursive_array_text_round_trips_ragged_latent_atomization():
    parsed = parse_array_structure("[({{{123 456}} {789}})]")

    assert parsed.entries == ("123", "456", "789")
    assert parsed.division.atom_count == 1
    assert parsed.division.atom_shapes[0].latent_atoms == (
        AtomShape(2, (AtomShape(2),)),
        AtomShape(1),
    )
    rendered = format_array_structure(parsed.entries, parsed.division)
    assert parse_array_structure(rendered) == parsed


def test_array_text_normalizes_redundant_singleton_children():
    parsed = parse_array_structure("[({{123} {456}})]")

    assert parsed.division.atom_shapes == (AtomShape(2),)
    assert format_array_structure(parsed.entries, parsed.division) == "[({123 456})]"


def test_array_text_rejects_mixed_entries_and_latent_atoms():
    with pytest.raises(ArrayTextSyntaxError, match="cannot be mixed"):
        parse_array_structure("[({{123} 456})]")


def test_array_text_preserves_distinct_empty_latent_atoms():
    parsed = parse_array_structure("[({{} {}})]")

    assert parsed.division.atom_shapes == (AtomShape(0, (AtomShape(0), AtomShape(0))),)
    assert format_array_structure(parsed.entries, parsed.division) == "[({{} {}})]"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1/3", 1 / 3),
        ("1/0", math.inf),
        ("1/0'", -math.inf),
        ("00", 0.0),
        (".5'", -0.5),
    ],
)
def test_array_text_parses_iris_float_notation(text, expected):
    assert parse_iris_float(text) == expected


def test_array_text_parses_and_formats_nan_canonically():
    assert math.isnan(parse_iris_float("0/0"))
    assert format_iris_float(math.nan) == "0/0"
    assert format_iris_float(math.inf) == "1/0"
    assert format_iris_float(-math.inf) == "1/0'"
    assert parse_iris_float(format_iris_float(3e-9)) == 3e-9


def test_digits_question_mark_is_an_exact_nan_coordinate():
    parsed = parse_digits_entry("1?3")

    assert parsed[0] == 1
    assert math.isnan(parsed[1])
    assert parsed[2] == 3
    assert format_digits_entry(parsed) == "1?3"
    assert format_digits_entry((math.nan, math.nan, math.nan)) == "???"


def test_depth_one_parenthesis_round_trip_preserves_segmentation():
    division = Division.from_counts([2], [2, 1], [1, 2, 1])
    frame = ParenthesisGroupingFrame.enter(division, 1)

    assert frame.body_division is not None
    assert frame.body_division.partition_count == 2
    assert frame.exit() == division


def test_grouping_exit_preserves_each_promoted_units_entry_count():
    division = Division.from_counts([2], [1, 1], [1, 2])
    frame = ParenthesisGroupingFrame.enter(division, 1)
    body_with_shifted_partition_lengths = Division.from_counts([1, 1], [1, 1], [2, 1])

    with pytest.raises(ValueError, match="promoted unit 0 contain 2 entries; expected 1"):
        frame.exit(body_with_shifted_partition_lengths)


def test_depth_two_parenthesis_reencapsulates_reordered_latent_atoms():
    first = AtomShape(2, (AtomShape(2),))
    second = AtomShape(1)
    source = Division.from_counts([1], [1], [3], atom_shapes=[AtomShape(3, (first, second))])
    frame = ParenthesisGroupingFrame.enter(source, 2)
    body = Division.from_counts([1], [2], [1, 2], atom_shapes=[second, first])

    result = frame.exit(body)

    assert result.atom_shapes == (AtomShape(3, (second, first)),)


def test_depth_two_parenthesis_can_make_the_result_incongruent():
    first = AtomShape(2, (AtomShape(2),))
    second = AtomShape(1)
    source = Division.from_counts([1], [1], [3], atom_shapes=[AtomShape(3, (first, second))])
    frame = ParenthesisGroupingFrame.enter(source, 2)
    blocked_body = Division.from_counts([2], [1, 1], [2, 1], atom_shapes=[first, second])

    result = frame.exit(blocked_body)

    assert result.atom_count == 2
    assert np.array_equal(result.atom_entry_offsets, np.array([0, 2, 3]))
    assert not source.atom_layout_congruent(result)


def test_piecewise_partitions_reencapsulate_as_separate_atoms():
    source = Division.from_counts([1], [1], [3])
    frame = ParenthesisGroupingFrame.enter(source, 2)
    piecewise_body = Division.from_counts([1, 1], [1, 2], [1, 1, 1])

    result = frame.exit(piecewise_body, partitions_per_target=[2])

    assert result.atom_count == 2
    assert np.array_equal(result.atom_entry_offsets, np.array([0, 1, 3]))


def test_arbitrary_parenthesis_depth_uses_the_implicit_tail():
    source = Division.from_counts([1], [1], [3])

    frame = ParenthesisGroupingFrame.enter(source, 12)

    assert frame.body_division is not None
    assert frame.body_division.partition_count == 3
    assert frame.exit() == source


def test_nested_parenthesis_depths_compose_with_one_shared_level():
    source = Division.from_counts(
        [1],
        [1],
        [3],
        atom_shapes=[AtomShape(3, (AtomShape(2, (AtomShape(2),)), AtomShape(1)))],
    )

    direct = ParenthesisGroupingFrame.enter(source, 3)
    outer = ParenthesisGroupingFrame.enter(source, 2)
    assert outer.body_division is not None
    nested = ParenthesisGroupingFrame.enter(outer.body_division, 2)

    assert nested.body_division == direct.body_division


def test_deeper_parenthesis_skips_empty_implicit_tail_branches():
    source = Division.from_counts([1], [1], [0], atom_shapes=[AtomShape(0)])
    frame = ParenthesisGroupingFrame.enter(source, 3)

    assert frame.body_division is None
    assert frame.exit() == source


@pytest.mark.parametrize("source", ["[((E))]", "[(((E)))]", "[((((E))))]"])
def test_exact_square_parenthesis_dual_parse_is_rejected(source):
    with pytest.raises(AmbiguousGroupingError, match="ambiguous"):
        validate_grouping_ambiguity(source)


@pytest.mark.parametrize(
    "source",
    ["[((E))F]", "[((E))+F]", "[((A))+((B))]", "[((E)F)]", "[{((E))}]", "[({(E)})]"],
)
def test_nonambiguous_square_parenthesis_combinations_are_allowed(source):
    validate_grouping_ambiguity(source)


def test_incomplete_grouping_is_reported_as_unbalanced_not_ambiguous():
    with pytest.raises(UnbalancedGroupingError, match="missing closing delimiter"):
        validate_grouping_delimiters("[((((E))))")
