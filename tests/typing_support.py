"""Typing boundaries for tests that deliberately exercise runtime validation."""

from collections.abc import Callable


def runtime_checked[R](function: Callable[..., R]) -> Callable[..., R]:
    """Allow deliberately invalid inputs while preserving the callable's result type."""
    return function
