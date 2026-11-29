"""Footballer Wealth Planner (Group W, 2270 Financial Modeling).

A dashboard around the same functions as GroupW_Notebook_v2.ipynb: enter a client, see how long his career will last,
what he keeps, whether his money lasts, and which portfolio we recommend.
Run locally:  uv run streamlit run app.py
"""
import numpy as np
import pandas as pd
import altair as alt
import streamlit as st
from pathlib import Path

import core as M          # market data, backtest, performance (same code as notebook Sections 4-8)
import planner as P       # client planning model (same code as notebook Sections 1-3, 12-13)

LOGO = str(Path(__file__).parent / 'assets' / 'novasbe_logo.png')
st.set_page_config(page_title='Footballer Wealth Planner · Nova SBE · Group W', page_icon=LOGO, layout='wide')

# colour scheme inspired by the UBS Wealth Management web guidelines (UBS Red, black, bronze, warm greys, ivory)
RED, LIGHTRED, BRONZE, INK, GREY, LIGHTGREY = '#E60000', '#F19999', '#AF8626', '#1C1C1C', '#8E8D83', '#CCCABC'
LAGOON, BORDEAUX, IVORY, LIMESTONE = '#0084B3', '#BD000C', '#F4F3EE', '#F7F3DD'
STRAT_SHADES = {'8%': '#F5B5B5', '10%': '#E60000', '12%': '#B30000', '15%': '#7A0007'}
SANS = 'Arial, Helvetica, "Liberation Sans", sans-serif'
SERIF = 'Georgia, "Times New Roman", "Liberation Serif", serif'
st.markdown("""
<style>
  html, body, [class*="css"], .stMarkdown, .stText, label, p, li {font-family: Arial, Helvetica, "Liberation Sans", sans-serif;}
  .block-container {padding-top: 3.2rem; padding-bottom: 1rem; max-width: 1380px;}
  h1, h2, h3 {font-family: Georgia, "Times New Roman", "Liberation Serif", serif !important; font-weight: 600 !important; color: #1C1C1C;}
  h1 {font-size: 1.75rem !important; margin: 0 !important; padding: 0 !important;}
  [data-testid="stSidebar"] h3 {font-size: 1.05rem !important; margin-top: 0.6rem;}
  [data-testid="stMetric"] {background: #FFFFFF; border: 1px solid #E5E3DC; border-top: 3px solid #E60000; border-radius: 2px;
                             padding: 10px 14px; min-height: 118px; height: 118px; box-sizing: border-box; overflow: hidden;}
  [data-testid="stMetricDelta"] {margin-top: 2px;}
  [data-testid="stMetricLabel"] p {font-size: 0.82rem; color: #5A5D5C;}
  [data-testid="stMetricValue"] {font-size: 1.45rem; font-family: Georgia, "Times New Roman", serif;}
  .stTabs [data-baseweb="tab"] {font-size: 0.95rem; padding: 8px 18px 8px 0;}
  .reco {background: #F4F3EE; border-left: 3px solid #E60000; padding: 14px 18px; line-height: 1.55;}
  .bad {background: #FFFFFF; border: 1px solid #E5E3DC; border-left: 3px solid #1C1C1C; padding: 14px 18px; line-height: 1.55;}
  .rule {border-top: 1px solid #E5E3DC; margin: 6px 0 2px 0;}
  .foot {color: #7A7870; font-size: 0.75rem; line-height: 1.4;}
</style>""", unsafe_allow_html=True)


def pf_color(k):
    if k.startswith('Strategy'):
        return STRAT_SHADES.get(k.split()[1], RED)
    return {'60/40': BRONZE, 'S&P 500': INK, 'Treasury bills': GREY}.get(k, '#B8B6AA')


def pf_label(k):
    return k.replace('Strategy ', 'Strategy, vol target ') if k.startswith('Strategy') else k


# ------------------------------------------------------------------ data (cached once per session)
@st.cache_resource(show_spinner='Loading Transfermarkt career data ...')
def career_data():
    players, vals = P.load_career_data()
    return players, vals, P.prepare_careers(players, vals)


