from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import ClassVar, SupportsInt, cast, override

import numpy as np
from numpy.typing import DTypeLike

from vir.core.base.meta import validate_instance
from vir.core.base.numeric_types import Matrix, StandardFloat, StandardInt, Vector, at1, iter_scalars
from vir.systems.iris.contracts import VectorSpaceTag

type CountArray = Vector[StandardInt]
type ValueArray = Matrix[np.float16 | StandardFloat | np.longdouble]

_COUNT_DTYPES = frozenset((np.dtype(np.int32), np.dtype(np.int64)))


def _normalize_count_dtype(count_dtype: DTypeLike) -> np.dtype[StandardInt]:
    dtype = np.dtype(count_dtype)
    if dtype not in _COUNT_DTYPES:
        raise TypeError(f"count_dtype must be int32 or int64, got {dtype}")
    # Membership above validates the supported scalar family.
    return cast(np.dtype[StandardInt], dtype)


def _as_count_array(value: CountArray, name: str) -> CountArray:
    array = np.asarray(value)
    if array.ndim != 1:
        raise ValueError(f"{name} must be one-dimensional")
    _normalize_count_dtype(array.dtype)
    return array


def validate_nonnegative_int(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise TypeError(f"{name} must be an integer")
    result = int(cast(SupportsInt, value))
    if result < 0:
        raise ValueError(f"{name} must be nonnegative")
    return result


def _counts_to_offsets(counts: Sequence[int], dtype: np.dtype[StandardInt], name: str) -> CountArray:
    maximum = int(np.iinfo(dtype).max)
    offsets = np.empty(len(counts) + 1, dtype=dtype)
    offsets[0] = 0
    total = 0
    for i, count in enumerate(counts):
        total += validate_nonnegative_int(count, f"{name}[{i}]")
        if total > maximum:
            raise OverflowError(f"{name} total is not representable by {dtype}")
        offsets[i + 1] = total
    return offsets


@dataclass(frozen=True, slots=True, order=True)
class EntrySpan:
    start: int
    stop: int

    def __post_init__(self) -> None:
        start = validate_nonnegative_int(self.start, "start")
        stop = validate_nonnegative_int(self.stop, "stop")
        if stop < start:
            raise ValueError("entry span stop must not precede start")
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "stop", stop)

    def __len__(self) -> int:
        return self.stop - self.start


@dataclass(frozen=True, slots=True)
class AtomShape:
    entry_count: int
    latent_atoms: tuple[AtomShape, ...] | None = None

    def __post_init__(self) -> None:
        entry_count = validate_nonnegative_int(self.entry_count, "entry_count")
        object.__setattr__(self, "entry_count", entry_count)
        if self.latent_atoms is None:
            return

        latent_atoms = tuple(self.latent_atoms)
        for atom in latent_atoms:
            validate_instance(atom, AtomShape, "latent_atoms must contain only AtomShape values")
        if sum(atom.entry_count for atom in latent_atoms) != entry_count:
            raise ValueError("latent atom entry counts must sum to their parent atom entry count")

        is_canonical = len(latent_atoms) == entry_count and all(
            atom.entry_count == 1 and atom.latent_atoms is None for atom in latent_atoms
        )
        object.__setattr__(self, "latent_atoms", None if is_canonical else latent_atoms)

    @property
    def has_explicit_latent_atomization(self) -> bool:
        return self.latent_atoms is not None

    def atoms_at_depth(self, depth: int) -> tuple[AtomShape, ...]:
        depth = validate_nonnegative_int(depth, "depth")
        if depth == 0:
            return (self,)
        return tuple(
            descendant for atom in self.effective_latent_atoms for descendant in atom.atoms_at_depth(depth - 1)
        )

    def entry_spans(self, depth: int, *, start: int = 0) -> tuple[EntrySpan, ...]:
        start = validate_nonnegative_int(start, "start")
        atoms = self.atoms_at_depth(depth)
        spans: list[EntrySpan] = []
        position = start
        for atom in atoms:
            spans.append(EntrySpan(position, position + atom.entry_count))
            position += atom.entry_count
        return tuple(spans)

    @property
    def effective_latent_atoms(self) -> tuple[AtomShape, ...]:
        if self.latent_atoms is not None:
            return self.latent_atoms
        return () if self.entry_count == 0 else tuple(AtomShape(1) for _ in range(self.entry_count))


