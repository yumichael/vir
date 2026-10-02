from __future__ import annotations

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Never

import numpy as np
from numpy.typing import DTypeLike

from vir.core.base.meta import validate_instance
from vir.core.base.numeric_types import at1
from vir.systems.iris.arrays import AtomShape, Division

_TOKEN_RE = re.compile(r"<[^<>]*>|\[|\]|\(|\)|\{|\}|[^\s\[\](){}]+")
_IRIS_NUMBER_RE = re.compile(r"(?P<number>(?:\d+(?:\.\d+)?|\.\d+|\d+/\d+))(?P<primes>'*)")
_TAGGED_ARRAY_RE = re.compile(
    r"^(?::(?P<environment>[^:\s]+):)?"
    + r"(?P<vector_space>[A-Za-z]+)\((?P<coord_system>[a-z]+)\):"
    + r"(?P<structure>[\s\S]*)$"
)
_ENVIRONMENT_RE = re.compile(r"[^:\s]+")
_VECTOR_SPACE_RE = re.compile(r"[A-Za-z]+")
_COORD_SYSTEM_RE = re.compile(r"[a-z]+")


class ArrayTextSyntaxError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ParsedArrayStructure:
    entries: tuple[str, ...]
    division: Division


@dataclass(frozen=True, slots=True)
class ParsedTaggedArray:
    environment: str | None
    vector_space: str
    coord_system: str
    entries: tuple[str, ...]
    division: Division


@dataclass(frozen=True, slots=True)
class _TextAtom:
    entries: tuple[str, ...] = ()
    latent_atoms: tuple[_TextAtom, ...] | None = None

    @property
    def flattened_entries(self) -> tuple[str, ...]:
        if self.latent_atoms is None:
            return self.entries
        return tuple(entry for atom in self.latent_atoms for entry in atom.flattened_entries)

    @property
    def shape(self) -> AtomShape:
        if self.latent_atoms is None:
            return AtomShape(len(self.entries))
        children = tuple(atom.shape for atom in self.latent_atoms)
        return AtomShape(sum(child.entry_count for child in children), children)


class _ArrayStructureParser:
    def __init__(self, text: str):
        self.tokens: list[str] = _TOKEN_RE.findall(text)
        self.position: int = 0

    def parse(self) -> list[list[list[_TextAtom]]]:
        if self._peek() == "[":
            partitions: list[list[list[_TextAtom]]] = []
            while self._peek() is not None:
                if self._peek() != "[":
                    self._fail("partition markers must cover the entire array")
                partitions.append(self._parse_partition())
            return partitions
        return [self._parse_partition_body(None)]

    def _parse_partition(self) -> list[list[_TextAtom]]:
        _ = self._take("[")
        result = self._parse_partition_body("]")
        _ = self._take("]")
        return result

    def _parse_partition_body(self, closing: str | None) -> list[list[_TextAtom]]:
        if self._peek() == closing or self._peek() is None:
            return [[]]
        if self._peek() == "(":
            segments: list[list[_TextAtom]] = []
            while self._peek() != closing:
                if self._peek() is None:
                    self._fail("unterminated partition")
                if self._peek() != "(":
                    self._fail("segment markers must cover their entire partition")
                segments.append(self._parse_segment())
            return segments
        return [self._parse_segment_body(closing)]

    def _parse_segment(self) -> list[_TextAtom]:
        _ = self._take("(")
        result = self._parse_segment_body(")")
        _ = self._take(")")
        return result

    def _parse_segment_body(self, closing: str | None) -> list[_TextAtom]:
        if self._peek() == closing or self._peek() is None:
            return []
        if self._peek() == "{":
            atoms: list[_TextAtom] = []
            while self._peek() != closing:
                if self._peek() is None:
                    self._fail("unterminated segment")
                if self._peek() != "{":
                    self._fail("atom markers must cover their entire segment")
                atoms.append(self._parse_atom())
            return atoms

        atoms = []
        while self._peek() != closing and self._peek() is not None:
            token = self._peek()
            assert token is not None
            if token in "[](){}":
                self._fail(f"unexpected grouping marker {token!r}")
            atoms.append(_TextAtom((self._take(),)))
        return atoms

    def _parse_atom(self) -> _TextAtom:
        _ = self._take("{")
        if self._peek() == "}":
            _ = self._take("}")
            return _TextAtom()

        if self._peek() == "{":
            children: list[_TextAtom] = []
            while self._peek() != "}":
                if self._peek() is None:
                    self._fail("unterminated atom")
                if self._peek() != "{":
                    self._fail("entries and latent atoms cannot be mixed in one atom")
                children.append(self._parse_atom())
            _ = self._take("}")
            return _TextAtom(latent_atoms=tuple(children))

        entries: list[str] = []
        while self._peek() != "}":
            token = self._peek()
            if token is None:
                self._fail("unterminated atom")
            if token in "[](){}":
                self._fail(f"unexpected grouping marker {token!r} inside atom")
            entries.append(self._take())
        _ = self._take("}")
        return _TextAtom(tuple(entries))

    def _peek(self) -> str | None:
        if self.position == len(self.tokens):
            return None
        return self.tokens[self.position]

    def _take(self, expected: str | None = None) -> str:
        token = self._peek()
        if token is None:
            self._fail(f"expected {expected!r}, found end of array")
        if expected is not None and token != expected:
            self._fail(f"expected {expected!r}, found {token!r}")
        self.position += 1
        return token

    @staticmethod
    def _fail(message: str) -> Never:
        raise ArrayTextSyntaxError(message)