@st.cache_resource(show_spinner='Loading market data and running the backtests ...')
def market_data():
    prices, daily, rf = M.load_market_data()
    return prices, daily, rf, M.market_universe(prices, daily, rf)


@st.cache_data(show_spinner='Simulating 5,000 lives ...')
def run_plan(client_items, n=None):          # n=None -> same 5,000 paths and seed as the notebook
    players, vals, careers = career_data()
    plan = P.make_plan(dict(client_items), careers, players, vals, market_data()[3], n=n)
    plan.pop('paths_full', None)
    plan['fan'] = {k: np.percentile(np.maximum(v / 1e6, 0.3), [10, 50, 90], axis=0) for k, v in plan['paths'].items()}
    plan.pop('paths')
    return plan


# ------------------------------------------------------------------ sidebar: client intake
with st.sidebar:
    st.logo(LOGO, size='large')
    st.markdown('### Client intake')
    name = st.text_input('Client', 'Bundesliga midfielder')
    c1, c2 = st.columns(2)
    age = c1.number_input('Age today', 18, 40, 29)
    position = c2.selectbox('Position', ['Goalkeeper', 'Defender', 'Midfield', 'Attack'], index=2)
    contract = st.slider('Contract runs until age', age, 40, max(age, 31))
    st.markdown('### Income while playing')
    salary = st.number_input('Gross salary, $ p.a.', 0, 50_000_000, 2_000_000, step=100_000)
    c1, c2 = st.columns(2)
    bonus = c1.number_input('Bonus, %', 0, 100, 15) / 100
    endorse = c2.number_input('Sponsoring, $', 0, 20_000_000, 150_000, step=50_000)
    c1, c2 = st.columns(2)
    tax = c1.number_input('Tax, %', 0, 70, 45) / 100
    costs = c2.number_input('Fees, %', 0, 30, 5) / 100
    st.markdown('### Wealth and spending')
    wealth = st.number_input('Liquid wealth today ($)', 0, 500_000_000, 3_000_000, step=250_000)
    eq_now = st.slider('Share in equities today', 0, 100, 10, format='%d%%') / 100
    spend = st.number_input('Spending while playing ($ p.a.)', 0, 20_000_000, 400_000, step=25_000)
    spend_ret = st.slider('Spending after the career, % of today', 30, 120, 75, format='%d%%') / 100
    st.markdown('### After the career')
    c1, c2 = st.columns(2)
    side = c1.number_input('Side income ($ p.a.)', 0, 5_000_000, 120_000, step=10_000)
    side_until = c2.number_input('... until age', 30, 80, 50)
    pension = st.number_input('Pension from 67 ($ p.a.)', 0, 500_000, 30_000, step=5_000)
    st.markdown('### Risk')
    max_loss = st.slider('Largest loss he could sit through', 5, 60, 20, format='%d%%') / 100

client = dict(name=name, age=int(age), position=position, contract_until_age=int(contract), salary=salary, bonus_share=bonus,
              endorsements=endorse, tax_rate=tax, cost_share=costs, wealth=wealth, equity_share_now=eq_now, spend_active=spend,
              spend_retired_share=spend_ret, side_income=side, side_income_until=int(side_until), pension=pension,
              pension_age=67, max_loss=max_loss)
plan = run_plan(tuple(client.items()))
A = P.ASSUMPTIONS
tab = plan['table']
SUCC = [c for c in tab.columns if c.startswith('Success')][0]
SUST = [c for c in tab.columns if c.startswith('Sustainable')][0]
best, sq = plan['best'], plan['status_quo']
med_exit = int(np.median(plan['exits']))
plan_spend = spend * spend_ret / 1e3

# ------------------------------------------------------------------ header and KPI row
st.title('Footballer Wealth Planner')
st.caption(f'{name}, {age}, {position.lower()} · Group W · 2270 Financial Modeling · career data: Transfermarkt · '
           f'markets: Yahoo Finance, FRED, Aug 2002 to Oct 2026')
