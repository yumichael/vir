import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np

from tori.systems.iris import (
    ColorDomain,
    CompileKind,
    DigitsDomain,
    Division,
    StructuredVectorArray,
    VectorArray,
    compile_generator,
    compile_permuter,
    compile_transformer,
)

_SETTING_NAMES = frozenset(
    (
        "count_dtype",
        "value_dtype",
        "inexact_index_policy",
        "representative_read_policy",
        "nan_output_policy",
    )
)
_POLICY_NAMES = frozenset(("allow", "warn", "error"))
_POLICY_SETTING_NAMES = frozenset(
    (
        "inexact_index_policy",
        "representative_read_policy",
        "nan_output_policy",
    )
)
_SETTING_PRESETS = {
    "allow_all": "allow",
    "warn_all": "warn",
    "error_all": "error",
}
_COUNT_DTYPE_NAMES = frozenset(("int32", "int64"))
_VALUE_DTYPE_NAMES = frozenset(("float32", "float64"))
_ENVIRONMENT_NAMES = frozenset(("color", "digits"))
_ENVIRONMENT_VECTOR_SPACES = {
    "color": {
        "s": ("rgb", ColorDomain.VectorSpace.SRGB),
        "lin": ("rgb", ColorDomain.VectorSpace.LINEAR_RGB),
        "ok": ("lab", ColorDomain.VectorSpace.OKLAB),
    },
    "digits": {
        "ten": ("abc", DigitsDomain.VectorSpace.TEN),
        "sten": ("abc", DigitsDomain.VectorSpace.STEN),
    },
}
_ENVIRONMENT_TOLERANCES = {
    "color": (0.0, 0.0),
    "digits": (0.0, 0.0),
}
_TOKEN_RE = re.compile(r"<[^<>]*>|\[|\]|\(|\)|\{|\}|[^\s\[\](){}]+")
_TAGGED_ARRAY_RE = re.compile(r"^([a-z]+)\(([a-z]+)\):\s*(.*)$")
_ERROR_RE = re.compile(r"^(compile|runtime)_error(?::\s*([A-Z][A-Z0-9_]*))?$")
_DIGITS_NON_SINGLE_DIGIT_NUMERIC_RE = re.compile(
    r"\d{2,}|\d\.\d|(?<![A-Za-z0-9_])\.\d|\d\.(?![A-Za-z_/])|\d/(?!/)|(?<![#$/.\d])/\d"
)


@dataclass(frozen=True, slots=True)
class SettingsClause:
    preset: str | None = None
    assignments: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True, slots=True)
class Preamble:
    environment: str
    settings: SettingsClause


class IrisTestSyntaxError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ExpectedVector:
    value: StructuredVectorArray


@dataclass(frozen=True, slots=True)
class ExpectedPermutation:
    indices: np.ndarray
    division: Division


@dataclass(frozen=True, slots=True)
class ExpectedError:
    stage: Literal["compile", "runtime"]
    code: str | None


type ExpectedResult = ExpectedVector | ExpectedPermutation | ExpectedError


@dataclass(frozen=True, slots=True)
class IrisTestCase:
    source: str
    environment: str
    kind: CompileKind
    settings: tuple[tuple[str, str], ...]
    call: tuple[tuple[str, int], ...]
    input_array: StructuredVectorArray | None
    expected: tuple[ExpectedResult, ...]
    path: Path
    line_number: int

    @property
    def pytest_id(self) -> str:
        return f"{self.path.stem}:{self.line_number}"

    @property
    def is_complete(self) -> bool:
        return bool(self.expected)

    @property
    def settings_dict(self) -> dict[str, str]:
        return dict(self.settings)

    @property
    def call_dict(self) -> dict[str, int]:
        return dict(self.call)


@dataclass(frozen=True, slots=True)
class _Line:
    text: str
    number: int


