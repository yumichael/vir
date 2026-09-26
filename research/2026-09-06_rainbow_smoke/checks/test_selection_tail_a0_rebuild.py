"""Check the proposed substitution's scope independently of palette recipe names."""

import pytest

BASE = dict(a=0, c='custom', q=0, cd=2, cj=0, shape=[4096, 4096])


@pytest.mark.parametrize(
    ('changes', 'prior', 'expected'),
    [
        ({}, 'guard128_to128_p512_f16', 'image_budget_random_equal'),
        (dict(q=1), 'adaptive256_32', 'random_equal_direct'),
        ({}, 'spread', 'selected'),
        ({}, 'grid128_box', 'selected'),
        (dict(a=1), 'guard128_to128_p512_f16', 'selected'),
        (dict(a=2), 'adaptive256_32', 'selected'),
        (dict(cd=1), 'adaptive128_32', 'selected'),
        (dict(c='allrgb'), 'guard128_to128_p512_f16', 'selected'),
        (dict(c='allrgb', q=1, cj=1e-9), 'adaptive256_32', 'selected'),
    ],
)
def test_proposed_scope(changes, prior, expected):
    from selection_tail_a0_rebuild import proposed_variant

    case = BASE | changes
    assert proposed_variant(case, prior) == expected
    assert proposed_variant(case | dict(id='different_name', prepared_fixture={'unknown': True}), prior) == expected
