"""Tests for sensitivity.py on synthetic data (no internet)."""
import numpy as np
import pandas as pd

import planner as P
import sensitivity as S

CLIENT = dict(P.CLIENT)
A = dict(P.ASSUMPTIONS)
GROWTH = pd.Series(-0.1, index=range(17, 46))
YEARS = A['plan_to_age'] - CLIENT['age']


def market(n=400, seed=0):
    rng = np.random.default_rng(seed)
    exits = rng.integers(32, 38, n)
    r = rng.normal(0.04, 0.12, (n, YEARS))
    return exits, r


def test_levers_point_the_right_way():
    exits, r = market()
    base, lev = S.levers(CLIENT, GROWTH, exits, r, A)
    assert 0 <= base <= 1
    assert lev['Spend 10% more after the career'] <= 0 <= lev['Spend 10% less after the career']
    assert lev['Career ends 2 years earlier (injury)'] <= lev['Career ends 1 year earlier'] <= 0
    assert lev['Play two more seasons'] >= lev['Play one more season'] >= 0
    assert lev['Tax rate 5 points higher'] <= 0 and lev['No pension'] <= 0
    assert list(lev.values) == sorted(lev.values)                       # sorted from worst to best


def test_base_case_equals_the_simulation():
    exits, r = market()
    _, inc, sp = P.cash_flows(CLIENT, GROWTH, exits, A)
    expected = 1 - P.simulate(CLIENT, r, inc, sp)[1].mean()
    assert S.success(CLIENT, GROWTH, exits, r, A) == expected


def test_grid_more_spending_or_shorter_career_never_helps():
    exits, r = market()
    g = S.grid(CLIENT, GROWTH, exits, r, A, spend_shares=(0.6, 0.8, 1.0), shifts=(-2, 0, 2))
    assert (g.diff(axis=0).dropna() <= 1e-12).all().all()               # down the rows: more spending
    assert (g.diff(axis=1).dropna(axis=1) >= -1e-12).all().all()        # to the right: longer career


def test_sample_paths_and_percentiles():
    paths = np.arange(5000 * 3, dtype=float).reshape(5000, 3)
    sample, (lo, mid, hi) = S.sample_paths(paths, k=60)
    assert sample.shape == (60, 3) and (lo <= mid).all() and (mid <= hi).all()