class _DivisionParser:
    def __init__(self, text: str, *, path: Path, line_number: int):
        self.tokens = _TOKEN_RE.findall(text)
        self.position = 0
        self.path = path
        self.line_number = line_number

    def parse(self) -> list[list[list[list[str]]]]:
        if self._peek() == "[":
            partitions = []
            while self._peek() is not None:
                if self._peek() != "[":
                    self._fail("partition markers must cover the entire array")
                partitions.append(self._parse_partition())
            return partitions
        return [self._parse_partition_body(None)]

    def _parse_partition(self) -> list[list[list[str]]]:
        self._take("[")
        result = self._parse_partition_body("]")
        self._take("]")
        return result

    def _parse_partition_body(self, closing: str | None) -> list[list[list[str]]]:
        if self._peek() == closing or self._peek() is None:
            return [[]]
        if self._peek() == "(":
            segments = []
            while self._peek() != closing:
                if self._peek() != "(":
                    self._fail("segment markers must cover their entire partition")
                segments.append(self._parse_segment())
            return segments
        return [self._parse_segment_body(closing)]

    def _parse_segment(self) -> list[list[str]]:
        self._take("(")
        result = self._parse_segment_body(")")
        self._take(")")
        return result

    def _parse_segment_body(self, closing: str | None) -> list[list[str]]:
        if self._peek() == closing or self._peek() is None:
            return []
        if self._peek() == "{":
            atoms = []
            while self._peek() != closing:
                if self._peek() != "{":
                    self._fail("atom markers must cover their entire segment")
                atoms.append(self._parse_atom())
            return atoms

        atoms = []
        while self._peek() != closing and self._peek() is not None:
            token = self._peek()
            if token in "[](){}":
                self._fail(f"unexpected grouping marker {token!r}")
            atoms.append([self._take()])
        return atoms

    def _parse_atom(self) -> list[str]:
        self._take("{")
        entries = []
        while self._peek() != "}":
            token = self._peek()
            if token is None:
                self._fail("unterminated atom")
            if token in "[](){}":
                self._fail(f"unexpected grouping marker {token!r} inside atom")
            entries.append(self._take())
        self._take("}")
        return entries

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

    def _fail(self, message: str) -> None:
        raise IrisTestSyntaxError(f"{self.path}:{self.line_number}: {message}")


def _strip_comment(line: str) -> str:
    return line.split("--", 1)[0].strip()


def _blocks(text: str) -> list[list[_Line]]:
    blocks: list[list[_Line]] = []
    current: list[_Line] = []
    for number, raw_line in enumerate(text.splitlines(), start=1):
        if not raw_line.strip():
            if current:
                blocks.append(current)
                current = []
            continue
        current.append(_Line(raw_line, number))
    if current:
        blocks.append(current)

    meaningful = []
    for block in blocks:
        stripped = [_Line(_strip_comment(line.text), line.number) for line in block]
        stripped = [line for line in stripped if line.text]
        if stripped:
            meaningful.append(stripped)
    return meaningful


def _parse_assignments(text: str, *, path: Path, line_number: int) -> dict[str, str]:
    assignments: dict[str, str] = {}
    if not text:
        return assignments
    for token in text.split():
        if token.count("=") != 1:
            raise IrisTestSyntaxError(f"{path}:{line_number}: expected name=value, got {token!r}")
        name, value = token.split("=", 1)
        if not name or not value:
            raise IrisTestSyntaxError(f"{path}:{line_number}: expected name=value, got {token!r}")
        if name in assignments:
            raise IrisTestSyntaxError(f"{path}:{line_number}: duplicate setting or parameter {name!r}")
        assignments[name] = value
    return assignments


def _parse_settings_clause(text: str, *, path: Path, line_number: int) -> SettingsClause:
    preset = None
    assignments: dict[str, str] = {}
    for token in text.split():
        if token in _SETTING_PRESETS:
            if preset is not None:
                raise IrisTestSyntaxError(f"{path}:{line_number}: a settings clause accepts at most one preset")
            preset = token
            continue
        if token.count("=") != 1:
            raise IrisTestSyntaxError(f"{path}:{line_number}: expected a settings preset or name=value, got {token!r}")
        name, value = token.split("=", 1)
        if not name or not value:
            raise IrisTestSyntaxError(f"{path}:{line_number}: expected name=value, got {token!r}")
        if name in assignments:
            raise IrisTestSyntaxError(f"{path}:{line_number}: duplicate setting {name!r}")
        assignments[name] = value
    return SettingsClause(preset, tuple(assignments.items()))


