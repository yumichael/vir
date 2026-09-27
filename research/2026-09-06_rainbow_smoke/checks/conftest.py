"""Local pytest setup for the optional Rainbow Smoke research checks."""

import importlib.abc
import linecache
import os
import sys
from contextlib import contextmanager, nullcontext
from importlib.metadata import version
from pathlib import Path

import pytest

PROJECT = Path(__file__).resolve().parents[1]
FROZEN_PACKAGES = ('vir.systems.rainbow_smoke', 'vir.systems.iris', 'vir.core.structures.nearest_neighbor')


@contextmanager
def isolated_research_imports():
    """Keep the float32 source specialization separate from other candidates in the same pytest process."""

    def research_modules():
        result = {}
        for name, module in list(sys.modules.items()):
            filename = getattr(module, '__file__', None)
            if filename is None:
                continue
            path = Path(filename).resolve()
            if path.is_relative_to(PROJECT) and path.relative_to(PROJECT).parts[0] != 'checks':
                result[name] = module
        return result

    previous = research_modules()
    previous_sources = linecache.cache.copy()
    for name in previous:
        sys.modules.pop(name)
    try:
        yield
    finally:
        for name in research_modules():
            sys.modules.pop(name)
        sys.modules.update(previous)
        linecache.cache.clear()
        linecache.cache.update(previous_sources)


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
def research_runtime(request):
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
    # This module deliberately changes imported index dtypes; its frozen tests also run independently.
    isolation = isolated_research_imports() if request.node.name == 'test_precision_jitter.py' else nullcontext()
    with isolation:
        try:
            yield
        finally:
            sys.meta_path.remove(guard)
            sys.path[:] = previous_path
