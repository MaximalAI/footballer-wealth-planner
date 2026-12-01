"""Client planning model for a professional footballer (Group W).

Answers the client's questions in order:
  1. How long will my high-income career last?            -> career data (Transfermarkt), exit hazards by age/position
  2. What will I earn until then, and what will I keep?    -> income path, taxes, costs, spending, savings
  3. Will my money last for the rest of my life?           -> Monte Carlo over career length AND market returns
  4. So what: which portfolio, how much can I spend, what can I change?  -> recommendation and levers

Only numpy and pandas. All assumptions live in the CLIENT dict and the ASSUMPTIONS dict.
"""
# %% imports
import numpy as np
import pandas as pd

# %% url
TM_URL = 'https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data/'   # public Transfermarkt dataset (dcaribou/transfermarkt-datasets)

# %% client
# ----------------------------------------------------------------------------------------------
# 1. Client intake (what we learn in the first meeting). Money in US dollars, today's values.
# ----------------------------------------------------------------------------------------------
CLIENT = dict(
    name='Illustrative client: Bundesliga midfielder',
    age=29,                      # age today
    position='Midfield',         # Goalkeeper / Defender / Midfield / Attack (as in the Transfermarkt data)
    contract_until_age=31,       # current contract runs until this age (club pays it even with less playing time)
    salary=2_000_000,            # gross base salary p.a.
    bonus_share=0.15,            # appearance / win bonuses, % of salary
    endorsements=150_000,        # sponsorship and image rights p.a. while playing
    tax_rate=0.45,               # effective tax rate on football income
    cost_share=0.05,             # agent, lawyer, advisor costs, % of gross income
    wealth=3_000_000,            # liquid financial wealth today
    equity_share_now=0.10,       # status quo: share of wealth in equities today (rest in cash / deposits)
    spend_active=400_000,        # spending p.a. while playing (lifestyle, family, support for relatives)
    spend_retired_share=0.75,    # spending after the career as a share of today's (lifestyle is sticky)
    side_income=120_000,         # income after the career (coaching, media, business) p.a., before tax
    side_income_until=50,        # ... until this age
    pension=30_000,              # state / player pension p.a. from pension_age, before tax
    pension_age=67,
    max_loss=0.20,               # largest fall in wealth the client says they could sit through without selling
    capital_gains_tax=0.25,      # tax on investment gains, paid only on the gain in what is sold (close to the German flat tax)
)

# %% assumptions
ASSUMPTIONS = dict(
    inflation=0.025,             # spending, side income and pension rise with inflation
    plan_to_age=95,              # plan for a long life (longevity risk), success = money lasts until then
    min_peak_value=5e6,          # career data: players whose peak market value reached EUR 5m (established top-league pros)
    last_complete_season=2023,   # seasons after this are treated as still running (players censored, not retired)
    wage_elasticity=0.5,         # wages follow only half of the market-value decline (contracts, wages are stickier)
    early_end_prob=0.01,         # chance per year that a career ends before the contract runs out (injury)
    endorse_decay=0.5,           # endorsements fall by half each year after the career ends
    side_tax_rate=0.35,          # tax on income after the career
    n_paths=5000,                # Monte Carlo paths
    block=12,                    # bootstrap block length in months (keeps 1-year return patterns intact)
    confidence=0.90,             # sustainable spending = spending that lasts until plan_to_age in 90% of paths
    seed=2270,
)


# %% career
# ----------------------------------------------------------------------------------------------
# 2. Career data
# ----------------------------------------------------------------------------------------------
def load_career_data(url=TM_URL):
    '''Players and their market-value history from the public Transfermarkt dataset (CSV over HTTPS).'''
    hdr = {'User-Agent': 'Mozilla/5.0 (GroupW student project)'}          # the server refuses requests without one
    players = pd.read_csv(url + 'players.csv.gz', parse_dates=['date_of_birth'], storage_options=hdr)
    vals = pd.read_csv(url + 'player_valuations.csv.gz', parse_dates=['date'], storage_options=hdr)
    return players, vals