@dataclass(frozen=True, slots=True)
class VectorArray:
    values: ValueArray
    vector_space: VectorSpaceTag

    def __post_init__(self) -> None:
        validate_instance(self.values, np.ndarray, "values must be a NumPy array")
        if self.values.ndim != 2:
            raise ValueError("values must have shape (entry_count, vector_space.dimension_count)")
        if not np.issubdtype(self.values.dtype, np.floating):
            raise TypeError(f"values must have a floating dtype, got {self.values.dtype}")
        validate_instance(self.vector_space, VectorSpaceTag, "vector_space must satisfy VectorSpaceTag")
        if self.values.shape[1] != self.vector_space.dimension_count:
            raise ValueError(
                f"values have dimension {self.values.shape[1]}, "
                f"but {self.vector_space.source_name} requires {self.vector_space.dimension_count}"
            )

    def __len__(self) -> int:
        return len(self.values)


@dataclass(frozen=True, slots=True, eq=False)
class Division:
    partition_segment_offsets: CountArray
    segment_atom_offsets: CountArray
    atom_entry_offsets: CountArray
    atom_shapes: tuple[AtomShape, ...] | None = None

    __hash__: ClassVar[None] = None  # pyright: ignore[reportIncompatibleMethodOverride] -- Equality compares NumPy arrays; instances are intentionally unhashable.

    def __post_init__(self) -> None:
        arrays = (
            _as_count_array(self.partition_segment_offsets, "partition_segment_offsets"),
            _as_count_array(self.segment_atom_offsets, "segment_atom_offsets"),
            _as_count_array(self.atom_entry_offsets, "atom_entry_offsets"),
        )
        dtype = arrays[0].dtype
        if any(array.dtype != dtype for array in arrays[1:]):
            raise TypeError("all division offset arrays must have the same count_dtype")

        ps, sa, ae = arrays
        if len(ps) < 2:
            raise ValueError("division must contain at least one partition")
        if len(sa) < 1 or len(ae) < 1:
            raise ValueError("division offset arrays must begin with 0")

        for array, name in zip(
            arrays,
            ("partition_segment_offsets", "segment_atom_offsets", "atom_entry_offsets"),
            strict=True,
        ):
            if int(at1(array, 0)) != 0:
                raise ValueError(f"{name} must begin with 0")
            if np.any(array < 0):
                raise ValueError(f"{name} cannot contain negative offsets")
            if np.any(array[1:] < array[:-1]):
                raise ValueError(f"{name} must be nondecreasing")

        if np.any(np.equal(ps[1:], ps[:-1])):
            raise ValueError("every partition must contain at least one segment")
        if int(at1(ps, -1)) != len(sa) - 1:
            raise ValueError("partition_segment_offsets must end at the segment count")
        if int(at1(sa, -1)) != len(ae) - 1:
            raise ValueError("segment_atom_offsets must end at the atom count")

        owned_arrays = tuple(np.array(array, copy=True) for array in arrays)
        for array in owned_arrays:
            array.flags.writeable = False
        object.__setattr__(self, "partition_segment_offsets", owned_arrays[0])
        object.__setattr__(self, "segment_atom_offsets", owned_arrays[1])
        object.__setattr__(self, "atom_entry_offsets", owned_arrays[2])

        if self.atom_shapes is None:
            atom_shapes = tuple(AtomShape(int(stop - start)) for start, stop in pairwise(iter_scalars(ae)))
        else:
            atom_shapes = tuple(self.atom_shapes)
            for atom in atom_shapes:
                validate_instance(atom, AtomShape, "atom_shapes must contain only AtomShape values")
            if len(atom_shapes) != len(ae) - 1:
                raise ValueError("atom_shapes must contain one shape per current atom")
            for i, (shape, start, stop) in enumerate(
                zip(atom_shapes, iter_scalars(ae[:-1]), iter_scalars(ae[1:]), strict=True)
            ):
                if shape.entry_count != int(stop - start):
                    raise ValueError(f"atom_shapes[{i}] does not match atom_entry_offsets")
        object.__setattr__(self, "atom_shapes", atom_shapes)

    @classmethod
    def default(cls, entry_count: int, *, count_dtype: DTypeLike = np.int64) -> Division:
        entry_count = validate_nonnegative_int(entry_count, "entry_count")
        dtype = _normalize_count_dtype(count_dtype)
        if entry_count > int(np.iinfo(dtype).max):
            raise OverflowError(f"entry_count is not representable by {dtype}")
        return cls(
            np.array([0, 1], dtype=dtype),
            np.array([0, entry_count], dtype=dtype),
            np.arange(entry_count + 1, dtype=dtype),
        )

    @classmethod
    def from_counts(
        cls,
        segments_per_partition: Sequence[int],
        atoms_per_segment: Sequence[int],
        entries_per_atom: Sequence[int],
        *,
        atom_shapes: Sequence[AtomShape] | None = None,
        count_dtype: DTypeLike = np.int64,
    ) -> Division:
        if len(segments_per_partition) == 0:
            raise ValueError("segments_per_partition must contain at least one partition")
        dtype = _normalize_count_dtype(count_dtype)
        ps = _counts_to_offsets(segments_per_partition, dtype, "segments_per_partition")
        sa = _counts_to_offsets(atoms_per_segment, dtype, "atoms_per_segment")
        ae = _counts_to_offsets(entries_per_atom, dtype, "entries_per_atom")
        if np.any(np.equal(ps[1:], ps[:-1])):
            raise ValueError("every partition must contain at least one segment")
        if int(at1(ps, -1)) != len(atoms_per_segment):
            raise ValueError("segments_per_partition does not match atoms_per_segment")
        if int(at1(sa, -1)) != len(entries_per_atom):
            raise ValueError("atoms_per_segment does not match entries_per_atom")
        return cls(ps, sa, ae, None if atom_shapes is None else tuple(atom_shapes))

    @property
    def partition_count(self) -> int:
        return len(self.partition_segment_offsets) - 1

    @property
    def segment_count(self) -> int:
        return len(self.segment_atom_offsets) - 1

    @property
    def atom_count(self) -> int:
        return len(self.atom_entry_offsets) - 1

    @property
    def entry_count(self) -> int:
        return int(at1(self.atom_entry_offsets, -1))

    @property
    def count_dtype(self) -> np.dtype[StandardInt]:
        return self.partition_segment_offsets.dtype

    @property
    def partition_entry_spans(self) -> tuple[EntrySpan, ...]:
        return tuple(
            EntrySpan(
                int(at1(self.atom_entry_offsets, at1(self.segment_atom_offsets, start))),
                int(at1(self.atom_entry_offsets, at1(self.segment_atom_offsets, stop))),
            )
            for start, stop in zip(
                iter_scalars(self.partition_segment_offsets[:-1]),
                iter_scalars(self.partition_segment_offsets[1:]),
                strict=True,
            )
        )

    @property
    def segment_entry_spans(self) -> tuple[EntrySpan, ...]:
        return tuple(
            EntrySpan(
                int(at1(self.atom_entry_offsets, start)),
                int(at1(self.atom_entry_offsets, stop)),
            )
            for start, stop in zip(
                iter_scalars(self.segment_atom_offsets[:-1]), iter_scalars(self.segment_atom_offsets[1:]), strict=True
            )
        )

    @property
    def atom_entry_spans(self) -> tuple[EntrySpan, ...]:
        return tuple(
            EntrySpan(int(start), int(stop))
            for start, stop in zip(
                iter_scalars(self.atom_entry_offsets[:-1]), iter_scalars(self.atom_entry_offsets[1:]), strict=True
            )
        )

    def latent_atom_entry_spans(self, depth: int) -> tuple[EntrySpan, ...]:
        depth = validate_nonnegative_int(depth, "depth")
        spans: list[EntrySpan] = []
        assert self.atom_shapes is not None
        for shape, atom_span in zip(self.atom_shapes, self.atom_entry_spans, strict=True):
            spans.extend(shape.entry_spans(depth, start=atom_span.start))
        return tuple(spans)

    def atom_layout_congruent(self, other: object) -> bool:
        if not isinstance(other, Division) or self.partition_count != other.partition_count:
            return False
        if self.partition_entry_spans != other.partition_entry_spans:
            return False
        for self_partition, other_partition in zip(
            self._partition_atom_shapes(),
            other._partition_atom_shapes(),
            strict=True,
        ):
            if self_partition != other_partition:
                return False
        return True

    def _partition_atom_shapes(self) -> tuple[tuple[AtomShape, ...], ...]:
        assert self.atom_shapes is not None
        result: list[tuple[AtomShape, ...]] = []
        for segment_start, segment_stop in zip(
            iter_scalars(self.partition_segment_offsets[:-1]),
            iter_scalars(self.partition_segment_offsets[1:]),
            strict=True,
        ):
            atom_start = int(at1(self.segment_atom_offsets, segment_start))
            atom_stop = int(at1(self.segment_atom_offsets, segment_stop))
            result.append(self.atom_shapes[atom_start:atom_stop])
        return tuple(result)

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Division):
            return NotImplemented
        return (
            np.array_equal(self.partition_segment_offsets, other.partition_segment_offsets)
            and np.array_equal(self.segment_atom_offsets, other.segment_atom_offsets)
            and np.array_equal(self.atom_entry_offsets, other.atom_entry_offsets)
            and self.atom_shapes == other.atom_shapes
        )


@dataclass(frozen=True, slots=True)
class StructuredVectorArray:
    array: VectorArray
    division: Division

    def __post_init__(self) -> None:
        if self.division.entry_count != len(self.array):
            raise ValueError(
                f"division contains {self.division.entry_count} entries, but vector array contains {len(self.array)}"
            )

    @property
    def values(self) -> ValueArray:
        return self.array.values

    @property
    def vector_space(self) -> VectorSpaceTag:
        return self.array.vector_space

    def __len__(self) -> int:
        return len(self.array)
