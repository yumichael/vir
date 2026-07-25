from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

import numpy as np
from numpy.typing import DTypeLike

from tori.systems.iris.arrays import CountArray, Division, StructuredVectorArray, VectorArray
from tori.systems.iris.domains import VectorSpaceTag
from tori.systems.iris.syntax import validate_grouping_ambiguity, validate_grouping_delimiters

_COUNT_DTYPES = frozenset((np.dtype(np.int32), np.dtype(np.int64)))
_VALUE_DTYPES = frozenset((np.dtype(np.float32), np.dtype(np.float64)))


class CompileKind(StrEnum):
    GENERATOR = "generator"
    TRANSFORMER = "transformer"
    PERMUTER = "permuter"


class Policy(StrEnum):
    ALLOW = "allow"
    WARN = "warn"
    ERROR = "error"


class LengthAssessment(StrEnum):
    INVALID = "invalid"
    INDETERMINATE = "indeterminate"
    VALID = "valid"


def _normalize_dtype(value: DTypeLike, allowed: frozenset[np.dtype[Any]], name: str) -> np.dtype[Any]:
    dtype = np.dtype(value)
    if dtype not in allowed:
        choices = ", ".join(sorted(str(item) for item in allowed))
        raise TypeError(f"{name} must be one of {choices}, got {dtype}")
    return dtype


def _normalize_policy(value: Policy | str, name: str) -> Policy:
    try:
        return Policy(value)
    except ValueError as error:
        raise ValueError(f"{name} must be allow, warn, or error, got {value!r}") from error


@dataclass(frozen=True, slots=True)
class CompileSettings:
    kind: CompileKind
    count_dtype: np.dtype[Any]
    value_dtype: np.dtype[Any]
    inexact_index_policy: Policy
    representative_read_policy: Policy
    nan_output_policy: Policy | None

    @classmethod
    def create(
        cls,
        kind: CompileKind | str,
        *,
        count_dtype: DTypeLike = np.int64,
        value_dtype: DTypeLike = np.float64,
        inexact_index_policy: Policy | str = Policy.ALLOW,
        representative_read_policy: Policy | str = Policy.ERROR,
        nan_output_policy: Policy | str | None = None,
    ) -> "CompileSettings":
        kind = CompileKind(kind)
        if kind is CompileKind.PERMUTER:
            if nan_output_policy is not None:
                raise TypeError("nan_output_policy does not apply to permuters")
            normalized_nan_policy = None
        else:
            if nan_output_policy is None:
                nan_output_policy = Policy.ERROR
            normalized_nan_policy = _normalize_policy(nan_output_policy, "nan_output_policy")
        return cls(
            kind=kind,
            count_dtype=_normalize_dtype(count_dtype, _COUNT_DTYPES, "count_dtype"),
            value_dtype=_normalize_dtype(value_dtype, _VALUE_DTYPES, "value_dtype"),
            inexact_index_policy=_normalize_policy(inexact_index_policy, "inexact_index_policy"),
            representative_read_policy=_normalize_policy(
                representative_read_policy,
                "representative_read_policy",
            ),
            nan_output_policy=normalized_nan_policy,
        )


class CompilationResult(ABC):
    source: str
    environment: str
    settings: CompileSettings

    @abstractmethod
    def assess_length(self, n: int) -> LengthAssessment:
        raise NotImplementedError


class GeneratorCompilationResult(CompilationResult, ABC):
    length_divisor: int

    @abstractmethod
    def generate(self, length: int, *, rng_key: int = 0) -> VectorArray:
        raise NotImplementedError

    @abstractmethod
    def generate_structured(self, length: int, *, rng_key: int = 0) -> StructuredVectorArray:
        raise NotImplementedError


class TransformerCompilationResult(CompilationResult, ABC):
    input_length_divisor: int
    accepted_input_vector_spaces: frozenset[VectorSpaceTag]

    @abstractmethod
    def apply(self, input_array: VectorArray, *, rng_key: int = 0) -> VectorArray:
        raise NotImplementedError

    @abstractmethod
    def apply_structured(
        self,
        input_array: VectorArray | StructuredVectorArray,
        *,
        rng_key: int = 0,
    ) -> StructuredVectorArray:
        raise NotImplementedError


