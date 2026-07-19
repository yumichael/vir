from pathlib import Path

import pytest
from iristest import load_iristest, run_iristest_case

FIXTURE_DIR = Path(__file__).parent / "fixtures"
CASES = [case for fixture_path in sorted(FIXTURE_DIR.glob("*.iristest")) for case in load_iristest(fixture_path)]


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.pytest_id)
def test_iristest_case(case):
    run_iristest_case(case)
