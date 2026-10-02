import numpy as np
import pytest

from tests.typing_support import runtime_checked
from vir.core.base.numeric_types import StandardFloatType
from vir.core.color import ColorArray, ColorCoordinateSystem, ColorRepresentation, ColorVectorSpace


def test_color_array_accepts_arbitrary_leading_shape_without_copying():
    backing = np.arange(72, dtype=np.float32).reshape(4, 6, 3)
    values = backing[:, ::2]

    colors = ColorArray(values, ColorRepresentation.SRGB_HSV)

    assert colors.color_shape == (4, 3)
    assert colors.color_count == 12
    assert colors.dtype == np.dtype(np.float32)
    assert colors.vector_space is ColorVectorSpace.SRGB
    assert colors.coordinate_system is ColorCoordinateSystem.HSV
    assert np.shares_memory(colors.values, backing)
    assert not colors.values.flags.c_contiguous


def test_color_array_accepts_one_color_and_empty_arrays():
    one = ColorArray(np.zeros(3, dtype=np.float64), ColorRepresentation.OKLAB)
    empty = ColorArray(np.empty((2, 0, 3), dtype=np.float32), ColorRepresentation.LINEAR_SRGB)

    assert one.color_shape == ()
    assert one.color_count == 1
    assert empty.color_shape == (2, 0)
    assert empty.color_count == 0


@pytest.mark.parametrize("shape", [(), (2,), (2, 4), (2, 4, 4)])
def test_color_array_rejects_values_without_three_trailing_channels(shape: tuple[int, ...]):
    with pytest.raises(ValueError, match=r"shape \(\.\.\., 3\)"):
        _ = ColorArray(np.empty(shape, dtype=np.float64), ColorRepresentation.SRGB)


@pytest.mark.parametrize("dtype", [np.float16, np.int64, np.uint8])
def test_color_array_rejects_unsupported_dtypes(dtype: StandardFloatType):
    with pytest.raises(TypeError, match="dtype float32 or float64"):
        _ = ColorArray(np.empty((2, 3), dtype=dtype), ColorRepresentation.SRGB)


def test_color_array_requires_numpy_values_and_representation_tag():
    with pytest.raises(TypeError, match="NumPy array"):
        _ = runtime_checked(ColorArray)([[0.0, 0.0, 0.0]], ColorRepresentation.SRGB)

    with pytest.raises(TypeError, match="ColorRepresentation"):
        _ = runtime_checked(ColorArray)(runtime_checked(np.empty)((2, 3), dtype=np.float64), "srgb")