k = st.columns(5)
sq_ok = tab.loc[sq, SUCC] >= 0.5
k[0].metric('Career ends (median)', f'age {med_exit}', f'{med_exit - age} years left', delta_color='off', delta_arrow='off')
k[1].metric('Status quo: lasts to 95', f'{tab.loc[sq, SUCC]:.0%}',
            'of scenarios' if sq_ok else f"gone at {tab.loc[sq, 'Median age money runs out (if it does)']:.0f}",
            delta_color='off' if sq_ok else 'inverse', delta_arrow='off')
k[2].metric('Recommended', pf_label(best).replace('Strategy, ', ''), f'worst loss {tab.loc[best, "Historical max drawdown"]:.0%}',
            delta_color='off', delta_arrow='off')
k[3].metric('Recommended: lasts to 95', f'{tab.loc[best, SUCC]:.0%}', f'{(tab.loc[best, SUCC] - tab.loc[sq, SUCC]) * 100:+.0f} pp')
k[4].metric('Sustainable spending', f'${tab.loc[best, SUST]:,.0f}k', f'{tab.loc[best, SUST] - plan_spend:+,.0f}k vs. plan')

t1, t2, t3, t4, t5 = st.tabs(['Career', 'Status quo', 'Strategy', 'Financial plan', 'Recommendation'])
axis = dict(gridColor='#E5E3DC', domainColor='#CCCABC', labelColor='#5A5D5C', titleColor='#5A5D5C', tickColor='#CCCABC',
            labelFont=SANS, titleFont=SANS, titleFontWeight='normal')
TITLE = dict(anchor='start', fontSize=15, font=SERIF, fontWeight='normal', color=INK)

# ------------------------------------------------------------------ tab 1: career
with t1:
    players, vals, careers = career_data()
    rows = []
    for pos in ['Goalkeeper', 'Defender', 'Midfield', 'Attack']:
        ex = P.draw_exit_ages(dict(client, position=pos), P.exit_hazard(careers, pos), 3000, np.random.default_rng(1))
        for a in range(age, 42):
            rows.append(dict(age=a, position=pos + (' (him)' if pos == position else ''), still=(ex > a).mean(), him=pos == position))
    surv = pd.DataFrame(rows)
    g = plan['growth'].loc[19:38]
    mv = pd.DataFrame({'age': g.index, 'Market value (data)': 100 * np.exp(g.cumsum()) / np.exp(g.cumsum()).max(),
                       'Salary (assumed, 50% of the fall)': 100 * np.exp(0.5 * g.cumsum()) / np.exp(0.5 * g.cumsum()).max()})
    c1, c2 = st.columns([1.25, 1])
    with c1:
        st.markdown('##### Probability of still playing top-flight, by age')
        ch = alt.Chart(surv).mark_line(strokeWidth=2).encode(
            x=alt.X('age:Q', title='Age', scale=alt.Scale(domain=[age, 41], zero=False, nice=False)),
            y=alt.Y('still:Q', title=None, axis=alt.Axis(format='%')),
            color=alt.Color('position:N', scale=alt.Scale(domain=[p + (' (him)' if p == position else '') for p in ['Goalkeeper', 'Defender', 'Midfield', 'Attack']],
                                                         range=[RED if p == position else LIGHTGREY for p in ['Goalkeeper', 'Defender', 'Midfield', 'Attack']]),
                            legend=alt.Legend(orient='top', title=None, labelLimit=200)),
            strokeWidth=alt.condition('datum.him', alt.value(3.5), alt.value(1.5)),
            tooltip=['position', 'age', alt.Tooltip('still:Q', format='.0%')])
        contract_band = alt.Chart(pd.DataFrame({'a': [age], 'b': [contract]})).mark_rect(color=IVORY).encode(
            x=alt.X('a:Q', scale=alt.Scale(domain=[age, 41], zero=False, nice=False)), x2='b:Q')
        st.altair_chart((contract_band + ch).properties(height=330).configure_axis(**axis), width='stretch')
    with c2:
        st.markdown('##### Market value and assumed salary (peak = 100)')
        mvl = mv.melt('age', var_name='series', value_name='index')
        ch = alt.Chart(mvl).mark_line(strokeWidth=2.5).encode(
            x=alt.X('age:Q', title='Age'), y=alt.Y('index:Q', title=None),
            color=alt.Color('series:N', scale=alt.Scale(range=[BRONZE, INK]), legend=alt.Legend(orient='top', title=None, labelLimit=300)),
            strokeDash=alt.StrokeDash('series:N', scale=alt.Scale(range=[[1, 0], [6, 3]]), legend=None))
        rule = alt.Chart(pd.DataFrame({'x': [age]})).mark_rule(color=GREY, strokeDash=[2, 2]).encode(x='x:Q')
        st.altair_chart((ch + rule).properties(height=330).configure_axis(**axis), width='stretch')
    st.caption(f'Life table from {len(careers):,} established professionals (peak market value ≥ €5m) in the public Transfermarkt dataset. '
               'Grey band: current contract (only a career-ending injury can stop him before it runs out).')

