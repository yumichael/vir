"""Protect compilation locality and useful parallelism in the JIT suite."""

import numpy as np

from tests.jit_scheduling import compilation_group


def test_cases_with_shared_dtypes_keep_compilation_local() -> None:
    first = compilation_group('test_growth.py::test_one[seed1]', dict(dtype=np.float32, seed=1, metric='rgb'))
    second = compilation_group('test_growth.py::test_two[seed2]', dict(metric='lab', seed=2, dtype=np.float32))
    assert first == second


def test_dtype_and_storage_specializations_can_run_independently() -> None:
    groups = {
        compilation_group('test_growth.py::test_one', dict(dtype=dtype, count_type=count_type))
        for dtype in (np.float32, np.float64)
        for count_type in (np.int32, np.int64)
    }
    assert len(groups) == 4


def test_parameter_order_does_not_split_a_group() -> None:
    first = compilation_group('test_growth.py::test_one', dict(dtype=np.float32, count_type=np.int32))
    second = compilation_group('test_growth.py::test_two', dict(count_type=np.int32, dtype=np.float32))
    assert first == second


def test_cases_without_scalar_type_parameters_stay_with_their_file() -> None:
    plain = compilation_group('test_growth.py::test_one', {})
    values = compilation_group('test_growth.py::test_two', dict(seed=2, dtype='float32', scalar=np.float32(1), cls=int))
    other_file = compilation_group('test_colors.py::test_one', {})
    assert plain == values
    assert plain != other_file
