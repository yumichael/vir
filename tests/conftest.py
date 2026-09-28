"""Golden recording is explicit and writes only to a new proposal directory."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.golden_support import GoldenStore


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption('--golden-record', metavar='NEW_DIRECTORY', help='Record proposed art fixtures outside the repo.')


@pytest.fixture(scope='session')
def golden(request: pytest.FixtureRequest) -> Iterator[GoldenStore]:
    value: object = request.config.getoption('--golden-record')
    assert value is None or isinstance(value, str)
    store = GoldenStore(Path(value) if value is not None else None)
    yield store
    store.finish()
