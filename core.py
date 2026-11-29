"""Market side of the app: the SAME backtest and performance functions as GroupW_Notebook_v2.ipynb (Sections 4 to 8)."""
import numpy as np
import pandas as pd
import yfinance as yf

DATA_START, BT_START, END = '2001-01-01', '2002-08-01', '2026-11-01'
EQUITY, SAFE, BOND, BENCH = 'SPY', 'SHY', 'IEF', '^SP500TR'
WINDOW, VOL_WINDOW, LAG, TC = 10, 60, 1, 0.001
FRED_URL = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=TB3MS'


def load_market_data():
    tickers = [EQUITY, SAFE, BOND, BENCH]
    raw = yf.download(tickers, start=DATA_START, end=END, interval='1mo', auto_adjust=True, progress=False)
    prices = raw['Close'][tickers].copy()
    if prices.index.tz is not None:
        prices.index = prices.index.tz_localize(None)
    prices = prices.groupby(prices.index.to_period('M')).last()
    prices.index = prices.index.to_timestamp()
    raw_d = yf.download(EQUITY, start=DATA_START, end=END, interval='1d', auto_adjust=True, progress=False)
    daily = raw_d['Close']
    daily = (daily[EQUITY] if isinstance(daily, pd.DataFrame) else daily).dropna()
    if daily.index.tz is not None:
        daily.index = daily.index.tz_localize(None)
    tb3 = pd.read_csv(FRED_URL, index_col=0, parse_dates=True)
    tb3 = pd.to_numeric(tb3.iloc[:, 0], errors='coerce')
    rf = (np.log(1 + tb3 / 100) / 12).shift(1).rename('rf')
    return prices, daily, rf


def realized_vol(daily, window=VOL_WINDOW):
    v = np.log(daily).diff(1).rolling(window).std() * np.sqrt(252)
    v = v.groupby(v.index.to_period('M')).last()
    v.index = v.index.to_timestamp()
    return v


def run_portfolio(w, R_eq, R_safe, tc=TC):
    df = pd.DataFrame({'w_eq': w, 'R_eq': R_eq, 'R_safe': R_safe}).dropna()
    df['R_gross'] = df['w_eq'] * df['R_eq'] + (1 - df['w_eq']) * df['R_safe']
    w_drift = df['w_eq'] * (1 + df['R_eq']) / (1 + df['R_gross'])
    df['turnover'] = (2 * (df['w_eq'] - w_drift.shift(1)).abs()).fillna(0)
    df['gross'] = np.log1p(df['R_gross'])
    df['tc'] = df['turnover'] * tc
    df['net'] = df['gross'] - df['tc']
    return df


def backtest(prices, daily, window=WINDOW, target_vol=0.10, vol_window=VOL_WINDOW, lag=LAG,
             tc=TC, safe=SAFE, vol_target=True, start=BT_START):
    px = prices[EQUITY]
    sma = px.rolling(window).mean()
    trend = (px > sma).astype(float).where(sma.notna())
    vol = realized_vol(daily, vol_window).reindex(px.index)
    scale = (target_vol / vol).clip(upper=1.0) if vol_target else pd.Series(1.0, index=px.index)
    decision = trend * scale
    w = decision.shift(lag)
    R = prices[[EQUITY, safe]].pct_change()
    df = run_portfolio(w.loc[start:], R[EQUITY].loc[start:], R[safe].loc[start:], tc)
    df['trend'], df['vol'], df['decision'] = trend, vol, decision
    return df


def max_drawdown(r):
    value = np.exp(r.cumsum())
    value = pd.concat([pd.Series([1.0]), value.reset_index(drop=True)])
    hwm = value.cummax()
    return ((hwm - value) / hwm).max()


def info_ratio(r, rb):
    a = r - rb
    return 12 * a.mean() / (np.sqrt(12) * a.std()) if a.std() > 0 else np.nan


def performance(r, rf, rm, r6040):
    ex, exm = r - rf, rm - rf
    beta = ex.cov(exm) / exm.var()
    return pd.Series({
        'Ann. average return': 12 * r.mean(), 'Volatility': np.sqrt(12) * r.std(),
        'Sharpe ratio': 12 * ex.mean() / (np.sqrt(12) * ex.std()),
        'Alpha (ann.)': 12 * (ex.mean() - beta * exm.mean()), 'Beta': beta,
        'IR vs. S&P 500': info_ratio(r, rm), 'IR vs. 60/40': info_ratio(r, r6040),
        'Max. drawdown': max_drawdown(r)})


def market_universe(prices, daily, rf, targets=(0.08, 0.10, 0.12, 0.15)):
    '''Monthly net log returns of every portfolio we can offer, on the strategy's sample.'''
    base = backtest(prices, daily)
    idx = base.index
    R = prices.pct_change()
    bench = np.log(prices[BENCH]).diff(1).loc[idx]
    b6040 = run_portfolio(pd.Series(0.6, index=idx), R[EQUITY].loc[idx], R[BOND].loc[idx])['net']
    pf = pd.DataFrame({'Treasury bills': rf.reindex(idx), '60/40': b6040, 'S&P 500': bench,
                       **{f'Strategy {tv:.0%}': backtest(prices, daily, target_vol=tv)['net'] for tv in targets}}).dropna()
    return pf
