from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import cast

from vir.core.base.meta import validate_instance
from vir.core.base.numeric_types import StandardInt, Vector, at1, iter_scalars
from vir.systems.iris.arrays import AtomShape, Division, validate_nonnegative_int


def _targets_below(atom: AtomShape, depth: int) -> tuple[AtomShape, ...]:
    if depth == 0:
        return (atom,)
    return tuple(target for child in atom.effective_latent_atoms for target in _targets_below(child, depth - 1))


def _segment_atom_shapes(division: Division, segment_index: int) -> tuple[AtomShape, ...]:
    start = int(at1(division.segment_atom_offsets, segment_index))
    stop = int(at1(division.segment_atom_offsets, segment_index + 1))
    assert division.atom_shapes is not None
    return division.atom_shapes[start:stop]


def _replacement_atoms(
    body: Division,
    partition_counts: Sequence[int],
) -> tuple[tuple[AtomShape, ...], ...]:
    result: list[tuple[AtomShape, ...]] = []
    body_partition = 0
    for partition_count in partition_counts:
        replacements: list[AtomShape] = []
        for partition_index in range(body_partition, body_partition + partition_count):
            segment_start = int(at1(body.partition_segment_offsets, partition_index))
            segment_stop = int(at1(body.partition_segment_offsets, partition_index + 1))
            for segment_index in range(segment_start, segment_stop):
                atoms = _segment_atom_shapes(body, segment_index)
                replacements.append(AtomShape(sum(atom.entry_count for atom in atoms), atoms))
        result.append(tuple(replacements))
        body_partition += partition_count
    return tuple(result)


def _validate_promoted_unit_entry_counts(
    body: Division,
    partition_counts: Sequence[int],
    target_entry_counts: Sequence[int],
) -> None:
    body_partition = 0
    for target_index, (partition_count, expected_entries) in enumerate(
        zip(partition_counts, target_entry_counts, strict=True)
    ):
        actual_entries = sum(
            len(body.partition_entry_spans[partition_index])
            for partition_index in range(body_partition, body_partition + partition_count)
        )
        if actual_entries != expected_entries:
            raise ValueError(
                f"body partitions for promoted unit {target_index} contain {actual_entries} entries; "
                f"expected {expected_entries}"
            )
        body_partition += partition_count


def _rebuild_below(
    atom: AtomShape,
    depth: int,
    replacements: Iterator[tuple[AtomShape, ...]],
) -> tuple[AtomShape, ...]:
    if depth == 0:
        return next(replacements)
    if not atom.effective_latent_atoms:
        return (atom,)
    children = tuple(
        replacement
        for child in atom.effective_latent_atoms
        for replacement in _rebuild_below(child, depth - 1, replacements)
    )
    return (AtomShape(atom.entry_count, children),)