def prepare_careers(players, vals, min_peak=ASSUMPTIONS['min_peak_value'], last_season=ASSUMPTIONS['last_complete_season']):
    '''One row per player: age when first observed in a covered league, age when the player left (or when observation ends).
    "Leaving" = last season in one of the ~30 covered top leagues = end of the high-income phase.'''
    p = players.dropna(subset=['date_of_birth'])
    p = p[(p['position'] != 'Missing') & (p['highest_market_value_in_eur'] >= min_peak)].copy()
    first = vals.groupby('player_id')['date'].min().rename('first_seen')
    p = p.join(first, on='player_id').dropna(subset=['first_seen'])
    p['entry_age'] = (p['first_seen'] - p['date_of_birth']).dt.days / 365.25
    p['exited'] = p['last_season'] <= last_season
    exit_date = pd.to_datetime((p['last_season'] + 1).astype(int).astype(str) + '-06-30')
    end = exit_date.where(p['exited'], pd.Timestamp(f'{last_season + 1}-06-30'))
    p['end_age'] = (end - p['date_of_birth']).dt.days / 365.25
    return p[p['end_age'] > p['entry_age']][['player_id', 'name', 'position', 'entry_age', 'end_age', 'exited',
                                             'highest_market_value_in_eur']]


def exit_hazard(careers, position=None, ages=range(17, 46)):
    '''Life table: of the players still in a top league at age a, which share leaves before age a+1?
    Players enter the table when first observed and leave it at exit or at the end of the data (censored).'''
    d = careers if position is None else careers[careers['position'] == position]
    rows = []
    for a in ages:
        at_risk = ((d['entry_age'] <= a) & (d['end_age'] > a)).sum()
        exits = (d['exited'] & (d['entry_age'] <= a) & (d['end_age'] > a) & (d['end_age'] <= a + 1)).sum()
        rows.append((a, at_risk, exits))
    lt = pd.DataFrame(rows, columns=['age', 'at_risk', 'exits']).set_index('age')
    lt['hazard'] = (lt['exits'] / lt['at_risk']).where(lt['at_risk'] >= 30)    # too few players -> unreliable
    lt['hazard'] = lt['hazard'].ffill().fillna(0).clip(0, 1)
    lt.loc[lt.index >= 42, 'hazard'] = 1.0                                          # nobody plays top-league at 42+
    return lt


def survival_from(lt, age):
    '''P(still playing at the start of each later age | playing today).'''
    h = lt['hazard'].loc[age:]
    return (1 - h).cumprod().shift(1, fill_value=1.0)


def value_growth_by_age(players, vals, careers, position=None):
    '''Median year-on-year change of a player's OWN market value (log), by age. Comparing each player with their own earlier value
    avoids the survivorship effect of comparing different players at different ages.'''
    ids = careers if position is None else careers[careers['position'] == position]
    v = vals.merge(players[['player_id', 'date_of_birth']], on='player_id').merge(ids[['player_id']], on='player_id')
    v['age'] = ((v['date'] - v['date_of_birth']).dt.days / 365.25).astype(int)
    a = v.sort_values('date').groupby(['player_id', 'age'])['market_value_in_eur'].last().reset_index()
    a['g'] = np.log(a['market_value_in_eur']).groupby(a['player_id']).diff()
    a['gap'] = a.groupby('player_id')['age'].diff()
    return a[a['gap'] == 1].groupby('age')['g'].median()


# %% cashflows
# ----------------------------------------------------------------------------------------------
# 3. Cash flows for one career length (deterministic) and for many (Monte Carlo)
# ----------------------------------------------------------------------------------------------
def salary_path(client, growth, ages, wage_elasticity=ASSUMPTIONS['wage_elasticity']):
    '''Gross salary if the client were still playing at each age: fixed until the contract ends, then it follows the
    market-value change for that age, damped by the wage elasticity.'''
    s, out = client['salary'], []
    for a in ages:
        if a >= client['contract_until_age']:
            s = s * np.exp(wage_elasticity * growth.get(a, growth.iloc[-1]))
        out.append(s)
    return np.array(out)


