"""Keep related JIT specializations together without making files indivisible."""

from collections.abc import Mapping

import numpy as np


def compilation_group(nodeid: str, parameters: Mapping[str, object]) -> str:
    group = nodeid.split('::', 1)[0]
    for name, value in sorted(parameters.items()):
        if isinstance(value, type):
            scalar_type: type[object] = value
            if issubclass(scalar_type, np.generic):
                group += ':' + name + '=' + scalar_type.__name__
    return group