def _parse_preamble(lines: list[_Line], path: Path) -> Preamble:
    directives: dict[str, _Line] = {}
    for line in lines:
        name, separator, value = line.text.partition(":")
        if not separator:
            raise IrisTestSyntaxError(f"{path}:{line.number}: malformed preamble directive")
        name = name.strip()
        if name in directives:
            raise IrisTestSyntaxError(f"{path}:{line.number}: duplicate preamble directive {name!r}")
        directives[name] = _Line(value.strip(), line.number)

    unknown = set(directives) - {"environment", "iristest", "settings"}
    if unknown:
        raise IrisTestSyntaxError(
            f"{path}:{lines[0].number}: unknown preamble directives: {', '.join(sorted(unknown))}"
        )
    if "iristest" not in directives:
        raise IrisTestSyntaxError(f"{path}:{lines[0].number}: preamble requires iristest")
    if directives["iristest"].text != "1":
        raise IrisTestSyntaxError(
            f"{path}:{directives['iristest'].number}: unsupported iristest version {directives['iristest'].text!r}"
        )
    if "environment" not in directives:
        raise IrisTestSyntaxError(f"{path}:{lines[0].number}: preamble requires environment")
    environment = directives["environment"].text
    if environment not in _ENVIRONMENT_NAMES:
        raise IrisTestSyntaxError(
            f"{path}:{directives['environment'].number}: unsupported environment {environment!r}; "
            f"expected one of {', '.join(sorted(_ENVIRONMENT_NAMES))}"
        )
    if "settings" not in directives:
        return Preamble(environment, SettingsClause())
    if not directives["settings"].text:
        raise IrisTestSyntaxError(
            f"{path}:{directives['settings'].number}: omit the settings directive when it has no assignments"
        )
    return Preamble(
        environment,
        _parse_settings_clause(
            directives["settings"].text,
            path=path,
            line_number=directives["settings"].number,
        ),
    )


def _resolve_settings(
    file_settings: SettingsClause,
    kind: CompileKind,
    case_settings: SettingsClause,
    *,
    path: Path,
    line_number: int,
) -> dict[str, str]:
    applicable = {
        "count_dtype",
        "value_dtype",
        "inexact_index_policy",
        "representative_read_policy",
    }
    if kind is not CompileKind.PERMUTER:
        applicable.add("nan_output_policy")

    settings: dict[str, str] = {}
    for clause, ignore_inapplicable in ((file_settings, True), (case_settings, False)):
        if clause.preset is not None:
            policy = _SETTING_PRESETS[clause.preset]
            settings.update(dict.fromkeys(_POLICY_SETTING_NAMES & applicable, policy))

        assignments = dict(clause.assignments)
        unknown = set(assignments) - _SETTING_NAMES
        if unknown:
            raise IrisTestSyntaxError(f"{path}:{line_number}: unknown compile settings: {', '.join(sorted(unknown))}")
        inapplicable = set(assignments) - applicable
        if inapplicable and not ignore_inapplicable:
            raise IrisTestSyntaxError(
                f"{path}:{line_number}: settings do not apply to {kind.value}: {', '.join(sorted(inapplicable))}"
            )
        settings.update((name, value) for name, value in assignments.items() if name in applicable)

    missing = applicable - settings.keys()
    if missing:
        raise IrisTestSyntaxError(f"{path}:{line_number}: missing compile settings: {', '.join(sorted(missing))}")
    if settings["count_dtype"] not in _COUNT_DTYPE_NAMES:
        raise IrisTestSyntaxError(f"{path}:{line_number}: invalid count_dtype {settings['count_dtype']!r}")
    if settings["value_dtype"] not in _VALUE_DTYPE_NAMES:
        raise IrisTestSyntaxError(f"{path}:{line_number}: invalid value_dtype {settings['value_dtype']!r}")
    for name in ("inexact_index_policy", "representative_read_policy", "nan_output_policy"):
        if name in settings and settings[name] not in _POLICY_NAMES:
            raise IrisTestSyntaxError(f"{path}:{line_number}: invalid {name} {settings[name]!r}")
    return settings


def _parse_call(
    text: str | None,
    kind: CompileKind,
    *,
    path: Path,
    line_number: int,
) -> dict[str, int]:
    raw = _parse_assignments(text or "", path=path, line_number=line_number)
    unknown = set(raw) - {"length", "rng_key"}
    if unknown:
        raise IrisTestSyntaxError(f"{path}:{line_number}: unknown call parameters: {', '.join(sorted(unknown))}")
    if kind is not CompileKind.GENERATOR and "length" in raw:
        raise IrisTestSyntaxError(f"{path}:{line_number}: length applies only to generators")
    if kind is CompileKind.GENERATOR and "length" not in raw:
        raise IrisTestSyntaxError(f"{path}:{line_number}: generator call requires length")

    result = {"rng_key": 0}
    for name, value in raw.items():
        try:
            parsed = int(value)
        except ValueError as error:
            raise IrisTestSyntaxError(f"{path}:{line_number}: {name} must be an integer") from error
        if parsed < 0:
            raise IrisTestSyntaxError(f"{path}:{line_number}: {name} must be nonnegative")
        result[name] = parsed
    return result


