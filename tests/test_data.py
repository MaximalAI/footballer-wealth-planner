"""Tests for data.py: checks, retries and the local fallback copy. No internet needed."""
import numpy as np
import pandas as pd
import pytest

import core as M
import data as D


def good_market():
    months = pd.date_range('2001-01-01', periods=300, freq='MS')
    prices = pd.DataFrame({t: np.linspace(100, 200, 300) for t in [M.EQUITY, M.SAFE, M.BOND, M.BENCH]}, index=months)
    daily = pd.Series(np.linspace(100, 200, 6000), index=pd.bdate_range('2001-01-01', periods=6000))
    rf = pd.Series(0.001, index=months)
    return prices, daily, rf


def test_check_market_accepts_complete_data():
    assert D.check_market(*good_market()) == []


def test_check_market_names_every_missing_source():
    prices, daily, rf = good_market()
    prices[M.BENCH] = np.nan                                  # Yahoo sent nothing for the benchmark
    problems = D.check_market(prices, daily.iloc[:10], rf * np.nan)
    assert any(M.BENCH in p for p in problems)
    assert any('daily' in p for p in problems)
    assert any('FRED' in p for p in problems)


def test_retries_until_the_source_answers():
    calls = []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            return pd.DataFrame(), None, None                  # empty answer, as after too many requests
        return good_market()
    out = D.with_retries(flaky, D.check_market, tries=3, wait=(0,))
    assert len(calls) == 3 and len(out[0]) == 300


def test_gives_up_with_a_clear_message():
    def broken():
        raise ConnectionError('no network')
    with pytest.raises(D.DataUnavailable, match='no network'):
        D.with_retries(broken, D.check_market, tries=2, wait=(0,))


def test_uses_the_saved_copy_when_the_source_fails(tmp_path):
    data, note = D.live_or_saved('market', good_market, cache_dir=tmp_path)
    assert note is None and (tmp_path / 'market.pkl').exists()

    def fails():
        raise D.DataUnavailable('Yahoo Finance sent no monthly prices for SPY')
    saved, note = D.live_or_saved('market', fails, cache_dir=tmp_path)
    assert len(saved[0]) == 300 and 'uses the data downloaded on' in note


def test_without_a_saved_copy_the_error_is_shown(tmp_path):
    def fails():
        raise D.DataUnavailable('FRED sent no T-bill rates')
    with pytest.raises(D.DataUnavailable):
        D.live_or_saved('market', fails, cache_dir=tmp_path)
