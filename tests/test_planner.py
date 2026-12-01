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


def _taxed(wealth, r, spend, tax=0.25):
    """One path: no income, spending per year, annual log returns r."""
    c = dict(CLIENT, wealth=wealth, capital_gains_tax=tax)
    T = len(spend)
    return P.simulate(c, np.log(np.array([r])), np.zeros((1, T)), np.array([spend], dtype=float))


def test_no_tax_while_the_assets_are_held():
    W, ruined, _ = _taxed(100.0, [1.10, 1.10, 1.10], [0, 0, 0])
    assert np.isclose(W[0, -1], 100 * 1.1 ** 3) and not ruined[0]


def test_tax_only_on_the_gain_in_what_is_sold():
    # wealth doubles (cost 100, value 200), then 50 is needed: half of every dollar sold is gain
    W, _, _ = _taxed(100.0, [2.0, 1.0], [0, 50])
    sold = 50 / (1 - 0.25 * 0.5)                               # gross sale so that 50 is left after tax
    assert np.isclose(W[0, -1], 200 - sold)
    assert np.isclose(sold - 50, 0.25 * sold * 0.5)            # tax = 25% of the gain in the sale


def test_realised_losses_are_carried_forward():
    # value falls to 50 (cost 100): selling 10 realises a loss of 10, which later offsets part of a taxable gain
    W, _, _ = _taxed(100.0, [0.5, 3.0, 1.0], [0, 10, 40])
    g = 1 - 80 / 120                                           # cost left 80, value 120
    sold = (40 - 0.25 * 10) / (1 - 0.25 * g)
    assert np.isclose(W[0, -1], 120 - sold)


def test_tax_can_cause_ruin_before_the_value_runs_out():
    # value 200 but after tax only 175 can be raised, so spending of 190 fails
    _, ruined, ruin_t = _taxed(100.0, [2.0, 1.0], [0, 190])
    assert ruined[0] and ruin_t[0] == 1
    assert not _taxed(100.0, [2.0, 1.0], [0, 190], tax=0.0)[1][0]


def test_sustainable_spending_is_zero_if_the_money_runs_out_while_playing():
    exits = np.full(200, 40)
    r = np.zeros((200, A['plan_to_age'] - CLIENT['age']))
    broke = dict(CLIENT, wealth=0.0, spend_active=CLIENT['salary'] * 3)
    assert P.sustainable_spending(broke, GROWTH, exits, r, A) == 0.0


def test_sustainable_spending_is_not_capped_for_wealthy_clients():
    exits = np.full(200, 34)
    r = np.full((200, A['plan_to_age'] - CLIENT['age']), 0.03)
    m = P.sustainable_spending(dict(CLIENT, wealth=300_000_000), GROWTH, exits, r, A)
    assert m > 3.0                                             # the old search stopped at 3 x the planned level


def test_higher_tax_on_gains_never_helps():
    import sensitivity as S
    rng = np.random.default_rng(5)
    exits = rng.integers(32, 38, 300)
    r = rng.normal(0.05, 0.12, (300, A['plan_to_age'] - CLIENT['age']))
    low = S.success(dict(CLIENT, capital_gains_tax=0.0), GROWTH, exits, r, A)
    high = S.success(dict(CLIENT, capital_gains_tax=0.4), GROWTH, exits, r, A)
    assert high <= low
