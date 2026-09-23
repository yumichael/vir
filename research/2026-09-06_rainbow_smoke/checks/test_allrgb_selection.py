"""Check the prospective dispatch boundary without depending on order-recipe recognition."""

import pytest


@pytest.mark.parametrize('algorithm', [0, 1])
@pytest.mark.parametrize('space,side', [(0, 64), (1, 128)])
@pytest.mark.parametrize('jitter', [0, 1e-9])
def test_classic_order_independence(algorithm, space, side, jitter):
    from allrgb_selected_strategy import select_index

    case = dict(c='allrgb', q=space, a=algorithm, cd=2, cj=jitter)
    for order in ({'kind': 'legacy', 'o': '~'}, {'kind': 'future_dsl'}, None):
        assert select_index(case | dict(order=order))[0] == f'template4_grid{side}_box_o128'


@pytest.mark.parametrize('metric', [1, 2, 'inf'])
@pytest.mark.parametrize('jitter', [0, 1e-9])
def test_supported_lattice_boundary(metric, jitter):
    from allrgb_selected_strategy import select_index

    assert select_index(dict(c='allrgb', q=0, a=2, cd=metric, cj=jitter))[0] == 'lattice_expand8'


@pytest.mark.parametrize(
    'change',
    [dict(c='custom'), dict(cj=0.01), dict(cj=-1), dict(cj=float('nan')), dict(q=2), dict(a=0, cd=1)],
)
def test_retained_selection(change):
    from allrgb_selected_strategy import select_index

    assert select_index(dict(c='allrgb', q=0, a=0, cd=2, cj=1e-9) | change)[0] == 'incumbent'


def test_oklab_sand_circles_keeps_incumbent():
    from allrgb_selected_strategy import select_index

    assert select_index(dict(c='allrgb', q=1, a=2, cd=2, cj=1e-9))[0] == 'incumbent'