# ------------------------------------------------------------------ tab 2: status quo
with t2:
    cf = plan['cashflow'].reset_index()
    cf[['income', 'spending']] /= 1e3
    cf['phase'] = np.where(cf['age'] < med_exit, 'Net income while playing', 'Net income after (side job, pension)')
    share = cf.loc[cf.age < med_exit, 'income'].sum() / cf['income'].sum()
    gap = (cf['spending'] - cf['income']).loc[cf.age >= med_exit].clip(lower=0).sum() / 1e3
    savings = (cf['income'] - cf['spending']).loc[cf.age < med_exit].mean()
    k = st.columns(4)
    k[0].metric('Lifetime income earned before ' + str(med_exit), f'{share:.0%}', 'of remaining income', delta_color='off', delta_arrow='off')
    k[1].metric('Savings p.a. while playing', f'${savings:,.0f}k', "today's dollars", delta_color='off', delta_arrow='off')
    k[2].metric('Spending after the career', f'${plan_spend:,.0f}k p.a.', f'{spend_ret:.0%} of today', delta_color='off', delta_arrow='off')
    k[3].metric('Spending not covered by income', f'${gap:,.1f}m', 'from savings and returns', delta_color='off', delta_arrow='off')
    bars = alt.Chart(cf).mark_bar(size=9, cornerRadiusTopLeft=2, cornerRadiusTopRight=2).encode(
        x=alt.X('age:Q', title='Age', scale=alt.Scale(domain=[age - 1, A['plan_to_age']], nice=False, zero=False)),
        y=alt.Y('income:Q', title="$k per year, today's dollars", axis=alt.Axis(format=',.0f')),
        color=alt.Color('phase:N', scale=alt.Scale(domain=['Net income while playing', 'Net income after (side job, pension)'], range=[GREY, LIGHTGREY]),
                        legend=alt.Legend(orient='top', title=None, labelLimit=300)),
        tooltip=['age', alt.Tooltip('income:Q', format=',.0f'), alt.Tooltip('spending:Q', format=',.0f')])
    line = alt.Chart(cf).mark_line(color=RED, strokeWidth=2.5, interpolate='step-after').encode(
        x=alt.X('age:Q', scale=alt.Scale(domain=[age - 1, A['plan_to_age']], nice=False, zero=False)), y='spending:Q')
    st.altair_chart((bars + line).properties(height=360, title='Projected net income (bars) and spending (line), today\'s dollars')
                    .configure_axis(**axis).configure_title(**TITLE), width='stretch')

