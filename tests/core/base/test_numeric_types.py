"""Scalar indexing requires a matching array rank and preserves its declared dtype."""

import json
import subprocess
import sys
from pathlib import Path
from typing import cast


def test_scalar_accessor_rank_contracts(tmp_path: Path) -> None:
    source = [
        'from typing import assert_type',
        'import numpy as np',
        'from vir.core.base.numeric_types import Array, Array3D, Matrix, Vector, at1, at2, at3',
        '',
        'def check(',
        '    vector: Vector[np.float32],',
        '    matrix: Matrix[np.float64],',
        '    cube: Array3D[np.int64],',
        '    scalar: np.ndarray[tuple[()], np.dtype[np.float64]],',
        '    four_dims: np.ndarray[tuple[int, int, int, int], np.dtype[np.float64]],',
        '    unknown_rank: Array[np.float64],',
        ') -> None:',
        '    assert_type(at1(vector, 0), np.float32)',
        '    assert_type(at2(matrix, 0, 0), np.float64)',
        '    assert_type(at3(cube, 0, 0, 0), np.int64)',
    ]
    rejected_lines: set[int] = set()
    for rank, valid in enumerate(('vector', 'matrix', 'cube'), 1):
        for argument in ('vector', 'matrix', 'cube', 'scalar', 'four_dims', 'unknown_rank'):
            if argument != valid:
                rejected_lines.add(len(source))
                source.append(f'    at{rank}({argument}, {", ".join(["0"] * rank)})')
    source_path = tmp_path / 'rank_contracts.py'
    source_path.write_text('\n'.join(source) + '\n')
    configuration = {
        'include': [source_path.name],
        'extraPaths': [str(Path(__file__).resolve().parents[3] / 'src')],
        'typeCheckingMode': 'all',
        'reportUnusedCallResult': 'none',
        'pythonVersion': '3.14',
        'pythonPlatform': 'All',
    }
    (tmp_path / 'pyrightconfig.json').write_text(json.dumps(configuration))
    result = subprocess.run(
        [sys.executable, '-m', 'basedpyright', '--project', str(tmp_path), '--outputjson'],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    # The checker emits JSON; inspect every diagnostic so accepted calls and
    # assert_type checks must also stay clean, without a baseline or ignores.
    data = cast(dict[str, object], json.loads(result.stdout))
    diagnostics = cast(list[dict[str, object]], data['generalDiagnostics'])
    assert len(diagnostics) == len(rejected_lines), result.stdout
    actual: set[int] = set()
    for diagnostic in diagnostics:
        assert diagnostic['file'] == str(source_path), result.stdout
        assert diagnostic['rule'] == 'reportArgumentType', result.stdout
        location = cast(dict[str, dict[str, int]], diagnostic['range'])
        actual.add(location['start']['line'])
    assert actual == rejected_lines, result.stdout