def parse_array_structure(text: str, *, count_dtype: DTypeLike = np.int64) -> ParsedArrayStructure:
    validate_instance(text, str, "text must be a string")
    partitions = _ArrayStructureParser(text).parse()
    entries: list[str] = []
    segments_per_partition: list[int] = []
    atoms_per_segment: list[int] = []
    atom_shapes: list[AtomShape] = []
    for partition in partitions:
        segments_per_partition.append(len(partition))
        for segment in partition:
            atoms_per_segment.append(len(segment))
            for atom in segment:
                entries.extend(atom.flattened_entries)
                atom_shapes.append(atom.shape)
    division = Division.from_counts(
        segments_per_partition,
        atoms_per_segment,
        [atom.entry_count for atom in atom_shapes],
        atom_shapes=atom_shapes,
        count_dtype=count_dtype,
    )
    return ParsedArrayStructure(tuple(entries), division)


def parse_tagged_array(text: str, *, count_dtype: DTypeLike = np.int64) -> ParsedTaggedArray:
    validate_instance(text, str, "text must be a string")
    match = _TAGGED_ARRAY_RE.fullmatch(text.strip())
    if match is None:
        raise ArrayTextSyntaxError("expected tagged array such as 'ten(abc): 123' or ':color:s(rgb): <0.1 0.2 0.3>'")
    structure = parse_array_structure(match.group("structure").strip(), count_dtype=count_dtype)
    return ParsedTaggedArray(
        match.group("environment"),
        match.group("vector_space"),
        match.group("coord_system"),
        structure.entries,
        structure.division,
    )


def _format_atom(entries: Sequence[str], shape: AtomShape, start: int) -> tuple[str, int]:
    stop = start + shape.entry_count
    if shape.latent_atoms is None:
        return "{" + " ".join(entries[start:stop]) + "}", stop

    children: list[str] = []
    position = start
    for child in shape.latent_atoms:
        text, position = _format_atom(entries, child, position)
        children.append(text)
    return "{" + " ".join(children) + "}", position