def _parse_structure(text: str, *, path: Path, line_number: int) -> tuple[list[str], list[int], list[int], list[int]]:
    partitions = _DivisionParser(text, path=path, line_number=line_number).parse()
    entries = []
    segments_per_partition = []
    atoms_per_segment = []
    entries_per_atom = []
    for partition in partitions:
        segments_per_partition.append(len(partition))
        for segment in partition:
            atoms_per_segment.append(len(segment))
            for atom in segment:
                entries_per_atom.append(len(atom))
                entries.extend(atom)
    return entries, segments_per_partition, atoms_per_segment, entries_per_atom


def _division_from_structure(
    segments_per_partition: list[int],
    atoms_per_segment: list[int],
    entries_per_atom: list[int],
    *,
    count_dtype: str,
) -> Division:
    return Division.from_counts(
        segments_per_partition,
        atoms_per_segment,
        entries_per_atom,
        count_dtype=count_dtype,
    )


def _parse_digits_entry(entry: str, *, path: Path, line_number: int) -> list[float]:
    if re.fullmatch(r"\d{3}", entry) is None:
        raise IrisTestSyntaxError(f"{path}:{line_number}: Digits-domain vector {entry!r} must be three digits")
    return [float(digit) for digit in entry]


def _parse_float_entry(
    entry: str,
    dimension_count: int,
    *,
    path: Path,
    line_number: int,
) -> list[float]:
    if not entry.startswith("<") or not entry.endswith(">"):
        raise IrisTestSyntaxError(f"{path}:{line_number}: float vector entry {entry!r} must be enclosed in '<' and '>'")
    tokens = entry[1:-1].split()
    if len(tokens) != dimension_count:
        raise IrisTestSyntaxError(
            f"{path}:{line_number}: float vector entry {entry!r} has {len(tokens)} coordinates; "
            f"expected {dimension_count}"
        )
    try:
        return [float(token) for token in tokens]
    except ValueError as error:
        raise IrisTestSyntaxError(f"{path}:{line_number}: invalid float coordinate in {entry!r}") from error


def _parse_vector_array(
    line: _Line,
    settings: dict[str, str],
    environment: str,
    path: Path,
) -> StructuredVectorArray:
    match = _TAGGED_ARRAY_RE.fullmatch(line.text)
    if match is None:
        raise IrisTestSyntaxError(
            f"{path}:{line.number}: expected tagged vector array such as ten(abc): 123 or s(rgb): <0.1 0.2 0.3>"
        )
    space_name, coord_system, structure = match.groups()
    spaces = _ENVIRONMENT_VECTOR_SPACES[environment]
    if space_name not in spaces:
        raise IrisTestSyntaxError(
            f"{path}:{line.number}: vector space {space_name!r} is not registered in environment {environment!r}"
        )
    expected_coord_system, vector_space = spaces[space_name]
    if coord_system != expected_coord_system:
        raise IrisTestSyntaxError(
            f"{path}:{line.number}: vector space {space_name!r} requires base coord system "
            f"{expected_coord_system!r}, got {coord_system!r}"
        )
    entries, segments, atoms, atom_entries = _parse_structure(
        structure,
        path=path,
        line_number=line.number,
    )
    if environment == "digits":
        parsed_entries = [_parse_digits_entry(entry, path=path, line_number=line.number) for entry in entries]
    else:
        parsed_entries = [
            _parse_float_entry(
                entry,
                vector_space.dimension_count,
                path=path,
                line_number=line.number,
            )
            for entry in entries
        ]

    values = np.asarray(parsed_entries, dtype=settings["value_dtype"])
    if not entries:
        values = np.empty((0, vector_space.dimension_count), dtype=settings["value_dtype"])
    division = _division_from_structure(
        segments,
        atoms,
        atom_entries,
        count_dtype=settings["count_dtype"],
    )
    return StructuredVectorArray(VectorArray(values, vector_space), division)


