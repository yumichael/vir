"""Check selector eligibility and the integrated canvas-factory boundary."""

import pytest


@pytest.mark.parametrize('algorithm', [0, 1, 2])
@pytest.mark.parametrize('space', [0, 1])
@pytest.mark.parametrize('metric', [1, 1.5, 2, 3, 'inf'])
@pytest.mark.parametrize('representative', ['a', 'mn', 'mx', 'md', 'mr', 'x'])
def test_selection_ignores_order_and_noncolor_parameters(algorithm, space, metric, representative):
    from allrgb_audit_selected import select_index

    case = dict(c='allrgb', a=algorithm, q=space, cd=metric, cj=1e-9, nra=representative)
    chosen = select_index(case)
    for jitter in (0, 5e-10, 1e-9):
        assert (
            select_index(
                case
                | dict(
                    cj=jitter,
                    order={'kind': 'future_dsl'},
                    fcp='-inf',
                    g='k54',
                    pd=3,
                    layout='ring',
                )
            )
            == chosen
        )
    for change in (dict(c='custom'), dict(q=2), dict(cj=0.01), dict(cj=float('nan'))):
        assert select_index(case | change) == 'selected'


@pytest.mark.parametrize('metric', [1, 'inf'])
@pytest.mark.parametrize('pixel_metric', [1.5, 3])
def test_additive_factory_receives_portable_pixel_metric(monkeypatch, metric, pixel_metric):
    import allrgb_audit_selected as selected

    case = dict(id='integration_check', c='allrgb', a=2, q=1, cd=metric, cj=0, pd=pixel_metric, shape=[8192, 32])
    monkeypatch.setitem(selected.base.context.CURRENT, 'case', case)
    monkeypatch.setattr(selected.base.common.previous, 'emit', lambda event: None)
    original = selected.base.previous.pixel_factory
    calls = []

    def portable(variant, distance, instrument=False):
        calls.append((variant, distance))
        return 'portable_index'

    def candidate(algorithm, parameters, variant, settings_json, instrument):
        assert variant == selected.select_index(case)
        factory = selected.base.previous.pixel_factory
        return factory('hybrid_scan32', dict(parameters)['pixel_distance_metric'])

    monkeypatch.setattr(selected.base.base, 'pixel_factory', portable)
    monkeypatch.setattr(selected.metrics, 'compiled_grow', candidate)
    parameters = (('pixel_distance_metric', pixel_metric),)
    assert selected.compiled_grow(2, parameters, 'audit_selected', '{}', False) == 'portable_index'
    assert calls == [('hybrid_scan32', pixel_metric)]
    assert selected.base.previous.pixel_factory is original


@pytest.mark.parametrize('representative', ['a', 'mn', 'mx', 'md', 'mr', 'x'])
def test_oklab_linf_fallback_selection(representative):
    from allrgb_audit_selected import select_index

    case = dict(c='allrgb', a=1, q=1, cd='inf', cj=0, nra=representative)
    fallback = 'tight' if representative in ('mn', 'mx', 'md', 'x') else 'adaptive'
    assert select_index(case) == f'audit_guard128_{fallback}'
    assert select_index(case | dict(cd=1)) == 'audit_guard128_adaptive'
    assert select_index(case | dict(q=0)) == 'audit_guard64_adaptive'


@pytest.mark.parametrize('variant,expected', [('audit_selected', 32), ('audit_canvas_tree', 0), ('selected', None)])
def test_l3_factory_override_is_scoped_and_restored(monkeypatch, variant, expected):
    import allrgb_audit_selected as selected

    case = dict(id='l3_check', c='allrgb', a=2, q=1, cd=2, cj=0, pd=3, shape=[4096, 4096])
    monkeypatch.setitem(selected.base.context.CURRENT, 'case', case)
    monkeypatch.setattr(selected.base.common.previous, 'emit', lambda event: None)
    original = selected.base.base.ORIGINAL_PIXEL_FACTORY
    constructed = []

    def l3_factory(divisor):
        constructed.append(divisor)
        return 'integer_l3'

    def candidate(*args):
        factory = selected.base.base.ORIGINAL_PIXEL_FACTORY
        if expected is None:
            assert factory is original
        else:
            assert factory('aabb_tight', 3) == 'integer_l3'
        return 'growth'

    monkeypatch.setattr(selected.pixel_l3, 'pixel_factory', l3_factory)
    monkeypatch.setattr(selected.metrics, 'compiled_grow', candidate)
    assert selected.compiled_grow(2, (('pixel_distance_metric', 3),), variant, '{}', False) == 'growth'
    assert constructed == ([] if expected is None else [expected])
    assert selected.base.base.ORIGINAL_PIXEL_FACTORY is original
    assert not selected.uses_integer_l3(case | dict(shape=[4097, 4096]))