def cash_flows(client, growth, exit_ages, A=ASSUMPTIONS, spend_mult=1.0, active_mult=1.0):
    '''Net cash flow (after tax, costs and spending) for every path (rows) and every year from today (columns).
    exit_ages: age at which each path stops playing top-league football (earns while age < exit_age).'''
    ages = np.arange(client['age'], A['plan_to_age'])
    t = ages - client['age']
    infl = (1 + A['inflation']) ** t
    sal = salary_path(client, growth, ages)
    playing = ages[None, :] < exit_ages[:, None]                                      # paths x years
    football = (sal * (1 + client['bonus_share']) + client['endorsements'] * sal / client['salary'])[None, :] * playing
    years_since = np.clip(ages[None, :] - exit_ages[:, None], 0, None)
    endorse_after = (~playing) * client['endorsements'] * (1 - A['endorse_decay']) ** (years_since + 1)
    side = (~playing) * (ages < client['side_income_until'])[None, :] * client['side_income'] * infl[None, :]
    pension = (ages >= client['pension_age'])[None, :] * client['pension'] * infl[None, :]
    net_income = (football + endorse_after) * (1 - client['tax_rate'] - client['cost_share']) + \
        (side + pension) * (1 - A['side_tax_rate'])
    spend = np.where(playing, client['spend_active'] * active_mult,
                     client['spend_active'] * client['spend_retired_share'] * spend_mult) * infl[None, :]
    return ages, net_income, spend


def draw_exit_ages(client, lt, n, rng, A=ASSUMPTIONS):
    '''Career length per path: before the contract ends only an early end (injury) can stop the career; afterwards the
    exit hazard from the data for the client's position applies.'''
    ages = np.arange(client['age'], 46)
    h = np.array([A['early_end_prob'] if a < client['contract_until_age'] else lt['hazard'].get(a, 1.0) for a in ages])
    u = rng.random((n, len(ages)))
    stop = u < h[None, :]
    first = np.where(stop.any(axis=1), stop.argmax(axis=1), len(ages) - 1)
    return ages[first] + 1          # stops after completing the season at that age -> earns while age < exit_age


def bootstrap_returns(monthly, n, years, rng, block=ASSUMPTIONS['block']):
    '''Annual log returns for every portfolio: draw a random 12-month block of history for each year.
    The SAME blocks are used for every portfolio, so comparisons are fair (common random numbers).'''
    m = monthly.values
    starts = rng.integers(0, len(m) - block + 1, size=(n, years))
    csum = np.vstack([np.zeros(m.shape[1]), np.cumsum(m, axis=0)])
    ann = csum[starts + block] - csum[starts]                                           # n x years x portfolios
    return {c: ann[:, :, j] for j, c in enumerate(monthly.columns)}


def simulate(client, r, net_income, spend):
    '''Wealth paths: cash flows at the start of each year, then the year's return. Ruin = wealth cannot cover spending.
    Tax on investment gains (client['capital_gains_tax']) is paid only when assets are sold, and only on the gain in what
    is sold: cost basis B tracks what was paid in; a sale of s realises the gain s * (1 - B / W). Losses realised in a sale
    are carried forward and offset later gains. Gains are not taxed while the assets are held. tax = 0: no change.'''
    tax = client.get('capital_gains_tax', 0.0)
    n, T = net_income.shape
    W = np.empty((n, T + 1)); W[:, 0] = client['wealth']
    B = np.full(n, float(client['wealth']))               # cost basis: today's wealth counts as bought at today's value
    L = np.zeros(n)                                         # realised losses not yet used (loss carry-forward), in $
    ruined = np.zeros(n, dtype=bool); ruin_t = np.full(n, np.nan)
    for t in range(T):
        w, flow = W[:, t], net_income[:, t] - spend[:, t]
        buy, need = np.maximum(flow, 0.0), np.maximum(-flow, 0.0)          # saving buys assets, a shortfall sells assets
        g = np.where(w > 0, 1 - B / np.where(w > 0, w, 1.0), 0.0)           # gain share of every dollar sold
        net_all = w - tax * np.maximum(w - B - L, 0.0)                      # cash from selling everything, after tax
        newly = (need > net_all + 1e-9) & ~ruined
        ruin_t[newly] = t; ruined |= newly
        covered = need * g <= L                                             # gain on the sale fully offset by old losses
        sell = np.where((g > 0) & ~covered, (need - tax * L) / (1 - tax * g), need)
        sell = np.minimum(sell, w)
        L = np.where(g > 0, np.maximum(L - sell * g, 0.0), L + sell * np.maximum(-g, 0.0))
        B = np.where(w > 0, B * (1 - sell / np.where(w > 0, w, 1.0)), 0.0) + buy
        x = w - sell + buy
        W[:, t + 1] = np.where(ruined, 0.0, x * np.exp(r[:, t]))
        B = np.where(ruined, 0.0, B)
    return W, ruined, ruin_t