def _parse_permutation(line: _Line, settings: dict[str, str], path: Path) -> ExpectedPermutation:
    prefix, separator, structure = line.text.partition(":")
    if not separator or prefix.strip() != "indices":
        raise IrisTestSyntaxError(f"{path}:{line.number}: expected indices: result")
    entries, segments, atoms, atom_entries = _parse_structure(
        structure.strip(),
        path=path,
        line_number=line.number,
    )
    indices = []
    for entry in entries:
        if re.fullmatch(r"\d+", entry) is None:
            raise IrisTestSyntaxError(f"{path}:{line.number}: permutation index {entry!r} must be nonnegative")
        indices.append(int(entry))
    division = _division_from_structure(
        segments,
        atoms,
        atom_entries,
        count_dtype=settings["count_dtype"],
    )
    return ExpectedPermutation(np.asarray(indices, dtype=settings["count_dtype"]), division)


def _parse_expected_result(
    line: _Line,
    kind: CompileKind,
    settings: dict[str, str],
    environment: str,
    path: Path,
) -> ExpectedResult:
    error_match = _ERROR_RE.fullmatch(line.text)
    if error_match is not None:
        return ExpectedError(error_match.group(1), error_match.group(2))
    if line.text.startswith(("compile_error:", "runtime_error:")):
        raise IrisTestSyntaxError(
            f"{path}:{line.number}: an error result requires exactly one uppercase diagnostic code"
        )
    if kind is CompileKind.PERMUTER:
        return _parse_permutation(line, settings, path)
    return ExpectedVector(_parse_vector_array(line, settings, environment, path))


def _parse_case(lines: list[_Line], preamble: Preamble, path: Path) -> IrisTestCase:
    equals_positions = [i for i, line in enumerate(lines) if line.text == "="]
    if len(equals_positions) != 1:
        raise IrisTestSyntaxError(f"{path}:{lines[0].number}: case requires exactly one = line")
    equals_position = equals_positions[0]
    before = lines[:equals_position]
    after = lines[equals_position + 1 :]

    if len(before) < 2:
        raise IrisTestSyntaxError(f"{path}:{lines[0].number}: case requires Iris source and compile mode")

    source_line = before.pop(0)
    if preamble.environment == "digits":
        compact_source = re.sub(r"\s+", "", source_line.text)
        if _DIGITS_NON_SINGLE_DIGIT_NUMERIC_RE.search(compact_source) is not None:
            raise IrisTestSyntaxError(
                f"{path}:{source_line.number}: Digits Iris source violates the single-digit source convention"
            )
    mode_line = before.pop(0)
    mode_name, separator, settings_text = mode_line.text.partition(":")
    mode_name = mode_name.strip()
    try:
        kind = CompileKind(mode_name)
    except ValueError as error:
        raise IrisTestSyntaxError(f"{path}:{mode_line.number}: unknown compile mode {mode_name!r}") from error
    if separator and not settings_text.strip():
        raise IrisTestSyntaxError(f"{path}:{mode_line.number}: omit the mode colon when it has no settings")
    case_settings = _parse_settings_clause(settings_text.strip(), path=path, line_number=mode_line.number)
    settings = _resolve_settings(
        preamble.settings,
        kind,
        case_settings,
        path=path,
        line_number=mode_line.number,
    )

    call_text = None
    call_line_number = mode_line.number
    if before and before[0].text.startswith("call:"):
        call_line = before.pop(0)
        call_text = call_line.text.removeprefix("call:").strip()
        call_line_number = call_line.number
    call = _parse_call(call_text, kind, path=path, line_number=call_line_number)

    input_array = None
    if kind is CompileKind.GENERATOR:
        if before:
            raise IrisTestSyntaxError(f"{path}:{before[0].number}: generators do not accept an input array")
    else:
        if len(before) != 1:
            raise IrisTestSyntaxError(f"{path}:{source_line.number}: transformer or permuter requires one input array")
        input_array = _parse_vector_array(before[0], settings, preamble.environment, path)

    expected = tuple(_parse_expected_result(line, kind, settings, preamble.environment, path) for line in after)

    return IrisTestCase(
        source=source_line.text,
        environment=preamble.environment,
        kind=kind,
        settings=tuple(sorted(settings.items())),
        call=tuple(sorted(call.items())),
        input_array=input_array,
        expected=expected,
        path=path,
        line_number=source_line.number,
    )