@dataclass(frozen=True, slots=True)
class ParenthesisGroupingFrame:
    source_division: Division
    depth: int
    body_division: Division | None
    target_entry_counts: tuple[int, ...]

    @classmethod
    def enter(cls, division: Division, depth: int) -> ParenthesisGroupingFrame:
        validate_instance(division, Division, "division must be a Division")
        depth = validate_nonnegative_int(depth, "depth")
        if depth == 0:
            raise ValueError("parenthesis grouping depth must be positive")

        if depth == 1:
            target_groups = tuple(_segment_atom_shapes(division, i) for i in range(division.segment_count))
            target_entry_counts = tuple(sum(atom.entry_count for atom in group) for group in target_groups)
        else:
            target_depth = depth - 2
            assert division.atom_shapes is not None
            targets = tuple(target for atom in division.atom_shapes for target in _targets_below(atom, target_depth))
            target_groups = tuple(target.effective_latent_atoms for target in targets)
            target_entry_counts = tuple(target.entry_count for target in targets)
        if not target_groups:
            return cls(division, depth, None, target_entry_counts)

        body_atoms = tuple(atom for group in target_groups for atom in group)
        atoms_per_target = tuple(len(group) for group in target_groups)
        body_division = Division.from_counts(
            [1] * len(target_groups),
            atoms_per_target,
            [atom.entry_count for atom in body_atoms],
            atom_shapes=body_atoms,
            count_dtype=division.count_dtype,
        )
        return cls(division, depth, body_division, target_entry_counts)

    def exit(
        self,
        body_division: Division | None = None,
        *,
        partitions_per_target: Sequence[int] | None = None,
    ) -> Division:
        if self.body_division is None:
            if body_division is not None:
                raise ValueError("a grouping with no promoted units has no body division")
            return self.source_division

        if body_division is None:
            body_division = self.body_division
        validate_instance(body_division, Division, "body_division must be a Division")
        if body_division.entry_count != self.source_division.entry_count:
            raise ValueError("grouping body must preserve the source entry count")

        target_count = len(self.target_entry_counts)
        if partitions_per_target is None:
            partition_counts = (1,) * target_count
        else:
            partition_counts = tuple(
                validate_nonnegative_int(count, f"partitions_per_target[{i}]")
                for i, count in enumerate(partitions_per_target)
            )
            if any(count == 0 for count in partition_counts):
                raise ValueError("every promoted unit must retain at least one body partition")
        if len(partition_counts) != target_count:
            raise ValueError("partitions_per_target must contain one count per promoted unit")
        if sum(partition_counts) != body_division.partition_count:
            raise ValueError("partitions_per_target must sum to the body partition count")

        _validate_promoted_unit_entry_counts(body_division, partition_counts, self.target_entry_counts)

        if self.depth == 1:
            return self._exit_segments(body_division, partition_counts)

        replacements = _replacement_atoms(body_division, partition_counts)
        if self.depth == 2:
            return self._exit_current_atoms(replacements)
        return self._exit_latent_atoms(replacements)

    def _exit_segments(self, body: Division, partition_counts: Sequence[int]) -> Division:
        output_segments: list[tuple[AtomShape, ...]] = []
        segments_per_partition: list[int] = []
        target_index = 0
        body_partition = 0
        for source_segment_start, source_segment_stop in zip(
            iter_scalars(self.source_division.partition_segment_offsets[:-1]),
            iter_scalars(self.source_division.partition_segment_offsets[1:]),
            strict=True,
        ):
            output_segment_start = len(output_segments)
            for _ in range(int(source_segment_start), int(source_segment_stop)):
                partition_count = partition_counts[target_index]
                for partition_index in range(body_partition, body_partition + partition_count):
                    segment_start = int(at1(body.partition_segment_offsets, partition_index))
                    segment_stop = int(at1(body.partition_segment_offsets, partition_index + 1))
                    output_segments.extend(_segment_atom_shapes(body, i) for i in range(segment_start, segment_stop))
                target_index += 1
                body_partition += partition_count
            segments_per_partition.append(len(output_segments) - output_segment_start)

        atom_shapes = tuple(atom for segment in output_segments for atom in segment)
        return Division.from_counts(
            segments_per_partition,
            [len(segment) for segment in output_segments],
            [atom.entry_count for atom in atom_shapes],
            atom_shapes=atom_shapes,
            count_dtype=self.source_division.count_dtype,
        )

    def _exit_current_atoms(self, replacements: Sequence[tuple[AtomShape, ...]]) -> Division:
        output_segments: list[tuple[AtomShape, ...]] = []
        replacement_index = 0
        for segment_index in range(self.source_division.segment_count):
            atom_start = int(at1(self.source_division.segment_atom_offsets, segment_index))
            atom_stop = int(at1(self.source_division.segment_atom_offsets, segment_index + 1))
            segment: list[AtomShape] = []
            for _ in range(atom_start, atom_stop):
                segment.extend(replacements[replacement_index])
                replacement_index += 1
            output_segments.append(tuple(segment))

        if replacement_index != len(replacements):
            raise AssertionError("unused current-atom grouping replacements")

        atom_shapes = tuple(atom for segment in output_segments for atom in segment)
        return Division.from_counts(
            [
                int(value)
                for value in iter_scalars(
                    cast(
                        Vector[StandardInt],
                        self.source_division.partition_segment_offsets[1:]
                        - self.source_division.partition_segment_offsets[:-1],
                    )
                )
            ],
            [len(segment) for segment in output_segments],
            [atom.entry_count for atom in atom_shapes],
            atom_shapes=atom_shapes,
            count_dtype=self.source_division.count_dtype,
        )

    def _exit_latent_atoms(self, replacements: Sequence[tuple[AtomShape, ...]]) -> Division:
        assert self.source_division.atom_shapes is not None
        replacement_iterator = iter(replacements)
        depth_below_current = self.depth - 2
        atom_shapes = tuple(
            rebuilt
            for atom in self.source_division.atom_shapes
            for rebuilt in _rebuild_below(atom, depth_below_current, replacement_iterator)
        )
        try:
            next(replacement_iterator)
        except StopIteration:
            pass
        else:
            raise AssertionError("unused latent grouping replacements")
        return Division(
            self.source_division.partition_segment_offsets,
            self.source_division.segment_atom_offsets,
            self.source_division.atom_entry_offsets,
            atom_shapes,
        )
