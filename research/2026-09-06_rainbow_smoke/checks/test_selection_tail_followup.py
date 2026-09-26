"""Check the composed research policy without sampling colors or interpreting order recipes."""

import pytest


@pytest.mark.parametrize('algorithm', [0, 1])
@pytest.mark.parametrize('space,side', [(0, 64), (1, 128)])
def test_allrgb_retains_final_policy(algorithm, space, side):
    from selection_tail_followup import selected_variant

    case = dict(c='allrgb', a=algorithm, q=space, cd=2, cj=0, order=dict(kind='future_dsl'))
    assert selected_variant(case, 'adaptive128_32')[0] == f'template4_grid{side}_box_o128'


@pytest.mark.parametrize('algorithm', [0, 2])
def test_general_spread_always_protects_ties(algorithm):
    from selection_tail_followup import selected_variant

    case = dict(c='custom', a=algorithm, q=0, cd=2, cj=0)
    assert selected_variant(case, 'spread')[0] == 'spread_tie'


def test_compaction_keeps_fixed_tree_backup():
    from selection_tail_followup import selected_variant

    case = dict(c='custom', a=2, q=1, cd=2, cj=0)
    assert selected_variant(case, 'compactguard512_to256_p512_f64')[0] == 'spreadguard'


def test_other_choices_keep_existing_selection():
    from selection_tail_followup import selected_variant

    case = dict(c='custom', a=1, q=0, cd=2, cj=0)
    assert selected_variant(case, 'adaptive128_32')[0] == 'incumbent'