# ------------------------------------------------------------------ tab 3: strategy
with t3:
    prices, daily, rf, universe = market_data()
    tv = st.radio('Volatility target', ['8%', '10%', '12%', '15%'], index=['8%', '10%', '12%', '15%'].index(best.split()[1]) if best.startswith('Strategy') else 1,
                  horizontal=True)
    sel = f'Strategy {tv}'
    show = [sel, '60/40', 'S&P 500']
    growth = np.exp(universe[show].cumsum())
    growth.index.name = 'date'
    gl = growth.reset_index().melt('date', var_name='portfolio', value_name='value')
    c1, c2 = st.columns([1.5, 1])
    with c1:
        ch = alt.Chart(gl).mark_line(strokeWidth=2).encode(
            x=alt.X('date:T', title=None), y=alt.Y('value:Q', title='Growth of $1 (log)', scale=alt.Scale(type='log', domain=[0.7, 16], nice=False)),
            color=alt.Color('portfolio:N', scale=alt.Scale(domain=show, range=[pf_color(s) for s in show]), legend=alt.Legend(orient='top-left', title=None)),
            tooltip=['portfolio', alt.Tooltip('date:T', format='%b %Y'), alt.Tooltip('value:Q', format='$.2f')])
        st.markdown('##### Growth of $1, net of costs (log scale)')
        st.altair_chart(ch.properties(height=330).configure_axis(**axis),
                        width='stretch')
    with c2:
        rm, r6040, rfs = universe['S&P 500'], universe['60/40'], universe['Treasury bills']
        perf = pd.DataFrame({pf_label(s).replace('Strategy, ', ''): M.performance(universe[s], rfs, rm, r6040) for s in show}).T
        perf.loc['S&P 500', ['Alpha (ann.)', 'IR vs. S&P 500']] = [0.0, np.nan]
        perf.loc['60/40', 'IR vs. 60/40'] = np.nan
        st.markdown('##### Performance measures')
        pct_rows = ['Ann. average return', 'Volatility', 'Alpha (ann.)', 'Max. drawdown']
        shown = perf.T.copy().astype(object)
        for r_ in shown.index:
            shown.loc[r_] = [('–' if pd.isna(v) else (f'{v:.1%}' if r_ in pct_rows else f'{v:.2f}')) for v in perf.T.loc[r_]]
        st.dataframe(shown, width='stretch')
    w = M.backtest(prices, daily, target_vol=float(tv.rstrip('%')) / 100)['w_eq'].rename('w')
    w.index.name = 'date'
    w = w.reset_index()
    st.markdown('##### Equity weight by month (remainder in short-term Treasuries)')
    st.altair_chart(alt.Chart(w).mark_area(color=RED, interpolate='step-after', opacity=0.9).encode(
        x=alt.X('date:T', title=None), y=alt.Y('w:Q', title='Weight in SPY', axis=alt.Axis(format='%')))
        .properties(height=150).configure_axis(**axis), width='stretch')

