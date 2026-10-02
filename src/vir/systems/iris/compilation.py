from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import StrEnum
from typing import SupportsInt, cast, override

import numpy as np
from numpy.typing import DTypeLike

from vir.core.base.meta import validate_instance
from vir.core.base.numeric_types import StandardFloat, StandardInt
from vir.systems.iris.arrays import CountArray, Division, StructuredVectorArray, VectorArray
from vir.systems.iris.domains import ColorDomain, DigitsDomain, VectorSpaceTag
from vir.systems.iris.syntax import validate_grouping_ambiguity, validate_grouping_delimiters

_COUNT_DTYPES = frozenset((np.dtype(np.int32), np.dtype(np.int64)))
_VALUE_DTYPES = frozenset((np.dtype(np.float32), np.dtype(np.float64)))
_DEFAULT_ENVIRONMENT = "color"
_ENVIRONMENT_VECTOR_SPACES = {
    "color": tuple(ColorDomain.VectorSpace),
    "digits": tuple(DigitsDomain.VectorSpace),
}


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


@dataclass(frozen=True, slots=True)
class LengthGuarantee:
    minimum: int
    step: int


def _normalize_dtype[T: np.generic](value: DTypeLike, allowed: frozenset[np.dtype[T]], name: str) -> np.dtype[T]:
    dtype = np.dtype(value)
    if dtype not in allowed:
        choices = ", ".join(sorted(str(item) for item in allowed))
        raise TypeError(f"{name} must be one of {choices}, got {dtype}")
    # Membership above validates the requested dtype family.
    return cast(np.dtype[T], dtype)


def _normalize_policy(value: Policy | str, name: str) -> Policy:
    try:
        return Policy(value)
    except ValueError as error:
        raise ValueError(f"{name} must be allow, warn, or error, got {value!r}") from error


@dataclass(frozen=True, slots=True)
class CompileSettings:
    kind: CompileKind
    count_dtype: np.dtype[StandardInt]
    value_dtype: np.dtype[StandardFloat]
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
    ) -> CompileSettings:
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
    length_guarantee: LengthGuarantee | None

    @abstractmethod
    def generate(self, length: int, *, rng_key: int = 0) -> VectorArray:
        raise NotImplementedError

    @abstractmethod
    def generate_structured(self, length: int, *, rng_key: int = 0) -> StructuredVectorArray:
        raise NotImplementedError


class TransformerCompilationResult(CompilationResult, ABC):
    length_guarantee: LengthGuarantee | None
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
    validate_instance(source, str, "source must be a string")
    if not source.strip():
        raise ValueError("source cannot be empty")
    validate_grouping_delimiters(source)
    validate_grouping_ambiguity(source)


def _validate_environment(environment: str | None) -> None:
    if environment is None:
        return
    validate_instance(environment, str, "environment must be a string or None")
    if not environment or environment != environment.strip() or any(character.isspace() for character in environment):
        raise ValueError("environment must be a nonempty identifier without whitespace")
    if ":" in environment:
        raise ValueError("environment cannot contain ':'")


def _resolve_environment(environment: str | None) -> tuple[str, tuple[VectorSpaceTag, ...]]:
    resolved = _DEFAULT_ENVIRONMENT if environment is None else environment
    try:
        vector_spaces = _ENVIRONMENT_VECTOR_SPACES[resolved]
    except KeyError as error:
        raise ValueError(f"unknown Iris environment {resolved!r}") from error
    return resolved, vector_spaces


def _validate_length(length: object, count_dtype: np.dtype[StandardInt], name: str) -> int:
    if isinstance(length, bool) or not isinstance(length, (int, np.integer)):
        raise TypeError(f"{name} must be an integer")
    normalized = int(cast(SupportsInt, length))
    if normalized < 0:
        raise ValueError(f"{name} must be nonnegative")
    if normalized > int(np.iinfo(count_dtype).max):
        raise OverflowError(f"{name} is not representable by {count_dtype}")
    return normalized


def _assess_length(length: int, count_dtype: np.dtype[StandardInt]) -> LengthAssessment:
    try:
        _ = _validate_length(length, count_dtype, "length")
    except ValueError, OverflowError:
        return LengthAssessment.INVALID
    return LengthAssessment.VALID


def _validate_input_array(
    input_array: VectorArray | StructuredVectorArray,
    settings: CompileSettings,
    accepted_input_vector_spaces: frozenset[VectorSpaceTag],
) -> StructuredVectorArray:
    validate_instance(
        input_array, (VectorArray, StructuredVectorArray), "input_array must be a VectorArray or StructuredVectorArray"
    )
    if isinstance(input_array, StructuredVectorArray):
        structured = input_array
    else:
        structured = StructuredVectorArray(
            input_array,
            Division.default(len(input_array), count_dtype=settings.count_dtype),
        )

    if structured.values.dtype != settings.value_dtype:
        raise TypeError(f"input array values must have dtype {settings.value_dtype}, got {structured.values.dtype}")
    if structured.division.count_dtype != settings.count_dtype:
        raise TypeError(
            f"input array division must have count_dtype {settings.count_dtype}, got {structured.division.count_dtype}"
        )
    if structured.vector_space not in accepted_input_vector_spaces:
        raise ValueError(f"input vector space {structured.vector_space} is not accepted by this compilation result")
    _ = _validate_length(len(structured), settings.count_dtype, "input length")
    return structured


