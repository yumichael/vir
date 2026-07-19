from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, ClassVar

import numpy as np
from numpy.typing import DTypeLike, NDArray

from tori.systems.iris.domains import VectorSpaceTag

type CountArray = NDArray[np.signedinteger[Any]]
type ValueArray = NDArray[np.floating[Any]]

_COUNT_DTYPES = frozenset((np.dtype(np.int32), np.dtype(np.int64)))


def _normalize_count_dtype(count_dtype: DTypeLike) -> np.dtype[Any]:
    dtype = np.dtype(count_dtype)
    if dtype not in _COUNT_DTYPES:
        raise TypeError(f"count_dtype must be int32 or int64, got {dtype}")
    return dtype


def _as_count_array(value: CountArray, name: str) -> CountArray:
    array = np.asarray(value)
    if array.ndim != 1:
        raise ValueError(f"{name} must be one-dimensional")
    _normalize_count_dtype(array.dtype)
    return array


def _validate_nonnegative_int(value: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise TypeError(f"{name} must be an integer")
    result = int(value)
    if result < 0:
        raise ValueError(f"{name} must be nonnegative")
    return result


def _counts_to_offsets(counts: Sequence[int], dtype: np.dtype[Any], name: str) -> CountArray:
    maximum = int(np.iinfo(dtype).max)
    offsets = np.empty(len(counts) + 1, dtype=dtype)
    offsets[0] = 0
    total = 0
    for i, count in enumerate(counts):
        total += _validate_nonnegative_int(count, f"{name}[{i}]")
        if total > maximum:
            raise OverflowError(f"{name} total is not representable by {dtype}")
        offsets[i + 1] = total
    return offsets


@dataclass(frozen=True, slots=True)
class VectorArray:
    values: ValueArray
    vector_space: VectorSpaceTag

    def __post_init__(self) -> None:
        if not isinstance(self.values, np.ndarray):
            raise TypeError("values must be a NumPy array")
        if self.values.ndim != 2:
            raise ValueError("values must have shape (entry_count, vector_space.dimension_count)")
        if not np.issubdtype(self.values.dtype, np.floating):
            raise TypeError(f"values must have a floating dtype, got {self.values.dtype}")
        if not isinstance(self.vector_space, VectorSpaceTag):
            raise TypeError("vector_space must satisfy VectorSpaceTag")
        if self.values.shape[1] != self.vector_space.dimension_count:
            raise ValueError(
                f"values have dimension {self.values.shape[1]}, "
                f"but {self.vector_space.source_name} requires {self.vector_space.dimension_count}"
            )

    def __len__(self) -> int:
        return self.values.shape[0]


@dataclass(frozen=True, slots=True, eq=False)
class Division:
    partition_segment_offsets: CountArray
    segment_atom_offsets: CountArray
    atom_entry_offsets: CountArray

    __hash__: ClassVar[None] = None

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
            if int(array[0]) != 0:
                raise ValueError(f"{name} must begin with 0")
            if np.any(array < 0):
                raise ValueError(f"{name} cannot contain negative offsets")
            if np.any(array[1:] < array[:-1]):
                raise ValueError(f"{name} must be nondecreasing")

        if np.any(ps[1:] == ps[:-1]):
            raise ValueError("every partition must contain at least one segment")
        if int(ps[-1]) != len(sa) - 1:
            raise ValueError("partition_segment_offsets must end at the segment count")
        if int(sa[-1]) != len(ae) - 1:
            raise ValueError("segment_atom_offsets must end at the atom count")

        owned_arrays = tuple(np.array(array, copy=True) for array in arrays)
        for array in owned_arrays:
            array.flags.writeable = False
        object.__setattr__(self, "partition_segment_offsets", owned_arrays[0])
        object.__setattr__(self, "segment_atom_offsets", owned_arrays[1])
        object.__setattr__(self, "atom_entry_offsets", owned_arrays[2])

    @classmethod
    def default(cls, entry_count: int, *, count_dtype: DTypeLike = np.int64) -> "Division":
        entry_count = _validate_nonnegative_int(entry_count, "entry_count")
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
        count_dtype: DTypeLike = np.int64,
    ) -> "Division":
        if len(segments_per_partition) == 0:
            raise ValueError("segments_per_partition must contain at least one partition")
        dtype = _normalize_count_dtype(count_dtype)
        ps = _counts_to_offsets(segments_per_partition, dtype, "segments_per_partition")
        sa = _counts_to_offsets(atoms_per_segment, dtype, "atoms_per_segment")
        ae = _counts_to_offsets(entries_per_atom, dtype, "entries_per_atom")
        if np.any(ps[1:] == ps[:-1]):
            raise ValueError("every partition must contain at least one segment")
        if int(ps[-1]) != len(atoms_per_segment):
            raise ValueError("segments_per_partition does not match atoms_per_segment")
        if int(sa[-1]) != len(entries_per_atom):
            raise ValueError("atoms_per_segment does not match entries_per_atom")
        return cls(ps, sa, ae)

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
        return int(self.atom_entry_offsets[-1])

    @property
    def count_dtype(self) -> np.dtype[Any]:
        return self.partition_segment_offsets.dtype

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Division):
            return NotImplemented
        return (
            np.array_equal(self.partition_segment_offsets, other.partition_segment_offsets)
            and np.array_equal(self.segment_atom_offsets, other.segment_atom_offsets)
            and np.array_equal(self.atom_entry_offsets, other.atom_entry_offsets)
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
