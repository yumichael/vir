"""Input integrity checks for the adversarial study, with no expensive render required."""

import numpy as np
import pytest


@pytest.mark.parametrize('validation', (False, True))
def test_declared_fixtures_are_finite_and_allrgb_keeps_every_row(validation):
    from run_runtime_adversaries import recipes
    from runtime_adversaries_inputs import prepare

    colors = np.arange(1536, dtype=float).reshape(512, 3) / 1535
    expected = colors[np.argsort(colors[:, 0])]
    for name, allrgb, fixture in recipes(validation):
        output = prepare(colors.copy(), fixture, 173, allrgb=allrgb)
        assert output.shape == colors.shape, name
        assert np.isfinite(output).all(), name
        if allrgb:
            np.testing.assert_array_equal(output[np.argsort(output[:, 0])], expected, err_msg=name)


def test_camouflaged_order_preserves_large_palette_multiset():
    from runtime_adversaries_inputs import prepare, probe_rows

    colors = np.arange(3 * 131072, dtype=float).reshape(-1, 3)
    rows = probe_rows(len(colors))
    assert len(rows) < len(colors)
    output = prepare(colors, dict(order=dict(kind='reverse'), camouflage=True), 17, allrgb=True)
    np.testing.assert_array_equal(np.sort(output[:, 0]), colors[:, 0])
    # Almost all unobserved positions retain the difficult reverse traversal.
    keep = np.ones(len(colors), dtype=bool)
    keep[rows] = False
    assert np.all(np.diff(output[keep, 0]) < 0)


def test_allrgb_rejects_coordinate_replacement():
    from runtime_adversaries_inputs import prepare

    with pytest.raises(ValueError, match='only permute'):
        prepare(np.zeros((64, 3)), dict(geometry=dict(kind='uniform')), 0, allrgb=True)


def test_prepared_order_marker_is_not_executed_as_a_permuter():
    from run_runtime_adversaries import cases
    from runtime_adversaries import capture

    case = next(case for case in cases() if case['family'] == 'morton') | dict(shape=[16, 32])
    result = capture(case)
    assert result['inputs']['colors'].shape == (512, 3)
    assert len(result['inputs']['starts']) == 24
