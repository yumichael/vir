from pathlib import Path

import pytest
from iristest import load_iristest, run_iristest_case

FIXTURE_DIR = Path(__file__).parent / "fixtures"
CASES = [case for fixture_path in sorted(FIXTURE_DIR.rglob("*.iristest")) for case in load_iristest(fixture_path)]


def _case_id(case):
    relative_path = case.path.relative_to(FIXTURE_DIR).with_suffix("")
    return f"{relative_path.as_posix()}:{case.line_number}"


def _case_parameter(case):
    if case.is_complete:
        return pytest.param(case, id=_case_id(case))
    return pytest.param(
        case,
        id=_case_id(case),
        marks=pytest.mark.skip(reason="expected results have not been specified"),
    )


CASE_PARAMETERS = [_case_parameter(case) for case in CASES]


@pytest.mark.parametrize("case", CASE_PARAMETERS)
def test_iristest_case(case):
    run_iristest_case(case)
