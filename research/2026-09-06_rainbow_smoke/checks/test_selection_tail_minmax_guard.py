"""Check the narrow public-parameter extension without consulting recipe names."""

import pytest

BASE = dict(a=1, c='custom', q=0, cd=2, cj=0, nra='mn')


@pytest.mark.parametrize(
    ('changes', 'prior', 'expected'),
    [
        ({}, 'adaptive128_32', 'random_equal_direct'),
        (dict(nra='mx', q=1), 'adaptive256_32', 'random_equal_direct'),
        (dict(nra='mx', q=1), 'guard256_to256_p512_f16', 'selected'),
        (dict(nra='coordinate_minimum'), 'adaptive128_32', 'random_equal_direct'),
        (dict(nra='coordinate_maximum'), 'adaptive128_32', 'random_equal_direct'),
        (dict(nra='a'), 'adaptive128_32', 'selected'),
        (dict(nra='mr'), 'adaptive128_32', 'selected'),
        (dict(c='allrgb'), 'adaptive128_32', 'selected'),
        (dict(cd=1), 'adaptive128_32', 'selected'),
        ({}, 'spread', 'selected'),
        (dict(a=0), 'adaptive128_32', 'random_equal_direct'),
        (dict(a=2), 'adaptive128_32', 'selected'),
    ],
)
def test_minmax_scope(changes, prior, expected):
    from selection_tail_minmax_guard import proposed_variant

    case = BASE | changes
    assert proposed_variant(case, prior) == expected
    assert proposed_variant(case | dict(id='unseen', prepared_fixture={'unseen': True}), prior) == expected
