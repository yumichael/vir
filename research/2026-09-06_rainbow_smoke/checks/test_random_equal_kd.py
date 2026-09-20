"""Reuse the live brute-force oracle with randomized equal-axis insertion."""


def test_random_equal_axis_updates(monkeypatch):
    import runtime_adversaries_protected_kd as baseline
    from runtime_adversaries_random_equal_kd import random_equal_factory
    from test_protected_kd import test_protected_kd_matches_live_brute_force as check

    monkeypatch.setattr(baseline, 'protected_factory', random_equal_factory)
    check()
