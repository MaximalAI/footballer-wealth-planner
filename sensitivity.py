"""Sensitivity of the plan: how the chance that the money lasts changes when one input changes.

The market draws are taken before tax; success() applies the client's tax on investment gains (planner.after_tax).

Built only from the notebook's functions in planner.py, with the SAME career draws and market draws as make_plan
(same seed, same order of random numbers), so the base case equals the success rate in the plan table.
"""
import numpy as np
import pandas as pd

import planner as P


def setup(client, careers, players, vals, monthly, A=P.ASSUMPTIONS, n=None):
    """Career draws, market draws and value growth exactly as in planner.make_plan."""
    n = n or A['n_paths']
    lt, growth, exits, ages, inc, sp, rng = P.career_paths(client, careers, players, vals, A, n)
    R = P.bootstrap_returns(monthly, n, len(ages), rng, A['block'])
    sq = f"Status quo ({client['equity_share_now']:.0%} equities)"
    R[sq] = P.mix(R['S&P 500'], R['Treasury bills'], client['equity_share_now'])
    return growth, exits, R          # before tax on investment gains; the tax is applied in success()


def _r(client, r):
    return P.after_tax(r, client.get('capital_gains_tax', 0.0))


def success(client, growth, exits, r, A=P.ASSUMPTIONS, **kw):
    """Share of scenarios in which the money lasts to plan_to_age."""
    _, inc, sp = P.cash_flows(client, growth, exits, A, **kw)
    return 1 - P.simulate(client, _r(client, r), inc, sp)[1].mean()


def levers(client, growth, exits, r, A=P.ASSUMPTIONS):
    """Change in the success rate (percentage points) for one change at a time, sorted from worst to best."""
    floor = client['age'] + 1
    cases = {
        'Career ends 2 years earlier (injury)': dict(e=np.maximum(exits - 2, floor)),
        'Career ends 1 year earlier': dict(e=np.maximum(exits - 1, floor)),
        'Play one more season': dict(e=exits + 1),
        'Play two more seasons': dict(e=exits + 2),
        'Spend 10% more after the career': dict(spend_mult=1.1),
        'Spend 10% less after the career': dict(spend_mult=0.9),
        'Spend 10% less while playing': dict(active_mult=0.9),
        'No income after the career': dict(c=dict(client, side_income=0)),
        'Side income until 60 instead of ' + str(client['side_income_until']): dict(c=dict(client, side_income_until=60)),
        'Tax rate 5 points higher': dict(c=dict(client, tax_rate=min(client['tax_rate'] + 0.05, 0.95))),
        'Inflation 1 point higher (3.5%)': dict(A=dict(A, inflation=A['inflation'] + 0.01)),
        'No pension': dict(c=dict(client, pension=0)),
        'Tax on investment gains 10 points higher': dict(c=dict(client, capital_gains_tax=min(client.get('capital_gains_tax', 0.0) + 0.1, 0.9))),
        'No tax on investment gains': dict(c=dict(client, capital_gains_tax=0.0)),
    }
    base = success(client, growth, exits, r, A)
    out = {}
    for name, kw in cases.items():
        c, e, a = kw.pop('c', client), kw.pop('e', exits), kw.pop('A', A)
        out[name] = (success(c, growth, e, r, a, **kw) - base) * 100
    return base, pd.Series(out).sort_values()


def grid(client, growth, exits, r, A=P.ASSUMPTIONS, spend_shares=(0.6, 0.7, 0.8, 0.9, 1.0, 1.1), shifts=(-2, -1, 0, 1, 2)):
    """Two-way table: success rate for post-career spending (% of today, rows) x career length change (years, columns)."""
    floor = client['age'] + 1
    rows = {}
    for s in spend_shares:
        c = dict(client, spend_retired_share=s)
        rows[s] = {d: success(c, growth, np.maximum(exits + d, floor), r, A) for d in shifts}
    return pd.DataFrame(rows).T


def sample_paths(paths, k=60):
    """A few wealth paths (rows) for the Monte Carlo chart plus the 10th, 50th and 90th percentile."""
    idx = np.linspace(0, len(paths) - 1, k).astype(int)
    return paths[idx], np.percentile(paths, [10, 50, 90], axis=0)