# ------------------------------------------------------------------ tab 4: financial plan
with t4:
    c1, c2 = st.columns([1, 1])
    with c1:
        d = tab.reset_index().rename(columns={'index': 'portfolio', SUCC: 'success', 'Historical max drawdown': 'mdd'})
        d['label'] = d['portfolio'].map(pf_label)
        d['recommended'] = d['portfolio'] == best
        band = alt.Chart(pd.DataFrame({'a': [max_loss], 'b': [0.56]})).mark_rect(color=LIMESTONE).encode(x='a:Q', x2='b:Q')
        pts = alt.Chart(d).mark_circle(stroke='white', strokeWidth=1.5).encode(
            x=alt.X('mdd:Q', title='Largest historical loss (max drawdown)', axis=alt.Axis(format='%'), scale=alt.Scale(domain=[0, 0.56])),
            y=alt.Y('success:Q', title='Chance the money lasts to 95', axis=alt.Axis(format='%'), scale=alt.Scale(domain=[0, 1.02])),
            color=alt.Color('portfolio:N', scale=alt.Scale(domain=list(d.portfolio), range=[pf_color(p) for p in d.portfolio]), legend=None),
            size=alt.condition('datum.recommended', alt.value(320), alt.value(110)),
            tooltip=['label', alt.Tooltip('success:Q', format='.0%'), alt.Tooltip('mdd:Q', format='.0%')])
        d['short'] = d['portfolio'].map(lambda p: p.split()[1] if p.startswith('Strategy') else ('T-bills' if p == 'Treasury bills' else
                                        ('Status quo' if p == sq else p)))
        d['side'] = np.where(d['recommended'], 'top', np.where(d['portfolio'].str.startswith('Strategy'), 'left',
                             np.where(d['portfolio'] == 'Treasury bills', 'top', 'right')))
        d.loc[d['recommended'], 'short'] = d.loc[d['recommended'], 'short'] + ' (recommended)'
        base_t = alt.Chart(d).encode(x='mdd:Q', y='success:Q', text='short:N')
        txt = (base_t.transform_filter("datum.side == 'right'").mark_text(align='left', dx=11, fontSize=12, color='#333')
               + base_t.transform_filter("datum.side == 'left'").mark_text(align='right', dx=-11, fontSize=12, color='#333')
               + base_t.transform_filter("datum.side == 'top'").mark_text(align='center', dy=-17, fontSize=12, fontWeight='bold', color='#111'))
        st.altair_chart((band + pts + txt).properties(height=360, title=f'Probability that wealth lasts to 95 (shaded: beyond the {max_loss:.0%} loss limit)')
                        .configure_axis(**axis).configure_title(**TITLE), width='stretch')
    with c2:
        rows = []
        x = np.arange(age, A['plan_to_age'] + 1)
        for k_, lab in [(sq, 'Status quo'), (best, pf_label(best))]:
            lo, mid, hi = plan['fan'][k_]
            rows += [dict(age=a, portfolio=lab, lo=l, mid=m, hi=h) for a, l, m, h in zip(x, lo, mid, hi)]
        fan = pd.DataFrame(rows)
        dom = ['Status quo', pf_label(best)]
        area = alt.Chart(fan).mark_area(opacity=0.2).encode(
            x=alt.X('age:Q', title='Age'), y=alt.Y('lo:Q', scale=alt.Scale(type='log', domain=[0.3, fan.hi.max()]), title="Wealth, $m today (log)"),
            y2='hi:Q', color=alt.Color('portfolio:N', scale=alt.Scale(domain=dom, range=[GREY, pf_color(best)]), legend=alt.Legend(orient='top', title=None)))
        med = alt.Chart(fan).mark_line(strokeWidth=2.5).encode(x='age:Q', y='mid:Q', color=alt.Color('portfolio:N', scale=alt.Scale(domain=dom, range=[GREY, pf_color(best)]), legend=None),
                                                               tooltip=['portfolio', 'age', alt.Tooltip('mid:Q', format='$.1f')])
        st.altair_chart((area + med).properties(height=360, title='Projected wealth: median and 10th to 90th percentile')
                        .configure_axis(**axis).configure_title(**TITLE), width='stretch')
    sp_ = tab[SUST].sort_values(ascending=False).reset_index().rename(columns={'index': 'portfolio', SUST: 'spend'})
    sp_['label'] = sp_['portfolio'].map(pf_label)
    bars = alt.Chart(sp_).mark_bar(cornerRadiusEnd=3, height=20).encode(
        y=alt.Y('label:N', sort=None, title=None, axis=alt.Axis(labelLimit=320, labelFontSize=12)), x=alt.X('spend:Q', title="Spending p.a. after the career that lasts to 95 in 90% of scenarios ($k, today)"),
        color=alt.Color('portfolio:N', scale=alt.Scale(domain=list(sp_.portfolio), range=[pf_color(p) for p in sp_.portfolio]), legend=None),
        tooltip=['label', alt.Tooltip('spend:Q', format='$,.0f')])
    sp_['txt'] = sp_['spend'].map(lambda v: f'${v:,.0f}k')
    sp_['zero'] = 0.0
    sp_['tcol'] = sp_['portfolio'].map(lambda p: INK if pf_color(p) in ('#F5B5B5', '#B8B6AA', LIGHTGREY) else '#FFFFFF')
    lbl = alt.Chart(sp_).mark_text(align='left', dx=8, fontSize=12, fontWeight='bold').encode(
        y=alt.Y('label:N', sort=None), x='zero:Q', text='txt:N', color=alt.Color('tcol:N', scale=None))
    rule = alt.Chart(pd.DataFrame({'x': [plan_spend]})).mark_rule(color=INK, strokeDash=[4, 3], strokeWidth=1.5).encode(x='x:Q')
    st.altair_chart((bars + lbl + rule).properties(height=320, title=f'Sustainable annual spending after the career (dashed: planned ${plan_spend:,.0f}k)')
                    .configure_axis(**axis).configure_title(**TITLE), width='stretch')