def mix(r_a, r_b, w):
    '''Annual log return of a portfolio with weight w in a and 1-w in b, rebalanced once a year.'''
    return np.log(w * np.exp(r_a) + (1 - w) * np.exp(r_b))


def sustainable_spending(client, growth, exits, r, A=ASSUMPTIONS, tol=1e-4):
    '''Largest post-career spending (multiple of the planned level) that lasts to plan_to_age in A['confidence'] of paths.
    0 if even no spending after the career fails (the money already runs out while playing). The upper end doubles until
    it no longer works, so wealthy clients are not capped.'''
    def ok(m):
        _, inc, sp = cash_flows(client, growth, exits, A, spend_mult=m)
        return 1 - simulate(client, r, inc, sp)[1].mean() >= A['confidence']
    if not ok(0.0):
        return 0.0
    lo, hi = 0.0, 1.0
    while ok(hi) and hi < 1e4:
        lo, hi = hi, hi * 2
    while hi - lo > tol * max(hi, 1.0):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    return lo


def career_paths(client, careers, players, vals, A=ASSUMPTIONS, n=None):
    '''Career length and cash flows for n simulated careers (no market returns yet).'''
    n = n or A['n_paths']
    rng = np.random.default_rng(A['seed'])
    lt = exit_hazard(careers, client['position'])
    growth = value_growth_by_age(players, vals, careers, client['position'])
    exits = draw_exit_ages(client, lt, n, rng, A)
    ages, inc, sp = cash_flows(client, growth, exits, A)
    return lt, growth, exits, ages, inc, sp, rng


def expected_cashflows(client, ages, inc, sp, exits, A=ASSUMPTIONS):
    '''Average over all simulated careers, in today's dollars.'''
    defl = (1 + A['inflation']) ** (ages - client['age'])
    return pd.DataFrame({'age': ages, 'income': inc.mean(0) / defl, 'spending': sp.mean(0) / defl,
                         'playing': (ages[None, :] < exits[:, None]).mean(0)}).set_index('age')


