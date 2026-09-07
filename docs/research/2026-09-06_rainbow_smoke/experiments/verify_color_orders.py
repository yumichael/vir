"""Check the intended meaning of band and corner interleaving with hand-constructed inputs."""

import json
from types import SimpleNamespace

import numpy as np
from color_order_inputs import transform_order
from make_color_order_cases import orders


class Translations:
    def __init__(self, values):
        self.values = values

    def get(self, representation):
        return SimpleNamespace(values=self.values)


def main():
    catalog = {spec['id']: spec for spec in orders()}
    hue = np.arange(32) / 32
    # Put the same test hue into the HSV and OKLCH hue columns.
    translations = Translations(np.column_stack((hue, np.ones(32), hue)))
    original = np.random.default_rng(14).permutation(32)
    checked = 0
    for space in ('hsv', 'oklab'):
        for partition in ('population', 'angle'):
            name = f'{space}_b4_{partition}_ascending_interleave_w0_b0'
            actual = transform_order(original, translations, catalog[name], 0)
            expected = np.arange(32).reshape(4, 8).T.ravel()
            assert np.array_equal(actual, expected)
            name = f'{space}_b4_{partition}_descending_interleave_w0_b0'
            actual = transform_order(original, translations, catalog[name], 0)
            expected = np.arange(31, -1, -1).reshape(4, 8).T.ravel()
            assert np.array_equal(actual, expected)
            checked += 2
        actual = transform_order(original, translations, catalog[f'{space}_stride4_ascending'], 0)
        assert np.array_equal(actual, np.arange(32).reshape(8, 4).T.ravel())
        checked += 1
    corners = np.array([[(i >> 2) & 1, (i >> 1) & 1, i & 1] for i in range(8)])
    rgb = np.array([corner * (1 - 2 * t) + t for corner in corners for t in (0.05, 0.15, 0.25)])
    translations = Translations(rgb)
    original = np.random.default_rng(42).permutation(24)
    for direction in ('away', 'toward'):
        spec = catalog[f'corners_nearest_{direction}_binary']
        actual = transform_order(original, translations, spec, 0)
        within = np.arange(3) if direction == 'away' else np.arange(2, -1, -1)
        expected = np.array([3 * corner + step for step in within for corner in range(8)])
        assert np.array_equal(actual, expected)
        checked += 1
    # Every full ranking starts at its own corner when growing away, and at the
    # opposite corner when growing toward it; subsequent turns skip used colors.
    for direction in ('away', 'toward'):
        actual = transform_order(original, translations, catalog[f'corners_rankings_{direction}_binary'], 0)
        expected = [3 * (corner if direction == 'away' else corner ^ 7) for corner in range(8)]
        assert np.array_equal(actual[:8], expected)
        assert np.array_equal(np.sort(actual), np.arange(24))
        checked += 1
    print(json.dumps(dict(event='order_semantics_verified', hand_constructed_cases=checked)))


if __name__ == '__main__':
    main()