# ------------------------------------------------------------------ tab 5: recommendation
with t5:
    gone = tab.loc[sq, 'Median age money runs out (if it does)']
    c1, c2 = st.columns([1.1, 1])
    with c1:
        st.markdown(f"""<div class="bad"><b>Status quo: the plan is not funded.</b> With {sq.split('(')[1].rstrip(')')} the money lasts to 95 in
        <b>{tab.loc[sq, SUCC]:.0%}</b> of scenarios{f'; typically it is gone at <b>{gone:.0f}</b>' if gone == gone else ''}.
        In cash he could sustainably spend only <b>${tab.loc['Treasury bills', SUST]:,.0f}k</b> a year.</div>""", unsafe_allow_html=True)
        st.write('')
        st.markdown(f"""<div class="reco"><b>Recommendation: {pf_label(best)}.</b><br>
        Highest chance within his {max_loss:.0%} loss limit: <b>{tab.loc[best, SUCC]:.0%}</b> (historical worst loss
        {tab.loc[best, 'Historical max drawdown']:.0%}). Sustainable spending after the career:
        <b>${tab.loc[best, SUST]:,.0f}k a year</b> in today's dollars.<br><br>
        <b>Next steps:</b> agree a spending budget for after the career · discuss insurance against career-ending injury ·
        review the plan at every contract renewal.</div>""", unsafe_allow_html=True)
    with c2:
        lev = plan['levers'].reset_index()
        lev.columns = ['change', 'pp']
        lev['pp'] *= 100
        ch = alt.Chart(lev).mark_bar(cornerRadiusEnd=3, height=20).encode(
            y=alt.Y('change:N', sort=list(lev['change']), title=None, axis=alt.Axis(labelLimit=320, labelFontSize=12)),
            x=alt.X('pp:Q', title='Change in chance the money lasts (pp)',
                    scale=alt.Scale(domain=[min(lev['pp'].min() * 1.45, -1), max(lev['pp'].max() * 1.45, 1)])),
            color=alt.condition('datum.pp > 0', alt.value(LAGOON), alt.value(BORDEAUX)), tooltip=['change', alt.Tooltip('pp:Q', format='+.1f')])
        lev['txt'] = lev['pp'].map(lambda v: f'{v:+.1f} pp')
        lev['pos'] = lev['pp'] > 0
        base_l = alt.Chart(lev).encode(y=alt.Y('change:N', sort=list(lev['change'])), x='pp:Q', text='txt:N')
        lbl = (base_l.transform_filter('datum.pos').mark_text(align='left', dx=5, fontSize=12, color='#333')
               + base_l.transform_filter('!datum.pos').mark_text(align='right', dx=-5, fontSize=12, color='#333'))
        st.altair_chart((ch + lbl).properties(height=280, title='Sensitivity of the plan to career risk and client decisions').configure_axis(**axis)
                        .configure_title(**TITLE), width='stretch')
    st.download_button('Download the plan (CSV)', tab.to_csv().encode(), file_name='client_plan.csv')
    st.caption('Monte Carlo: career length from Transfermarkt exit rates; market returns drawn in 12-month blocks from Aug 2002 to Oct 2026, '
               'same draws for every portfolio. Limitations: one 24-year market history, constant inflation, no taxes on investment returns, '
               'no currency risk. Not investment advice: a university project.')

st.markdown('<div class="rule"></div>', unsafe_allow_html=True)
st.markdown('<div class="foot">Student project · Nova School of Business and Economics · 2270 Financial Modeling · Group W. '
            'Colour scheme inspired by the UBS Wealth Management web guidelines; not affiliated with or endorsed by UBS. '
            'For illustration only, not investment advice.</div>', unsafe_allow_html=True)
