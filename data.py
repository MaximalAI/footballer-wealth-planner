"""Loading the market and career data for the app: retries, checks and a local fallback copy.

The download functions themselves are the notebook's (core.load_market_data, planner.load_career_data). This module only
makes them safe for an app that many people start: a source that answers with empty data (for example Yahoo Finance after
too many requests) is retried, checked, and if it still fails, the last good copy on this computer is used.
No streamlit here, so everything can be tested.
"""
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

import core as M
import planner as P

CACHE_DIR = Path.home() / '.cache' / 'footballer-wealth-planner'     # outside the repository, never committed
MIN_MONTHS = 250            # monthly prices needed per ticker (the sample starts in 2001)
MIN_DAYS = 4000             # daily SPY prices needed for the volatility estimate
MIN_UNIVERSE = 200          # months of portfolio returns needed after cleaning
MIN_CAREERS = 1000          # players needed for the career life table


class DataUnavailable(Exception):
    """A data source did not deliver usable data."""


def check_market(prices, daily, rf):
    """List of problems with downloaded market data (empty list = data are fine)."""
    problems = []
    for t in [M.EQUITY, M.SAFE, M.BOND, M.BENCH]:
        if prices is None or t not in prices or prices[t].notna().sum() < MIN_MONTHS:
            problems.append(f'Yahoo Finance sent no monthly prices for {t}')
    if daily is None or len(pd.Series(daily).dropna()) < MIN_DAYS:
        problems.append('Yahoo Finance sent no daily prices for SPY')
    if rf is None or pd.Series(rf).dropna().empty:
        problems.append('FRED sent no T-bill rates')
    return problems


def check_careers(players, vals, careers):
    problems = []
    if players is None or len(players) == 0 or vals is None or len(vals) == 0:
        problems.append('The Transfermarkt dataset sent no players or market values')
    elif careers is None or len(careers) < MIN_CAREERS:
        problems.append('Too few complete careers in the Transfermarkt dataset')
    return problems


def with_retries(load, check, source='', tries=3, wait=(2, 5, 0)):
    """Call load() until check(*result) reports no problems; raise DataUnavailable with the last problems otherwise."""
    problems = []
    for i in range(tries):
        try:
            out = load()
            problems = check(*out)
            if not problems:
                return out
        except Exception as e:                                   # network errors, HTTP errors, parsing errors
            problems = [f'{source + ": " if source else ""}no answer ({type(e).__name__}{": " + str(e) if str(e) else ""})']
        if i < tries - 1:
            time.sleep(wait[min(i, len(wait) - 1)])
    raise DataUnavailable('; '.join(problems))


def live_or_saved(name, load_live, cache_dir=None, label='A data source'):
    """Live data if possible (and save a copy); otherwise the saved copy with a note. Returns (data, note or None)."""
    folder = Path(cache_dir) if cache_dir else CACHE_DIR
    path = folder / f'{name}.pkl'
    try:
        out = load_live()
        try:
            folder.mkdir(parents=True, exist_ok=True)
            pd.to_pickle(out, path)
        except OSError:
            pass                                                 # no writable home folder: run without a copy
        return out, None
    except DataUnavailable as e:
        if path.exists():
            saved = datetime.fromtimestamp(path.stat().st_mtime).strftime('%d %b %Y, %H:%M')
            return pd.read_pickle(path), f'{label} did not answer, so the app uses the data downloaded on {saved}.'
        raise


def market():
    """(prices, daily, rf, universe, note): the notebook's market data and the monthly returns of every portfolio."""
    (prices, daily, rf), note = live_or_saved('market', lambda: with_retries(M.load_market_data, check_market, 'Yahoo Finance or FRED'),
                                             label='Yahoo Finance or FRED')
    universe = M.market_universe(prices, daily, rf)
    if len(universe) < MIN_UNIVERSE:
        raise DataUnavailable('The market data are too short after cleaning')
    return prices, daily, rf, universe, note


def careers():
    """(players, vals, careers, note) from the public Transfermarkt dataset."""
    def load():
        players, vals = P.load_career_data()
        return players, vals, P.prepare_careers(players, vals)
    (players, vals, car), note = live_or_saved('careers', lambda: with_retries(load, check_careers, 'Transfermarkt dataset'),
                                               label='The Transfermarkt dataset')
    return players, vals, car, note