# %% plan
# ----------------------------------------------------------------------------------------------
# 4. The full plan: everything the client (and the dashboard) needs in one call
# ----------------------------------------------------------------------------------------------
def make_plan(client, careers, players, vals, monthly, A=ASSUMPTIONS, n=None):
    '''Runs the Monte Carlo for every portfolio in `monthly` (+ the client's status quo) and returns tables for the
    recommendation. Wealth is reported in today's dollars (deflated with the assumed inflation).'''
    n = n or A['n_paths']
    lt, growth, exits, ages, inc, sp, rng = career_paths(client, careers, players, vals, A, n)
    R = bootstrap_returns(monthly, n, len(ages), rng, A['block'])
    sq = f"Status quo ({client['equity_share_now']:.0%} equities)"
    R[sq] = mix(R['S&P 500'], R['Treasury bills'], client['equity_share_now'])
    deflator = (1 + A['inflation']) ** np.arange(len(ages) + 1)

    def mdd_hist(k):
        if k == sq:
            m = np.log(client['equity_share_now'] * np.exp(monthly['S&P 500']) + (1 - client['equity_share_now']) * np.exp(monthly['Treasury bills']))
        else:
            m = monthly[k]
        v = np.exp(np.concatenate([[0.0], m.cumsum().values]))
        return (1 - v / np.maximum.accumulate(v)).max()

    rows, paths = {}, {}
    for k, r in R.items():
        W, ruined, ruin_t = simulate(client, r, inc, sp)
        Wr = W / deflator[None, :]
        i_ret = int(np.median(exits)) - client['age']
        rows[k] = {
            'Success: money lasts to %d' % A['plan_to_age']: 1 - ruined.mean(),
            'Median age money runs out (if it does)': client['age'] + np.nanmedian(ruin_t) if ruined.any() else np.nan,
            'Median wealth at career end ($m, today)': np.median(Wr[:, i_ret]) / 1e6,
            'Median wealth at 67 ($m, today)': np.median(Wr[:, 67 - client['age']]) / 1e6,
            'Bad case (10%) wealth at 67 ($m, today)': np.percentile(Wr[:, 67 - client['age']], 10) / 1e6,
            'Historical max drawdown': mdd_hist(k),
        }
        paths[k] = Wr
    table = pd.DataFrame(rows).T
    spend_plan = client['spend_active'] * client['spend_retired_share']
    table['Sustainable spending after career ($k p.a., today)'] = [
        sustainable_spending(client, growth, exits, R[k], A) * spend_plan / 1e3 for k in table.index]
    # recommendation: highest success within the loss limit; ties: higher sustainable spending, then the money lasts longer
    ok = table[table['Historical max drawdown'] <= client['max_loss'] + 1e-9].copy()
    ok['_lasts'] = ok['Median age money runs out (if it does)'].fillna(np.inf)
    best = ok.sort_values(['Success: money lasts to %d' % A['plan_to_age'], 'Sustainable spending after career ($k p.a., today)',
                           '_lasts'], ascending=False).index[0] if len(ok) else sq

    # levers: what changes the success probability of the recommended portfolio?
    S = lambda c=client, e=exits, r=R[best], **kw: 1 - simulate(c, r, *cash_flows(c, growth, e, A, **kw)[1:])[1].mean()
    base = S()
    levers = {
        'Play one more season': S(e=exits + 1),
        'Career ends 2 years earlier (injury)': S(e=np.maximum(exits - 2, client['age'] + 1)),
        'Spend 10% less while playing': S(active_mult=0.9),
        'Spend 10% less after the career': S(spend_mult=0.9),
        'No income after the career': S(c=dict(client, side_income=0)),
    }
    levers = (pd.Series(levers) - base).sort_values()
    exp_cf = expected_cashflows(client, ages, inc, sp, exits, A)
    return dict(table=table, best=best, status_quo=sq, levers=levers, base=base, paths=paths, ages=ages,
                exits=exits, lifetable=lt, growth=growth, cashflow=exp_cf)


def status_quo_summary(client, plan, A=ASSUMPTIONS):
    '''Deterministic numbers for the first meeting, along the median career.'''
    cf = plan['cashflow']
    ex = int(np.median(plan['exits']))
    life_income = cf['income'].sum()
    before_exit = cf.loc[:ex - 1, 'income'].sum()
    sav = (cf['income'] - cf['spending']).loc[:ex - 1]
    return pd.Series({
        'Median age at end of top-flight career': ex,
        'Chance of still playing at 35': (plan['exits'] > 35).mean(),
        'Years of high income left (median)': ex - client['age'],
        'Share of lifetime income earned before then': before_exit / life_income,
        'Average savings p.a. while playing ($k, today)': sav.mean() / 1e3,
        'Spending after career ($k p.a., today)': client['spend_active'] * client['spend_retired_share'] / 1e3,
        'Years the money must last after the career': A['plan_to_age'] - ex,
    })
