"""Shared Iris domain contracts."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class VectorSpaceTag(Protocol):
    @property
    def source_name(self) -> str: ...

    @property
    def dimension_count(self) -> int: ...
