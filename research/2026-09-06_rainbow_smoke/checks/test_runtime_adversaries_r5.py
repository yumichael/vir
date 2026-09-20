"""The proposed revision changes only the two declared additive candidates."""


def test_r5_retains_classic_and_non_euclidean_choices():
    from runtime_adversaries_policy_r5 import refine_candidate

    for algorithm, metric in ((0, 2), (1, 2), (2, 1), (2, float('inf'))):
        case = dict(a=algorithm, cd=metric)
        for selected in ('lattice', 'grid256_unique_box', 'adaptive128_32', 'spread'):
            assert refine_candidate(case, selected, 'reason') == (selected, 'reason')


def test_r5_changes_only_additive_lattice_and_compacting_grids():
    from runtime_adversaries_policy_r5 import refine_candidate

    case = dict(a=2, cd=2, q=0, shape=[4096, 4096])
    assert refine_candidate(case, 'lattice', '')[0] == 'lattice_expand8'
    assert refine_candidate(case, 'grid256_unique_box', '')[0] == 'compactguard256_to128_p512_f64'
    assert refine_candidate(case | dict(q=1), 'grid512_unique_box', '')[0] == 'compactguard512_to256_p512_f64'
    for selected in ('grid128_box', 'guard128_to128_p512_f64', 'spread', 'spread_tie', 'adaptive128_32'):
        assert refine_candidate(case, selected, 'reason') == (selected, 'reason')
