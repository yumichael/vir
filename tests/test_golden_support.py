"""Protect the oracle from accidental overwrites and weakened comparisons."""

import json
from pathlib import Path
from typing import cast

import numpy as np
import pytest

from tests.golden_support import ROOT, GoldenStore, assert_arrays_equal, load_arrays, mapping


def test_proposal_preserves_first_output_and_rejects_disagreement(tmp_path: Path) -> None:
    proposal = tmp_path / 'proposal'
    store = GoldenStore(proposal)
    expected = dict(paint=np.arange(8, dtype=np.int64))
    store.check('rainbow_smoke', 'example', expected, parameters=dict(seed=1), covers=('test',))
    path = proposal / 'rainbow_smoke' / 'example.npz'
    original = path.read_bytes()
    store.check('rainbow_smoke', 'example', expected, parameters=dict(seed=1), covers=('test',))
    with pytest.raises(AssertionError, match='paint'):
        store.check(
            'rainbow_smoke',
            'example',
            dict(paint=np.arange(7, -1, -1, dtype=np.int64)),
            parameters=dict(seed=1),
            covers=('test',),
        )
    assert path.read_bytes() == original
    assert_arrays_equal(expected, load_arrays(path), 'round_trip')


def test_proposal_requires_new_external_directory(tmp_path: Path) -> None:
    with pytest.raises(FileExistsError):
        _ = GoldenStore(tmp_path)
    with pytest.raises(ValueError, match='outside the repository'):
        _ = GoldenStore(ROOT / 'tests' / 'proposed_goldens')


@pytest.mark.parametrize('change', ['dtype', 'shape', 'value', 'name'])
def test_comparison_rejects_each_kind_of_change(change: str) -> None:
    original = np.arange(8, dtype=np.int64)
    modified = original.copy()
    name = 'paint'
    if change == 'dtype':
        modified = original.astype(np.int32)
    elif change == 'shape':
        modified = original.reshape(2, 4)
    elif change == 'value':
        modified[0] = 8
    else:
        name = 'image'
    with pytest.raises(AssertionError):
        assert_arrays_equal(dict(paint=original), {name: modified}, change)


@pytest.mark.parametrize('system', ['grid_trees', 'rainbow_smoke'])
def test_fixture_inventory_is_complete_and_excludes_colormaps(system: str) -> None:
    folder = ROOT / 'tests' / 'systems' / system / 'fixtures' / 'golden'
    manifest = mapping(cast(object, json.loads((folder / 'manifest.json').read_text())))
    cases = mapping(manifest['cases'])
    assert set(cases) == {path.stem for path in folder.glob('*.npz')}
    for name, value in cases.items():
        case = mapping(value)
        assert case['covers'] and case['captures']
        data = load_arrays(folder / (name + '.npz'))
        assert data and all(not item.dtype.hasobject for item in data.values())
        if system == 'grid_trees':
            assert 'formatted_search_grayscale' not in data
            assert 'formatted_cycle_grayscale' not in data
            # Filler images are Vir's own solid colors, independent of CMasher.
            if name.startswith('writer_') and 'fillerTrue' not in name:
                assert not any('grayscale' in key for key in data)
