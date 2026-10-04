"""Candidate scheduling: keep a file's NumPy dtype combinations together."""

import numpy as np
import pytest


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(config, items):
    for item in items:
        group = item.nodeid.split('::', 1)[0]
        callspec = getattr(item, 'callspec', None)
        if callspec is not None:
            for name, value in sorted(callspec.params.items()):
                if isinstance(value, type) and issubclass(value, np.generic):
                    group += ':' + name + '=' + value.__name__
        item.add_marker(pytest.mark.xdist_group(group))