def format_array_structure(entries: Sequence[str], division: Division) -> str:
    validate_instance(division, Division, "division must be a Division")
    entries = tuple(entries)
    if len(entries) != division.entry_count:
        raise ValueError(f"received {len(entries)} entries for a division containing {division.entry_count}")

    assert division.atom_shapes is not None
    partitions: list[str] = []
    position = 0
    for partition_index in range(division.partition_count):
        segments: list[str] = []
        segment_start = int(at1(division.partition_segment_offsets, partition_index))
        segment_stop = int(at1(division.partition_segment_offsets, partition_index + 1))
        for segment_index in range(segment_start, segment_stop):
            atoms: list[str] = []
            atom_start = int(at1(division.segment_atom_offsets, segment_index))
            atom_stop = int(at1(division.segment_atom_offsets, segment_index + 1))
            for atom_index in range(atom_start, atom_stop):
                text, position = _format_atom(entries, division.atom_shapes[atom_index], position)
                atoms.append(text)
            segments.append("(" + " ".join(atoms) + ")")
        partitions.append("[" + " ".join(segments) + "]")
    if position != len(entries):
        raise AssertionError("division formatting did not consume every entry")
    return " ".join(partitions)


def format_tagged_array(
    entries: Sequence[str],
    division: Division,
    *,
    vector_space: str,
    coord_system: str,
    environment: str | None = None,
) -> str:
    if _VECTOR_SPACE_RE.fullmatch(vector_space) is None:
        raise ValueError("vector_space must be a nonempty sequence of ASCII letters")
    if _COORD_SYSTEM_RE.fullmatch(coord_system) is None:
        raise ValueError("coord_system must be a nonempty sequence of lowercase ASCII letters")
    if environment is not None and _ENVIRONMENT_RE.fullmatch(environment) is None:
        raise ValueError("environment must be nonempty and contain neither whitespace nor ':'")
    prefix = "" if environment is None else f":{environment}:"
    return f"{prefix}{vector_space}({coord_system}): {format_array_structure(entries, division)}"


def parse_iris_float(text: str) -> float:
    validate_instance(text, str, "text must be a string")
    match = _IRIS_NUMBER_RE.fullmatch(text)
    if match is None:
        try:
            return float(text)
        except ValueError as error:
            raise ValueError(f"invalid Iris float {text!r}") from error

    number = match.group("number")
    if "/" in number:
        numerator_text, denominator_text = number.split("/", 1)
        numerator = int(numerator_text)
        denominator = int(denominator_text)
        if denominator == 0:
            value = math.nan if numerator == 0 else math.inf
        else:
            value = numerator / denominator
    else:
        value = float(number)
    return -value if len(match.group("primes")) % 2 else value


def format_iris_float(value: float) -> str:
    return str(float(value))


def parse_float_vector_entry(text: str, *, dimension_count: int | None = None) -> tuple[float, ...]:
    validate_instance(text, str, "text must be a string")
    if not text.startswith("<") or not text.endswith(">"):
        raise ValueError(f"float vector entry {text!r} must be enclosed in '<' and '>'")
    tokens = text[1:-1].split()
    if dimension_count is not None and len(tokens) != dimension_count:
        raise ValueError(f"float vector entry {text!r} has {len(tokens)} coordinates; expected {dimension_count}")
    try:
        return tuple(parse_iris_float(token) for token in tokens)
    except ValueError as error:
        raise ValueError(f"invalid float coordinate in {text!r}") from error


def format_float_vector_entry(values: Sequence[float]) -> str:
    return "<" + " ".join(format_iris_float(value) for value in values) + ">"


def parse_digits_entry(text: str) -> tuple[float, float, float]:
    if re.fullmatch(r"[0-9?]{3}", text) is None:
        raise ValueError(f"Digits vector {text!r} must contain exactly three digits or '?' symbols")
    first, second, third = (math.nan if character == "?" else float(character) for character in text)
    return first, second, third


def format_digits_entry(values: Sequence[float]) -> str:
    values = tuple(float(value) for value in values)
    if len(values) != 3:
        raise ValueError("a Digits vector must contain exactly three coordinates")
    characters: list[str] = []
    for value in values:
        if math.isnan(value):
            characters.append("?")
        elif math.isfinite(value) and value.is_integer() and 0 <= value <= 9:
            characters.append(str(int(value)))
        else:
            raise ValueError(f"Digits coordinate {value!r} is neither nan nor an integer in [0, 9]")
    return "".join(characters)
