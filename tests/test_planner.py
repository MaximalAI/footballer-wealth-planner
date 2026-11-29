"""Tests for planner.py (client model). Synthetic data only, no internet needed."""
import numpy as np
import pandas as pd
import pytest

import planner as P

CLIENT = dict(P.CLIENT)
A = dict(P.ASSUMPTIONS)
GROWTH = pd.Series(-0.1, index=range(17, 46))                 # market value falls 10% (log) per year


def test_survival_starts_at_one_and_never_rises():
    lt = pd.DataFrame({'hazard': np.linspace(0.05, 1.0, 29)}, index=range(17, 46))
    s = P.survival_from(lt, 29)
    assert s.iloc[0] == 1.0
    assert (s.diff().dropna() <= 0).all()


def test_salary_is_fixed_until_the_contract_ends_then_follows_market_value():
    ages = np.arange(29, 35)
    s = P.salary_path(CLIENT, GROWTH, ages)
    assert (s[ages < CLIENT['contract_until_age']] == CLIENT['salary']).all()
    after = s[ages >= CLIENT['contract_until_age']]
    assert np.allclose(after[1:] / after[:-1], np.exp(A['wage_elasticity'] * -0.1))


def test_no_football_income_after_the_career_and_lower_spending():
    exits = np.array([33])
    client = dict(CLIENT, side_income=0, pension=0, endorsements=0)
    ages, inc, sp = P.cash_flows(client, GROWTH, exits, A)
    assert (inc[0, ages >= 33] == 0).all()
    assert (inc[0, ages < 33] > 0).all()
    infl = (1 + A['inflation']) ** (ages - client['age'])
    assert np.allclose(sp[0, ages >= 33] / infl[ages >= 33], client['spend_active'] * client['spend_retired_share'])


def test_simulate_constant_wealth_when_income_equals_spending_and_returns_are_zero():
    n, T = 3, 10
    W, ruined, _ = P.simulate(CLIENT, np.zeros((n, T)), np.full((n, T), 5.0), np.full((n, T), 5.0))
    assert np.allclose(W, CLIENT['wealth']) and not ruined.any()


def test_simulate_ruin_when_spending_exceeds_wealth():
    client = dict(CLIENT, wealth=100.0)
    W, ruined, ruin_t = P.simulate(client, np.zeros((1, 5)), np.zeros((1, 5)), np.full((1, 5), 60.0))
    assert ruined[0] and ruin_t[0] == 1 and W[0, -1] == 0


def test_bootstrap_uses_the_same_blocks_for_every_portfolio():
    rng = np.random.default_rng(0)
    monthly = pd.DataFrame({'a': rng.normal(0, 0.02, 200)})
    monthly['b'] = 2 * monthly['a']
    R = P.bootstrap_returns(monthly, n=50, years=30, rng=np.random.default_rng(1))
    assert np.allclose(R['b'], 2 * R['a'])


def test_mix_with_full_weight_is_the_asset_itself():
    r = np.array([0.05, -0.1])
    assert np.allclose(P.mix(r, np.zeros(2), 1.0), r)
    assert np.allclose(P.mix(r, r, 0.3), r)


def test_career_ends_after_today_and_draws_are_reproducible():
    lt = pd.DataFrame({'hazard': 0.2}, index=range(17, 46))
    e1 = P.draw_exit_ages(CLIENT, lt, 1000, np.random.default_rng(A['seed']), A)
    e2 = P.draw_exit_ages(CLIENT, lt, 1000, np.random.default_rng(A['seed']), A)
    assert (e1 == e2).all()
    assert e1.min() >= CLIENT['age'] + 1 and e1.max() <= 46


def test_sustainable_spending_is_lower_when_we_demand_more_confidence():
    rng = np.random.default_rng(3)
    exits = np.full(400, 34)
    years = A['plan_to_age'] - CLIENT['age']
    r = rng.normal(0.03, 0.10, (400, years))
    low = P.sustainable_spending(CLIENT, GROWTH, exits, r, dict(A, confidence=0.5))
    high = P.sustainable_spending(CLIENT, GROWTH, exits, r, dict(A, confidence=0.95))
    assert high < low


def test_tax_on_gains_lowers_good_years_and_leaves_losses():
    r = np.log(np.array([1.10, 0.90, 1.00]))                  # +10%, -10%, 0%
    out = np.expm1(P.after_tax(r, 0.25))
    assert np.allclose(out, [0.075, -0.10, 0.0])
    assert P.after_tax(r, 0.0) is r                            # no tax: unchanged (same as the notebook)


def test_losses_are_carried_forward():
    r = np.log(np.array([[0.90, 1.15, 1.10]]))                 # -10%, then +15% (only 5% taxable), then +10% (all taxable)
    out = np.expm1(P.after_tax(r, 0.25))
    assert np.allclose(out, [[-0.10, 0.15 - 0.25 * 0.05, 0.10 * 0.75]])


def test_higher_tax_on_gains_never_helps():
    import sensitivity as S
    rng = np.random.default_rng(5)
    exits = rng.integers(32, 38, 300)
    r = rng.normal(0.05, 0.12, (300, A['plan_to_age'] - CLIENT['age']))
    low = S.success(dict(CLIENT, capital_gains_tax=0.0), GROWTH, exits, r, A)
    high = S.success(dict(CLIENT, capital_gains_tax=0.4), GROWTH, exits, r, A)
    assert high <= low
