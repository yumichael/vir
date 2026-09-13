"""Local pytest setup for the optional Rainbow Smoke research checks."""

import importlib.abc
import os
import sys
from importlib.metadata import version
from pathlib import Path

import pytest

PROJECT = Path(__file__).resolve().parents[1]
FROZEN_PACKAGES = ('vir.systems.rainbow_smoke', 'vir.systems.iris', 'vir.core.structures.nearest_neighbor')


class ResearchImports(importlib.abc.MetaPathFinder):
    """Reject production modules that should have independent research copies."""

    def find_spec(self, fullname, path, target=None):
        for package in FROZEN_PACKAGES:
            if fullname == package or fullname.startswith(package + '.'):
                raise ImportError(f'Research must use its frozen copy of {package}, but attempted to import {fullname}')
        return None


def pytest_addoption(parser):
    group = parser.getgroup('Rainbow Smoke research')
    group.addoption(
        '--jit',
        action='store_true',
        dest='research_jit',
        default=False,
        help='Enable Numba compilation for research checks (default: disabled).',
    )
    group.addoption('--no-jit', action='store_false', dest='research_jit', help='Disable Numba compilation.')


def pytest_configure(config):
    """Choose the mode before test collection can import Numba or its decorators."""
    disabled = not config.getoption('research_jit')
    numba = sys.modules.get('numba')
    if numba is not None and bool(numba.config.DISABLE_JIT) != disabled:
        raise pytest.UsageError(
            'Numba was already imported in a different JIT mode; run research checks in a fresh process.'
        )
    previous = os.environ.get('NUMBA_DISABLE_JIT')
    os.environ['NUMBA_DISABLE_JIT'] = '1' if disabled else '0'

    def restore_environment():
        if previous is None:
            os.environ.pop('NUMBA_DISABLE_JIT', None)
        else:
            os.environ['NUMBA_DISABLE_JIT'] = previous

    config.add_cleanup(restore_environment)


def pytest_report_header(config):
    return (
        f'Rainbow Smoke research: JIT={config.getoption("research_jit")}; '
        f'NumPy {version("numpy")}, Numba {version("numba")}'
    )


@pytest.fixture(scope='module', autouse=True)
def research_runtime():
    """Keep the import guard and experiment paths local to the research tests."""
    loaded = sorted(
        name
        for name in sys.modules
        if any(name == package or name.startswith(package + '.') for package in FROZEN_PACKAGES)
    )
    if loaded:
        pytest.fail(
            f'Production research subjects are already imported: {loaded}. Run research checks separately from production tests.'
        )
    previous_path = sys.path.copy()
    guard = ResearchImports()
    sys.meta_path.insert(0, guard)
    sys.path[:0] = [
        str(PROJECT),
        *(str(PROJECT / part / 'experiments') for part in ('classic', 'sand_circles')),
        str(PROJECT / 'experiments'),
    ]
    try:
        yield
    finally:
        sys.meta_path.remove(guard)
        sys.path[:] = previous_path