class PermuterCompilationResult(TransformerCompilationResult, ABC):
    @abstractmethod
    def get_permutation(self, input_array: VectorArray, *, rng_key: int = 0) -> CountArray:
        raise NotImplementedError

    @abstractmethod
    def get_permutation_structured(
        self,
        input_array: VectorArray | StructuredVectorArray,
        *,
        rng_key: int = 0,
    ) -> tuple[CountArray, Division]:
        raise NotImplementedError


def _validate_source(source: str) -> None:
    if not isinstance(source, str):
        raise TypeError("source must be a string")
    if not source.strip():
        raise ValueError("source cannot be empty")
    validate_grouping_delimiters(source)
    validate_grouping_ambiguity(source)


def _validate_environment(environment: str | None) -> None:
    if environment is None:
        return
    if not isinstance(environment, str):
        raise TypeError("environment must be a string or None")
    if not environment or environment != environment.strip() or any(character.isspace() for character in environment):
        raise ValueError("environment must be a nonempty identifier without whitespace")
    if ":" in environment:
        raise ValueError("environment cannot contain ':'")


def compile_generator(
    source: str,
    *,
    environment: str | None = None,
    count_dtype: DTypeLike = np.int64,
    value_dtype: DTypeLike = np.float64,
    inexact_index_policy: Policy | str = Policy.ALLOW,
    representative_read_policy: Policy | str = Policy.ERROR,
    nan_output_policy: Policy | str = Policy.ERROR,
) -> GeneratorCompilationResult:
    _validate_source(source)
    _validate_environment(environment)
    CompileSettings.create(
        CompileKind.GENERATOR,
        count_dtype=count_dtype,
        value_dtype=value_dtype,
        inexact_index_policy=inexact_index_policy,
        representative_read_policy=representative_read_policy,
        nan_output_policy=nan_output_policy,
    )
    raise NotImplementedError("Iris generator compilation is not implemented")


def compile_transformer(
    source: str,
    *,
    environment: str | None = None,
    count_dtype: DTypeLike = np.int64,
    value_dtype: DTypeLike = np.float64,
    inexact_index_policy: Policy | str = Policy.ALLOW,
    representative_read_policy: Policy | str = Policy.ERROR,
    nan_output_policy: Policy | str = Policy.ERROR,
) -> TransformerCompilationResult:
    _validate_source(source)
    _validate_environment(environment)
    CompileSettings.create(
        CompileKind.TRANSFORMER,
        count_dtype=count_dtype,
        value_dtype=value_dtype,
        inexact_index_policy=inexact_index_policy,
        representative_read_policy=representative_read_policy,
        nan_output_policy=nan_output_policy,
    )
    raise NotImplementedError("Iris transformer compilation is not implemented")


def compile_permuter(
    source: str,
    *,
    environment: str | None = None,
    count_dtype: DTypeLike = np.int64,
    value_dtype: DTypeLike = np.float64,
    inexact_index_policy: Policy | str = Policy.ALLOW,
    representative_read_policy: Policy | str = Policy.ERROR,
) -> PermuterCompilationResult:
    _validate_source(source)
    _validate_environment(environment)
    CompileSettings.create(
        CompileKind.PERMUTER,
        count_dtype=count_dtype,
        value_dtype=value_dtype,
        inexact_index_policy=inexact_index_policy,
        representative_read_policy=representative_read_policy,
        nan_output_policy=None,
    )
    raise NotImplementedError("Iris permuter compilation is not implemented")


def classify_source(
    source: str,
    *,
    environment: str | None = None,
    count_dtype: DTypeLike = np.int64,
    value_dtype: DTypeLike = np.float64,
    inexact_index_policy: Policy | str = Policy.ALLOW,
    representative_read_policy: Policy | str = Policy.ERROR,
    nan_output_policy: Policy | str = Policy.ERROR,
) -> frozenset[CompileKind]:
    _validate_source(source)
    _validate_environment(environment)
    _normalize_dtype(count_dtype, _COUNT_DTYPES, "count_dtype")
    _normalize_dtype(value_dtype, _VALUE_DTYPES, "value_dtype")
    _normalize_policy(inexact_index_policy, "inexact_index_policy")
    _normalize_policy(representative_read_policy, "representative_read_policy")
    _normalize_policy(nan_output_policy, "nan_output_policy")
    raise NotImplementedError("Iris source classification is not implemented")