def load_iristest(path: Path) -> list[IrisTestCase]:
    blocks = _blocks(path.read_text())
    if not blocks:
        raise IrisTestSyntaxError(f"{path}: file is empty")
    preamble = _parse_preamble(blocks[0], path)
    cases = [_parse_case(block, preamble, path) for block in blocks[1:]]
    if not cases:
        raise IrisTestSyntaxError(f"{path}: file contains no test cases")
    return cases


def _error_code(error: BaseException) -> str | None:
    code = getattr(error, "code", None)
    return code if isinstance(code, str) else None


def _accept_expected_error(
    error: BaseException,
    stage: Literal["compile", "runtime"],
    expected: tuple[ExpectedResult, ...],
) -> bool:
    alternatives = [item for item in expected if isinstance(item, ExpectedError) and item.stage == stage]
    if not alternatives:
        return False
    if any(item.code is None for item in alternatives):
        return True
    codes = {item.code for item in alternatives if item.code is not None}
    actual_code = _error_code(error)
    assert actual_code in codes, f"unexpected {stage} error code {actual_code!r}; expected one of {sorted(codes)}"
    return True


def _assert_vector_matches(
    actual: StructuredVectorArray,
    expected: tuple[ExpectedResult, ...],
    environment: str,
) -> None:
    alternatives = [item.value for item in expected if isinstance(item, ExpectedVector)]
    rtol, atol = _ENVIRONMENT_TOLERANCES[environment]
    for alternative in alternatives:
        if (
            actual.vector_space == alternative.vector_space
            and actual.division == alternative.division
            and actual.values.dtype == alternative.values.dtype
            and actual.values.shape == alternative.values.shape
            and np.allclose(actual.values, alternative.values, rtol=rtol, atol=atol, equal_nan=True)
        ):
            return
    raise AssertionError("vector result did not match any expected alternative")


def _assert_permutation_matches(
    indices: np.ndarray,
    division: Division,
    expected: tuple[ExpectedResult, ...],
) -> None:
    alternatives = [item for item in expected if isinstance(item, ExpectedPermutation)]
    for alternative in alternatives:
        if division == alternative.division and np.array_equal(indices, alternative.indices):
            return
    raise AssertionError("permutation result did not match any expected alternative")


def run_iristest_case(case: IrisTestCase) -> None:
    if not case.is_complete:
        raise ValueError(f"{case.path}:{case.line_number}: cannot run a case without expected results")

    settings = case.settings_dict
    compile_kwargs = {
        "environment": case.environment,
        "count_dtype": settings["count_dtype"],
        "value_dtype": settings["value_dtype"],
        "inexact_index_policy": settings["inexact_index_policy"],
        "representative_read_policy": settings["representative_read_policy"],
    }
    if case.kind is not CompileKind.PERMUTER:
        compile_kwargs["nan_output_policy"] = settings["nan_output_policy"]

    try:
        if case.kind is CompileKind.GENERATOR:
            result = compile_generator(case.source, **compile_kwargs)
        elif case.kind is CompileKind.TRANSFORMER:
            result = compile_transformer(case.source, **compile_kwargs)
        else:
            result = compile_permuter(case.source, **compile_kwargs)
    except Exception as error:
        if _accept_expected_error(error, "compile", case.expected):
            return
        raise

    if all(isinstance(item, ExpectedError) and item.stage == "compile" for item in case.expected):
        if any(item.code is None for item in case.expected if isinstance(item, ExpectedError)):
            raise AssertionError("expected a compile error")
        codes = sorted(item.code for item in case.expected if isinstance(item, ExpectedError) and item.code is not None)
        raise AssertionError(f"expected one of compile error codes {codes}")

    call = case.call_dict
    try:
        if case.kind is CompileKind.GENERATOR:
            actual = result.generate_structured(call["length"], rng_key=call["rng_key"])
        elif case.kind is CompileKind.TRANSFORMER:
            assert case.input_array is not None
            actual = result.apply_structured(case.input_array, rng_key=call["rng_key"])
        else:
            assert case.input_array is not None
            indices, division = result.get_permutation_structured(case.input_array, rng_key=call["rng_key"])
    except Exception as error:
        if _accept_expected_error(error, "runtime", case.expected):
            return
        raise

    if case.kind is CompileKind.PERMUTER:
        _assert_permutation_matches(indices, division, case.expected)
    else:
        _assert_vector_matches(actual, case.expected, case.environment)
