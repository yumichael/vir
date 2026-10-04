"""Golden recording is explicit and writes only to a new proposal directory."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.golden_support import GoldenStore
from tests.jit_scheduling import compilation_group


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption('--golden-record', metavar='NEW_DIRECTORY', help='Record proposed art fixtures outside the repo.')


def pytest_configure(config: pytest.Config) -> None:
    if config.getoption('--golden-record') and config.getoption('numprocesses', default=0):
        raise pytest.UsageError('--golden-record requires serial execution; use -n 0.')


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    # Mark before xdist consumes groups. Workers reset dist to "no", so do not
    # gate this on that option; other distribution modes simply ignore marks.
    for item in items:
        parameters = item.callspec.params if isinstance(item, pytest.Function) and hasattr(item, 'callspec') else {}
        item.add_marker(pytest.mark.xdist_group(compilation_group(item.nodeid, parameters)))


@pytest.fixture(scope='session')
def golden(request: pytest.FixtureRequest) -> Iterator[GoldenStore]:
    value: object = request.config.getoption('--golden-record')
    assert value is None or isinstance(value, str)
    store = GoldenStore(Path(value) if value is not None else None)
    yield store
    store.finish()
