from __future__ import annotations

from vir.core.base.meta import validate_instance

_OPEN_TO_CLOSE = {"(": ")", "[": "]", "{": "}"}
_CLOSERS = frozenset(_OPEN_TO_CLOSE.values())


class AmbiguousGroupingError(ValueError):
    code: str = "AMBIGUOUS_GROUPING"


class UnbalancedGroupingError(ValueError):
    code: str = "UNBALANCED_GROUPING"


def validate_grouping_delimiters(source: str) -> None:
    validate_instance(source, str, "source must be a string")
    stack: list[str] = []
    for character in source:
        if character in _OPEN_TO_CLOSE:
            stack.append(_OPEN_TO_CLOSE[character])
        elif character in _CLOSERS:
            if not stack or character != stack.pop():
                raise UnbalancedGroupingError(f"unmatched grouping delimiter {character!r}")
    if stack:
        raise UnbalancedGroupingError(f"grouping is missing closing delimiter {stack[-1]!r}")


def _matching_delimiter(source: str, start: int) -> int | None:
    stack: list[str] = []
    for position in range(start, len(source)):
        character = source[position]
        if character in _OPEN_TO_CLOSE:
            stack.append(_OPEN_TO_CLOSE[character])
        elif character in _CLOSERS:
            if not stack or character != stack.pop():
                return None
            if not stack:
                return position
    return None


def _complete_parenthesis_layers(source: str, start: int, stop: int) -> int:
    layers = 0
    while start < stop and source[start] == "(":
        closing = _matching_delimiter(source, start)
        if closing != stop - 1:
            break
        layers += 1
        start += 1
        stop -= 1
    return layers


def validate_grouping_ambiguity(source: str) -> None:
    validate_instance(source, str, "source must be a string")
    compact = "".join(source.split())
    for position, character in enumerate(compact):
        if character != "[":
            continue
        closing = _matching_delimiter(compact, position)
        if closing is None:
            continue
        if _complete_parenthesis_layers(compact, position + 1, closing) >= 2:
            raise AmbiguousGroupingError(
                "square grouping whose sole body is a depth-two-or-greater parenthesis grouping is ambiguous; "
                + "insert a brace grouping to select the intended layering"
            )