@dataclass(frozen=True, slots=True)
class _ZeroGeneratorCompilationResult(GeneratorCompilationResult):
    source: str
    environment: str
    settings: CompileSettings
    output_vector_space: VectorSpaceTag
    length_guarantee: LengthGuarantee | None = None

    @override
    def assess_length(self, n: int) -> LengthAssessment:
        return _assess_length(n, self.settings.count_dtype)

    @override
    def generate(self, length: int, *, rng_key: int = 0) -> VectorArray:
        return self.generate_structured(length, rng_key=rng_key).array

    @override
    def generate_structured(self, length: int, *, rng_key: int = 0) -> StructuredVectorArray:
        del rng_key
        length = _validate_length(length, self.settings.count_dtype, "length")
        values = np.zeros(
            (length, self.output_vector_space.dimension_count),
            dtype=self.settings.value_dtype,
        )
        return StructuredVectorArray(
            VectorArray(values, self.output_vector_space),
            Division.default(length, count_dtype=self.settings.count_dtype),
        )


@dataclass(frozen=True, slots=True)
class _IdentityTransformerCompilationResult(TransformerCompilationResult):
    source: str
    environment: str
    settings: CompileSettings
    accepted_input_vector_spaces: frozenset[VectorSpaceTag]
    length_guarantee: LengthGuarantee | None = None

    @override
    def assess_length(self, n: int) -> LengthAssessment:
        return _assess_length(n, self.settings.count_dtype)

    @override
    def apply(self, input_array: VectorArray, *, rng_key: int = 0) -> VectorArray:
        validate_instance(input_array, VectorArray, "input_array must be a VectorArray")
        return self.apply_structured(input_array, rng_key=rng_key).array

    @override
    def apply_structured(
        self,
        input_array: VectorArray | StructuredVectorArray,
        *,
        rng_key: int = 0,
    ) -> StructuredVectorArray:
        del rng_key
        structured = _validate_input_array(input_array, self.settings, self.accepted_input_vector_spaces)
        return StructuredVectorArray(
            VectorArray(structured.values.copy(), structured.vector_space),
            structured.division,
        )


@dataclass(frozen=True, slots=True)
class _IdentityPermuterCompilationResult(PermuterCompilationResult):
    source: str
    environment: str
    settings: CompileSettings
    accepted_input_vector_spaces: frozenset[VectorSpaceTag]
    length_guarantee: LengthGuarantee | None = None

    @override
    def assess_length(self, n: int) -> LengthAssessment:
        return _assess_length(n, self.settings.count_dtype)

    @override
    def apply(self, input_array: VectorArray, *, rng_key: int = 0) -> VectorArray:
        validate_instance(input_array, VectorArray, "input_array must be a VectorArray")
        return self.apply_structured(input_array, rng_key=rng_key).array

    @override
    def apply_structured(
        self,
        input_array: VectorArray | StructuredVectorArray,
        *,
        rng_key: int = 0,
    ) -> StructuredVectorArray:
        del rng_key
        structured = _validate_input_array(input_array, self.settings, self.accepted_input_vector_spaces)
        return StructuredVectorArray(
            VectorArray(structured.values.copy(), structured.vector_space),
            structured.division,
        )

    @override
    def get_permutation(self, input_array: VectorArray, *, rng_key: int = 0) -> CountArray:
        validate_instance(input_array, VectorArray, "input_array must be a VectorArray")
        indices, _ = self.get_permutation_structured(input_array, rng_key=rng_key)
        return indices

    @override
    def get_permutation_structured(
        self,
        input_array: VectorArray | StructuredVectorArray,
        *,
        rng_key: int = 0,
    ) -> tuple[CountArray, Division]:
        del rng_key
        structured = _validate_input_array(input_array, self.settings, self.accepted_input_vector_spaces)
        return np.arange(len(structured), dtype=self.settings.count_dtype), structured.division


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
    settings = CompileSettings.create(
        CompileKind.GENERATOR,
        count_dtype=count_dtype,
        value_dtype=value_dtype,
        inexact_index_policy=inexact_index_policy,
        representative_read_policy=representative_read_policy,
        nan_output_policy=nan_output_policy,
    )
    resolved_environment, vector_spaces = _resolve_environment(environment)
    return _ZeroGeneratorCompilationResult(source, resolved_environment, settings, vector_spaces[0])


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
    settings = CompileSettings.create(
        CompileKind.TRANSFORMER,
        count_dtype=count_dtype,
        value_dtype=value_dtype,
        inexact_index_policy=inexact_index_policy,
        representative_read_policy=representative_read_policy,
        nan_output_policy=nan_output_policy,
    )
    resolved_environment, vector_spaces = _resolve_environment(environment)
    return _IdentityTransformerCompilationResult(source, resolved_environment, settings, frozenset(vector_spaces))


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
    settings = CompileSettings.create(
        CompileKind.PERMUTER,
        count_dtype=count_dtype,
        value_dtype=value_dtype,
        inexact_index_policy=inexact_index_policy,
        representative_read_policy=representative_read_policy,
        nan_output_policy=None,
    )
    resolved_environment, vector_spaces = _resolve_environment(environment)
    return _IdentityPermuterCompilationResult(source, resolved_environment, settings, frozenset(vector_spaces))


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
    _ = _normalize_dtype(count_dtype, _COUNT_DTYPES, "count_dtype")
    _ = _normalize_dtype(value_dtype, _VALUE_DTYPES, "value_dtype")
    _ = _normalize_policy(inexact_index_policy, "inexact_index_policy")
    _ = _normalize_policy(representative_read_policy, "representative_read_policy")
    _ = _normalize_policy(nan_output_policy, "nan_output_policy")
    raise NotImplementedError("Iris source classification is not implemented")
