"""Tests for core.py (market side). Synthetic data only, no internet needed."""
import numpy as np
import pandas as pd
import pytest

import core as M


def synthetic_market(seed=0, start='2000-01-01', end='2006-12-31'):
    rng = np.random.default_rng(seed)
    days = pd.bdate_range(start, end)
    spy = pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, len(days)))), index=days)
    months = pd.date_range(start, end, freq='MS')
    month_end = spy.groupby(spy.index.to_period('M')).last()
    prices = pd.DataFrame({
        M.EQUITY: month_end.values,
        M.SAFE: 100 * np.exp(np.arange(len(months)) * 0.002),
    }, index=months)
    return prices, spy


def test_full_equity_weight_earns_equity_return_and_never_trades():
    idx = pd.date_range('2020-01-01', periods=5, freq='MS')
    R_eq = pd.Series([0.02, -0.03, 0.01, 0.04, -0.01], index=idx)
    R_safe = pd.Series(0.001, index=idx)
    df = M.run_portfolio(pd.Series(1.0, index=idx), R_eq, R_safe)
    assert np.allclose(df['gross'], np.log1p(R_eq))
    assert np.allclose(df['turnover'], 0)
    assert np.allclose(df['net'], df['gross'])


def test_transaction_costs_are_turnover_times_cost_rate():
    idx = pd.date_range('2020-01-01', periods=4, freq='MS')
    w = pd.Series([1.0, 0.0, 1.0, 0.5], index=idx)
    df = M.run_portfolio(w, pd.Series(0.01, index=idx), pd.Series(0.0, index=idx), tc=0.001)
    assert (df['turnover'].iloc[1:] > 0).all()
    assert np.allclose(df['net'], df['gross'] - df['turnover'] * 0.001)


def test_weight_today_is_yesterdays_decision():
    prices, daily = synthetic_market()
    bt = M.backtest(prices, daily, start='2002-01-01')
    assert np.allclose(bt['w_eq'].iloc[1:].values, bt['decision'].shift(1).iloc[1:].values)


def test_no_look_ahead_changing_the_future_does_not_change_past_weights():
    prices, daily = synthetic_market()
    base = M.backtest(prices, daily, start='2002-01-01')
    cut = pd.Timestamp('2004-06-01')
    prices2, daily2 = prices.copy(), daily.copy()
    prices2.loc[prices2.index >= cut, M.EQUITY] *= 0.5        # a crash that only happens after the cut
    daily2[daily2.index >= cut] *= 0.5
    shocked = M.backtest(prices2, daily2, start='2002-01-01')
    before = base.index <= cut                                 # weight for June is decided at the end of May
    assert np.allclose(base.loc[before, 'w_eq'], shocked.loc[before, 'w_eq'])


def test_vol_target_caps_weight_at_one_and_scales_down_in_high_vol():
    prices, daily = synthetic_market()
    bt = M.backtest(prices, daily, start='2002-01-01', target_vol=0.05)
    w = bt['w_eq'].dropna()
    assert (w <= 1 + 1e-12).all() and (w >= 0).all()
    assert w.max() < 1                                         # 5% target < ~16% realised vol, so always scaled down


def test_max_drawdown_from_peak():
    r = np.log(pd.Series([1.1, 0.5 / 1.1 * 1.0, 1.2]))       # 1 -> 1.1 -> 0.5 -> 0.6
    assert M.max_drawdown(r) == pytest.approx(1 - 0.5 / 1.1)


def test_benchmark_against_itself_has_beta_one_and_zero_alpha():
    rng = np.random.default_rng(1)
    rm = pd.Series(rng.normal(0.007, 0.04, 120))
    rf = pd.Series(0.001, index=rm.index)
    p = M.performance(rm, rf, rm, rm * 0.6)
    assert p['Beta'] == pytest.approx(1.0)
    assert p['Alpha (ann.)'] == pytest.approx(0.0, abs=1e-12)
    assert np.isnan(p['IR vs. S&P 500'])
    assert p['Volatility'] == pytest.approx(np.sqrt(12) * rm.std())
