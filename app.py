"""Footballer Wealth Planner (Group W, 2270 Financial Modeling, Nova SBE).

A dashboard around the same functions as GroupW_Notebook_v2.ipynb: enter a client, see how long the career will last,
what the client keeps, whether the money lasts, and which portfolio we recommend.
Run locally:  uv run streamlit run app.py
"""
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

import core as M          # market data, backtest, performance (same code as notebook Sections 4-8)
import data as D          # loading with retries, checks and a local fallback copy
import export as X        # Excel download (presentation only)
import planner as P       # client planning model (same code as notebook Sections 1-3, 12-13)
import sensitivity as S   # one-change-at-a-time and two-way sensitivity, built on planner.py

HERE = Path(__file__).parent
LOGO, ICON = str(HERE / 'assets' / 'nova_logo.png'), str(HERE / 'assets' / 'nova_icon.png')
st.set_page_config(page_title='Footballer Wealth Planner, Nova SBE, Group W', page_icon=ICON, layout='wide')

TEAM = [('Maximilian Friedrich Kienzle', 79927), ('Marvin Jan Kramer', 79997), ('Jonas Vasterling', 66801),
        ('Jan Andreas Hoffmann', 81217), ('Vincent Wilhelm Barth', 80438), ('Emmanuel-antonio Mnich', 79848)]

# colours: one accent (red) for the strategy and the recommendation, quiet warm greys for everything else
RED, INK, BRONZE, GREY, LIGHTGREY = '#E60000', '#1C1C1C', '#AF8626', '#8E8D83', '#CCCABC'
PALE, IVORY, LINE, MUTED, TEAL = '#DEDBD0', '#F4F3EE', '#E5E3DC', '#5A5D5C', '#2F6F73'
SANS = 'Arial, Helvetica, "Liberation Sans", sans-serif'
HDR_H = 76          # height of the sticky title bar in px (the tabs stick right below it)

st.markdown(f"""
<style>
  html, body, [class*="css"], .stMarkdown, .stText, label, p, li {{font-family: {SANS};}}
  [data-testid="stHeader"] {{background: #FFFFFF;}}
  .block-container {{padding-top: 3.6rem; padding-bottom: 10rem; max-width: 1380px;}}
  h1, h2, h3, h4, h5 {{font-family: Georgia, "Times New Roman", "Liberation Serif", serif !important; font-weight: 600 !important; color: {INK};}}
  h1 {{font-size: 1.7rem !important; margin: 0 !important; padding: 0 !important; line-height: 1.25 !important;}}
  h5 {{font-size: 1.02rem !important; font-weight: 500 !important; padding: 0 0 2px 0 !important; line-height: 1.35 !important;}}
  [data-testid="stSidebar"] h3 {{font-size: 1.02rem !important; margin: 0.9rem 0 0.1rem 0;}}
  .logo-sub {{color: {MUTED}; font-size: 0.8rem; margin: -0.4rem 0 0.2rem 0;}}
  [data-testid="stSidebar"] [data-testid="stFormSubmitButton"] {{position: sticky; bottom: 0; background: #F4F3EE; padding: 10px 0 6px 0;}}

  /* sticky title bar and tabs */
  [data-testid="stLayoutWrapper"]:has(> .st-key-hdr) {{position: sticky; top: 3.75rem; z-index: 999; background: #FFFFFF;
                                                       height: {HDR_H}px; border-bottom: 1px solid {LINE};}}
  .st-key-hdr {{flex: 0 0 auto !important; height: {HDR_H}px !important; justify-content: center !important;}}
  .hdr-title {{font-family: Georgia, "Times New Roman", "Liberation Serif", serif; font-size: 1.7rem; font-weight: 600; color: {INK};
               line-height: 1.2; margin: 0;}}
  .hdr-sub {{color: {MUTED}; font-size: 0.86rem; line-height: 1.4; margin-top: 4px;}}
  .stTabs [role="tablist"] {{position: sticky; top: calc(3.75rem + {HDR_H}px); z-index: 998; background: #FFFFFF; padding-top: 6px;}}
  .stTabs [role="tab"] {{font-size: 0.95rem; padding: 8px 20px 8px 0;}}

  /* KPI boxes: same height everywhere */
  [data-testid="stMetric"] {{background: #FFFFFF; border: 1px solid {LINE}; border-top: 3px solid {RED}; border-radius: 2px;
                             padding: 10px 14px; height: 128px; box-sizing: border-box; overflow: hidden;}}
  [data-testid="stMetricLabel"] {{height: 2.5em; align-items: flex-start;}}
  [data-testid="stMetricLabel"] p {{font-size: 0.82rem; color: {MUTED}; white-space: normal; line-height: 1.25;}}
  [data-testid="stMetricValue"] {{font-size: clamp(1.15rem, 1.7vw, 1.45rem); font-family: Georgia, "Times New Roman", serif;}}
  [data-testid="stMetricValue"] > div {{white-space: normal; overflow: visible; text-overflow: clip;}}

  /* text boxes on the recommendation tab */
  .box {{padding: 14px 18px; line-height: 1.55; margin-bottom: 14px; font-family: {SANS}; font-size: 0.95rem;}}
  .perf {{width: 100%; border-collapse: collapse; font-size: 0.88rem; table-layout: fixed;}}
  .perf th {{text-align: right; font-weight: 600; color: {INK}; padding: 6px 8px; border-bottom: 2px solid {INK}; vertical-align: bottom;}}
  .perf td {{text-align: right; padding: 6px 8px; border-bottom: 1px solid {LINE}; color: {INK}; white-space: nowrap; overflow: hidden;}}
  .perf th:first-child, .perf td:first-child {{text-align: left; color: {MUTED}; font-weight: normal;}}
  .perf td.s, .perf th.s {{background: #FCEDEC;}}
  .bad {{background: #FFFFFF; border: 1px solid {LINE}; border-left: 3px solid {INK};}}
  .reco {{background: {IVORY}; border-left: 3px solid {RED};}}
  .box ul {{margin: 4px 0 0 0; padding-left: 1.1rem;}}
  .box li {{margin: 2px 0;}}
  .st-key-dl {{margin-top: 18px;}}

  /* footer */
  .foot {{border-top: 1px solid {LINE}; margin-top: 2.5rem; padding-top: 12px; color: #6E6C64; font-size: 0.8rem; line-height: 1.5;}}
  .foot b {{color: {INK}; font-weight: 600;}}
  .team {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 2px 24px; margin-top: 6px;}}
  @media (max-width: 800px) {{ .team {{grid-template-columns: 1fr;}} }}

  /* loading window on top of the page */
  .ovl {{position: fixed; inset: 0; z-index: 100000; background: rgba(28, 28, 28, 0.42);
         display: flex; align-items: center; justify-content: center;}}
  .ovl-card {{background: #FFFFFF; width: min(460px, 90vw); padding: 26px 30px 22px 30px; border-top: 4px solid {RED};
              box-shadow: 0 16px 48px rgba(0, 0, 0, 0.28);}}
  .ovl-card h4 {{margin: 0 0 6px 0; font-size: 1.2rem;}}
  .ovl-card p {{margin: 0 0 12px 0; color: {MUTED}; font-size: 0.9rem;}}
  .ovl-card ol {{margin: 0; padding-left: 1.2rem; color: {INK}; font-size: 0.9rem; line-height: 1.7;}}
  .ovl-bar {{height: 3px; background: {LINE}; margin-top: 16px; overflow: hidden; position: relative;}}
  .ovl-bar::after {{content: ""; position: absolute; left: -40%; width: 40%; height: 100%; background: {RED};
                   animation: slide 1.4s ease-in-out infinite;}}
  @keyframes slide {{ from {{left: -40%;}} to {{left: 100%;}} }}
  @media (prefers-reduced-motion: reduce) {{ .ovl-bar::after {{animation: none; left: 0; width: 100%;}} }}
</style>""", unsafe_allow_html=True)


def h5(text):
    st.markdown('##### ' + text.replace('$', '\\$'))


def pf_label(k):
    return k.replace('Strategy ', 'Strategy, vol target ') if k.startswith('Strategy') else k


def pf_color(k, best=None):
    if k == best:
        return RED
    if k.startswith('Strategy'):
        return {'8%': '#F3C2BC', '10%': '#E39A92', '12%': '#C9685F', '15%': '#9E2B25'}.get(k.split()[1], RED)
    return {'60/40': BRONZE, 'S&P 500': INK, 'Treasury bills': GREY}.get(k, '#A9A69A')


def money(v, unit=''):
    """$ with thousands separators: 1234567 -> $1,234,567; unit 'k' or 'm' for already scaled numbers."""
    return f'${v:,.1f}{unit}' if unit == 'm' else f'${v:,.0f}{unit}'


def overlay(title, note, steps):
    items = ''.join(f'<li>{s}</li>' for s in steps)
    return (f'<div class="ovl"><div class="ovl-card"><h4>{title}</h4><p>{note}</p><ol>{items}</ol>'
            f'<div class="ovl-bar"></div></div></div>')


# ------------------------------------------------------------------ data (cached once per server start)
# a failed download raises DataUnavailable; st.cache_resource does not keep exceptions, so the next run tries again
@st.cache_resource(show_spinner=False)
def career_data():
    return D.careers()            # players, vals, careers, note


@st.cache_resource(show_spinner=False)
def market_data():
    return D.market()             # prices, daily, rf, universe, note


@st.cache_data(show_spinner=False)
def run_plan(client_items, n=None):          # n=None -> same 5,000 paths and seed as the notebook
    players, vals, careers, _ = career_data()
    plan = P.make_plan(dict(client_items), careers, players, vals, market_data()[3], n=n)
    # for the chart "chance the money is still there": share of scenarios with wealth left, and median wealth ($m, today)
    plan['alive'] = {k: (v > 0).mean(axis=0) for k, v in plan['paths'].items()}
    plan['median'] = {k: np.median(v, axis=0) / 1e6 for k, v in plan['paths'].items()}
    plan['mc'] = {k: S.sample_paths(v / 1e6) for k, v in plan['paths'].items()}       # Monte Carlo chart: 60 paths + percentiles
    plan.pop('paths')
    return plan


@st.cache_data(show_spinner=False)
def run_sensitivity(client_items, best, n=None):
    players, vals, careers, _ = career_data()
    c = dict(client_items)
    growth, exits, R = S.setup(c, careers, players, vals, market_data()[3], n=n)
    base, lev = S.levers(c, growth, exits, R[best])
    shares = sorted({0.6, 0.7, 0.8, 0.9, 1.0, 1.1, round(c['spend_retired_share'], 2)})
    return base, lev, S.grid(c, growth, exits, R[best], spend_shares=shares)


# ------------------------------------------------------------------ sidebar: client intake (a form: nothing is computed until the button)
POSITIONS = ['Goalkeeper', 'Defender', 'Midfield', 'Attack']
DEFAULTS = dict(name='Bundesliga midfielder', age=29, position='Midfield', contract=31, salary='2,000,000', bonus=15,
                endorse='150,000', tax=45, costs=5, wealth='3,000,000', eq_now=10, cgt=25, spend='400,000', spend_ret=75,
                side='120,000', side_until=50, pension='30,000', max_loss=20)
# dollar fields: label for messages and the range that makes sense for a professional footballer
AMOUNTS = {'salary': ('Gross salary', 0, 100_000_000), 'endorse': ('Sponsoring', 0, 50_000_000),
           'wealth': ('Liquid wealth today', 0, 1_000_000_000), 'spend': ('Spending while playing', 0, 50_000_000),
           'side': ('Side income', 0, 20_000_000), 'pension': ('Pension', 0, 1_000_000)}


def parse_amount(raw):
    """'2,000,000', '$2000000' or '2 000 000' -> 2000000.0; None if it is not a number."""
    try:
        return float(str(raw).replace(',', '').replace('$', '').replace(' ', ''))
    except ValueError:
        return None


def check_inputs(v):
    """Plain-language problems with the inputs (empty list = all fine), and the client dict if fine."""
    problems, money_ = [], {}
    if not str(v['name']).strip():
        problems.append('Enter a name for the client.')
    for k_, (label, lo, hi) in AMOUNTS.items():
        x = parse_amount(v[k_])
        if x is None or not lo <= x <= hi:
            problems.append(f'{label}: enter an amount between {lo:,} and {hi:,}, for example {DEFAULTS[k_]}.')
        else:
            money_[k_] = x
    if v['contract'] < v['age']:
        problems.append(f"This planner is for active players. The contract ends at {v['contract']}, before the client's age "
                        f"today ({v['age']}), so the career would already be over. Enter the age at which the current contract ends.")
    elif v['side_until'] < v['contract']:
        problems.append(f"Side income: it runs after the career, so it cannot end before the contract ends ({v['contract']}).")
    if problems:
        return problems, None
    return [], dict(name=str(v['name']).strip(), age=int(v['age']), position=v['position'], contract_until_age=int(v['contract']),
                    salary=money_['salary'], bonus_share=v['bonus'] / 100, endorsements=money_['endorse'], tax_rate=v['tax'] / 100,
                    cost_share=v['costs'] / 100, wealth=money_['wealth'], equity_share_now=v['eq_now'] / 100,
                    capital_gains_tax=v['cgt'] / 100,
                    spend_active=money_['spend'], spend_retired_share=v['spend_ret'] / 100, side_income=money_['side'],
                    side_income_until=int(v['side_until']), pension=money_['pension'], pension_age=67, max_loss=v['max_loss'] / 100)


def submit():
    """Runs when the button is clicked: check everything, tidy the amounts, keep the client for the calculation."""
    v = {k_: st.session_state[f'in_{k_}'] for k_ in DEFAULTS}
    problems, c = check_inputs(v)
    st.session_state['problems'] = problems
    if c:
        st.session_state['client'] = c
        for k_ in AMOUNTS:
            st.session_state[f'in_{k_}'] = f'{parse_amount(v[k_]):,.0f}'


for k_, v_ in DEFAULTS.items():
    st.session_state.setdefault(f'in_{k_}', v_)
# side income runs after the career: from the end of the current contract up to the planning horizon
SIDE_MIN, SIDE_MAX = int(st.session_state['in_contract']), P.ASSUMPTIONS['plan_to_age']
st.session_state['in_side_until'] = min(max(int(st.session_state['in_side_until']), SIDE_MIN), SIDE_MAX)
if 'client' not in st.session_state:
    st.session_state['client'] = check_inputs(DEFAULTS)[1]

with st.sidebar:
    st.logo(LOGO, size='large')
    st.markdown('<div class="logo-sub">Group project, 2270 Financial Modeling</div>', unsafe_allow_html=True)
    with st.form('intake', border=False):
        st.markdown('### Client intake')
        st.text_input('Client', key='in_name', max_chars=40)
        st.number_input('Age today', min_value=17, max_value=39, step=1, key='in_age')
        st.selectbox('Position', POSITIONS, key='in_position')
        st.slider('Contract runs until age', 17, 40, key='in_contract')
        st.markdown('### Income while playing')
        st.text_input('Gross salary ($ per year)', key='in_salary')
        st.slider('Bonuses (% of salary)', 0, 50, format='%d%%', key='in_bonus')
        st.text_input('Sponsoring ($ per year)', key='in_endorse')
        st.slider('Tax rate on football income', 0, 60, format='%d%%', key='in_tax')
        st.slider('Agent and advisor fees', 0, 20, format='%d%%', key='in_costs')
        st.markdown('### Wealth and spending')
        st.text_input('Liquid wealth today ($)', key='in_wealth')
        st.slider('Share in equities today', 0, 100, format='%d%%', key='in_eq_now')
        st.slider('Tax rate on investment gains', 0, 50, format='%d%%', key='in_cgt')
        st.text_input('Spending while playing ($ per year)', key='in_spend')
        st.slider('Spending after the career (% of today)', 30, 120, format='%d%%', key='in_spend_ret')
        st.markdown('### After the career')
        st.text_input('Side income ($ per year)', key='in_side')
        st.slider('Side income until age', SIDE_MIN, SIDE_MAX, key='in_side_until',
                  help='From the end of the current contract up to 95. Calculate the plan after changing the contract to update the range.')
        st.text_input('Pension from age 67 ($ per year)', key='in_pension')
        st.markdown('### Risk')
        st.slider('Largest loss the client accepts', 5, 60, format='%d%%', key='in_max_loss')
        st.form_submit_button('Calculate the plan', type='primary', on_click=submit, width='stretch')
    if st.session_state.get('problems'):
        st.error('Please check these inputs; the plan still shows the last valid inputs.\n\n'
                 + '\n'.join(f'- {p}' for p in st.session_state['problems']))
    else:
        st.caption('Change any inputs, then click "Calculate the plan".')

client = st.session_state['client']
name, age, position, contract = client['name'], client['age'], client['position'], client['contract_until_age']
wealth, spend, spend_ret, max_loss = client['wealth'], client['spend_active'], client['spend_retired_share'], client['max_loss']

# ------------------------------------------------------------------ sticky title bar
with st.container(key='hdr'):
    st.markdown(f'<div class="hdr-title">Footballer Wealth Planner</div><div class="hdr-sub">{name}, {age}, {position.lower()}. '
                'Career data: Transfermarkt. Markets: Yahoo Finance and FRED, Aug 2002 to Oct 2026.</div>', unsafe_allow_html=True)

# ------------------------------------------------------------------ compute (loading window on top while it runs)
key = tuple(client.items())
wait = st.empty()
if st.session_state.get('plan_key') != key:
    if 'plan_key' not in st.session_state:
        wait.markdown(overlay('Preparing the plan', 'The first start takes about a minute. Later changes take a few seconds.',
                              ['Downloading market data (Yahoo Finance, FRED)', 'Loading player careers (Transfermarkt)',
                               'Backtesting the strategy and the benchmarks', 'Simulating 5,000 scenarios for every portfolio',
                               'Testing how sensitive the plan is']),
                      unsafe_allow_html=True)
    else:
        wait.markdown(overlay('Updating the plan', 'This takes a few seconds.',
                              ['Simulating 5,000 scenarios with the new inputs', 'Testing how sensitive the plan is']), unsafe_allow_html=True)
plan, problem = None, None
try:
    plan = run_plan(key)
    sens_base, sens_lev, sens_grid = run_sensitivity(key, plan['best'])
    st.session_state['plan_key'] = key
except Exception as e:                           # show a clear message instead of a traceback, never leave the window open
    problem = e
finally:
    wait.empty()

if plan is None:
    reason = str(problem) if isinstance(problem, D.DataUnavailable) else f'{type(problem).__name__}: {problem}'
    st.markdown(f'<div class="box bad"><b>The data could not be loaded.</b> The app downloads market data from Yahoo Finance and FRED '
                f'and career data from the Transfermarkt dataset at start-up. One of these sources did not answer, often because of too '
                f'many requests in a short time. Wait a minute and try again.<br><br><span style="color:{MUTED}">Details: {reason}</span></div>',
                unsafe_allow_html=True)
    if st.button('Try again', type='primary'):
        st.rerun()
    st.stop()

notes = [n for n in (career_data()[3], market_data()[4]) if n]

A = P.ASSUMPTIONS
tab = plan['table']
SUCC = [c for c in tab.columns if c.startswith('Success')][0]
SUST = [c for c in tab.columns if c.startswith('Sustainable')][0]
best, sq = plan['best'], plan['status_quo']
med_exit = int(np.median(plan['exits']))
plan_spend = spend * spend_ret / 1e3

# ------------------------------------------------------------------ KPI row
k = st.columns(5)
sq_ok = tab.loc[sq, SUCC] >= 0.5
k[0].metric('Career ends (median)', f'Age {med_exit}', f'{med_exit - age} years left', delta_color='off', delta_arrow='off')
k[1].metric('Status quo: lasts to 95', f'{tab.loc[sq, SUCC]:.0%}',
            'of scenarios' if sq_ok else f"Gone at {tab.loc[sq, 'Median age money runs out (if it does)']:.0f}",
            delta_color='off' if sq_ok else 'inverse', delta_arrow='off')
k[2].metric('Recommended: vol target' if best.startswith('Strategy') else 'Recommended portfolio',
            best.split()[1] if best.startswith('Strategy') else best,
            f'Worst loss {tab.loc[best, "Historical max drawdown"]:.0%}', delta_color='off', delta_arrow='off')
k[3].metric('Recommended: lasts to 95', f'{tab.loc[best, SUCC]:.0%}', f'{(tab.loc[best, SUCC] - tab.loc[sq, SUCC]) * 100:+,.0f} pp')
k[4].metric('Sustainable spending', money(tab.loc[best, SUST], 'k'), f'{tab.loc[best, SUST] - plan_spend:+,.0f}k vs. plan')

for n in notes:
    st.caption(f'Offline copy in use. {n}')

t1, t2, t3, t4, t5 = st.tabs(['Career', 'Status quo', 'Strategy', 'Financial plan', 'Recommendation'])
axis = dict(gridColor='#EEECE6', domainColor=LIGHTGREY, labelColor=MUTED, titleColor=MUTED, tickColor=LIGHTGREY,
            labelFont=SANS, titleFont=SANS, titleFontWeight='normal', labelFontSize=12, titleFontSize=12, labelLimit=400)
LEGEND = dict(orient='top', title=None, labelLimit=400, labelFontSize=12, labelColor=MUTED, symbolStrokeWidth=3)


def show(chart, height):
    st.altair_chart(chart.properties(height=height).configure_axis(**axis).configure_view(stroke=None), width='stretch')


# ------------------------------------------------------------------ tab 1: career
with t1:
    players, vals, careers, _ = career_data()
    positions = ['Goalkeeper', 'Defender', 'Midfield', 'Attack']
    lab = {p: p + (' (client)' if p == position else '') for p in positions}
    rows = []
    for pos in positions:
        ex = P.draw_exit_ages(dict(client, position=pos), P.exit_hazard(careers, pos), 3000, np.random.default_rng(1))
        for a in range(age, 42):
            rows.append(dict(age=a, position=lab[pos], still=(ex > a).mean(), client=pos == position))
    surv = pd.DataFrame(rows)
    g = plan['growth'].loc[19:38]
    mv = pd.DataFrame({'age': g.index, 'Market value (data)': np.exp(g.cumsum()) / np.exp(g.cumsum()).max(),
                       'Salary (assumed to follow half of the fall)': np.exp(0.5 * g.cumsum()) / np.exp(0.5 * g.cumsum()).max()})
    c1, c2 = st.columns([1.2, 1], gap='large')
    with c1:
        h5('Chance of still playing top-flight football, by age')
        xs = alt.Scale(domain=[age, 41], zero=False, nice=False)
        ch = alt.Chart(surv).mark_line().encode(
            x=alt.X('age:Q', title='Age', scale=xs, axis=alt.Axis(tickMinStep=1, format='d')),
            y=alt.Y('still:Q', title=None, axis=alt.Axis(format='%'), scale=alt.Scale(domain=[0, 1])),
            color=alt.Color('position:N', scale=alt.Scale(domain=[lab[p] for p in positions],
                                                         range=[RED if p == position else LIGHTGREY for p in positions]), legend=alt.Legend(**LEGEND)),
            strokeWidth=alt.condition('datum.client', alt.value(3.5), alt.value(1.5)),
            order=alt.Order('client:N'),
            tooltip=[alt.Tooltip('position:N', title='Position'), alt.Tooltip('age:Q', title='Age'),
                     alt.Tooltip('still:Q', title='Still playing', format='.0%')])
        band = alt.Chart(pd.DataFrame({'a': [age], 'b': [contract]})).mark_rect(color=IVORY).encode(x=alt.X('a:Q', scale=xs), x2='b:Q')
        show(band + ch, 330)
    with c2:
        h5('Market value and assumed salary, % of the peak')
        mvl = mv.melt('age', var_name='series', value_name='index')
        ch = alt.Chart(mvl).mark_line(strokeWidth=2.5).encode(
            x=alt.X('age:Q', title='Age', axis=alt.Axis(format='d')),
            y=alt.Y('index:Q', title=None, axis=alt.Axis(format='%'), scale=alt.Scale(domain=[0, 1])),
            color=alt.Color('series:N', scale=alt.Scale(range=[BRONZE, INK]), legend=alt.Legend(**LEGEND)),
            strokeDash=alt.StrokeDash('series:N', scale=alt.Scale(range=[[1, 0], [6, 3]]), legend=None),
            tooltip=[alt.Tooltip('series:N', title='Series'), alt.Tooltip('age:Q', title='Age'), alt.Tooltip('index:Q', title='% of peak', format='.0%')])
        rule = alt.Chart(pd.DataFrame({'x': [age]})).mark_rule(color=GREY, strokeDash=[2, 2]).encode(x='x:Q')
        show(ch + rule, 330)
    st.caption(f'Based on {len(careers):,} established professionals (peak market value of at least €5m) in the public Transfermarkt dataset. '
               f'Shaded: the current contract until age {contract}. During the contract the curve falls only a little, because only a '
               f'career-ending injury can stop the career (assumed {A["early_end_prob"]:.0%} per year); after it, the exit rates from the data apply.')

# ------------------------------------------------------------------ tab 2: status quo
with t2:
    cf = plan['cashflow'].reset_index()
    cf[['income', 'spending']] /= 1e3
    cf['phase'] = np.where(cf['age'] < med_exit, 'Net income while playing', 'Net income after the career (side job, pension)')
    share = cf.loc[cf.age < med_exit, 'income'].sum() / cf['income'].sum()
    gap = (cf['spending'] - cf['income']).loc[cf.age >= med_exit].clip(lower=0).sum() / 1e3
    savings = (cf['income'] - cf['spending']).loc[cf.age < med_exit].mean()
    k = st.columns(4)
    k[0].metric(f'Lifetime income earned before {med_exit}', f'{share:.0%}', 'of remaining income', delta_color='off', delta_arrow='off')
    k[1].metric('Savings per year while playing', money(savings, 'k'), "today's dollars", delta_color='off', delta_arrow='off')
    k[2].metric('Spending after the career', money(plan_spend, 'k') + ' a year', f'{spend_ret:.0%} of today', delta_color='off', delta_arrow='off')
    k[3].metric('Spending not covered by income', money(gap, 'm'), 'from savings and returns', delta_color='off', delta_arrow='off')
    h5("Projected net income (bars) and spending (line), $k per year in today's dollars")
    xs = alt.Scale(domain=[age - 1, A['plan_to_age']], nice=False, zero=False)
    bars = alt.Chart(cf).mark_bar(size=9, cornerRadiusTopLeft=2, cornerRadiusTopRight=2).encode(
        x=alt.X('age:Q', title='Age', scale=xs, axis=alt.Axis(format='d')),
        y=alt.Y('income:Q', title=None, axis=alt.Axis(format='$,.0f')),
        color=alt.Color('phase:N', scale=alt.Scale(domain=['Net income while playing', 'Net income after the career (side job, pension)'],
                                                   range=[GREY, LIGHTGREY]), legend=alt.Legend(**LEGEND)),
        tooltip=[alt.Tooltip('age:Q', title='Age'), alt.Tooltip('income:Q', title='Net income ($k)', format=',.0f'),
                 alt.Tooltip('spending:Q', title='Spending ($k)', format=',.0f')])
    line = alt.Chart(cf).mark_line(color=RED, strokeWidth=2.5, interpolate='step-after').encode(x=alt.X('age:Q', scale=xs), y='spending:Q')
    show(bars + line, 360)

# ------------------------------------------------------------------ tab 3: strategy (backtest applied to this client)
with t3:
    prices, daily, rf, universe, _ = market_data()
    tvs = ['8%', '10%', '12%', '15%']
    c1, c2 = st.columns([1, 1.4], gap='large', vertical_alignment='bottom')
    tv = c1.radio('Volatility target of the strategy', tvs, horizontal=True,
                  index=tvs.index(best.split()[1]) if best.startswith('Strategy') else 1)
    years = list(range(universe.index[0].year + (universe.index[0].month > 1), universe.index[-1].year))
    start_year = c2.select_slider('Invested at the start of', years, value=2008 if 2008 in years else years[0])
    sel = f'Strategy {tv}'
    shown = [sel, '60/40', 'S&P 500']
    names = {sel: f'Strategy, vol target {tv}', '60/40': '60/40 portfolio', 'S&P 500': 'S&P 500'}
    r = universe.loc[f'{start_year}-01-01':, shown]
    start_date = r.index[0] - pd.offsets.MonthBegin(1)
    value = pd.concat([pd.DataFrame(1.0, index=[start_date], columns=shown), np.exp(r.cumsum())]) * wealth / 1e6
    value.index.name = 'date'
    drawdown = 1 - value / value.cummax()
    vl = value.reset_index().melt('date', var_name='key', value_name='value')
    vl['portfolio'] = vl['key'].map(names)
    vl['strategy'] = vl['key'] == sel

    h5(f'What {money(wealth)} invested in January {start_year} would be worth, net of costs ($m)')
    dom = [names[s] for s in shown]
    rng = [RED, BRONZE, INK]
    crises = pd.DataFrame({'a': pd.to_datetime(['2007-11-01', '2020-02-01', '2022-01-01']),
                           'b': pd.to_datetime(['2009-03-01', '2020-04-01', '2022-10-01']),
                           'name': ['Financial crisis', 'COVID crash', '2022 bear market']})
    crises = crises[crises['b'] > start_date]
    crises['a'] = crises['a'].clip(lower=start_date)
    hover = alt.selection_point(nearest=True, on='pointerover', fields=['date'], empty=False, clear='pointerout')
    xs = alt.X('date:T', title=None, axis=alt.Axis(format='%Y', labelAngle=0, tickCount='year' if len(value) < 120 else 12))
    shade = alt.Chart(crises).mark_rect(color=IVORY).encode(x=alt.X('a:T'), x2='b:T', tooltip=[alt.Tooltip('name:N', title='Period')])
    shade_txt = alt.Chart(crises).mark_text(align='left', baseline='top', dx=4, dy=4, fontSize=11, color=MUTED).encode(
        x='a:T', y=alt.value(0), text='name:N')
    # one chart, two panels on the same time axis: value on top, the strategy's share in equities below (same hover)
    w_all = M.backtest(prices, daily, target_vol=float(tv.rstrip('%')) / 100)['w_eq']
    w = w_all.reindex(value.index).ffill().fillna(w_all.iloc[0])
    ymax = float(value.max().max()) * 1.06
    band_h, gap = 0.26 * ymax, 0.09 * ymax              # height of the equity panel and the gap above it (in $m units)
    lo = -(band_h + gap)
    wpanel = pd.DataFrame({'date': value.index, 'w': w.values, 'base': lo, 'wy': lo + w.values * band_h})
    ysc = alt.Scale(domain=[lo, ymax], nice=False)
    yax = alt.Axis(format='$,.0f', tickCount=7, labelExpr="datum.value >= 0 ? '$' + format(datum.value, ',.0f') : ''",
                   gridColor=alt.condition('datum.value >= 0', alt.value('#EEECE6'), alt.value('transparent')))
    lines = alt.Chart(vl).mark_line().encode(
        x=xs, y=alt.Y('value:Q', title=None, scale=ysc, axis=yax),
        color=alt.Color('portfolio:N', scale=alt.Scale(domain=dom, range=rng), legend=alt.Legend(**LEGEND)),
        strokeWidth=alt.condition('datum.strategy', alt.value(4), alt.value(1.6)),
        order=alt.Order('strategy:N'))
    eq_area = alt.Chart(wpanel).mark_area(color=RED, opacity=0.7, interpolate='step-after').encode(
        x='date:T', y=alt.Y('base:Q', scale=ysc), y2='wy:Q')
    eq_frame = alt.Chart(pd.DataFrame({'y': [lo, lo + band_h]})).mark_rule(color=LIGHTGREY, strokeDash=[2, 2]).encode(y=alt.Y('y:Q', scale=ysc))
    eq_lbl = alt.Chart(pd.DataFrame({'y': [lo + band_h, lo], 't': ['100%', '0%'], 'd': [value.index[-1]] * 2})).mark_text(
        align='left', dx=6, fontSize=11, color=MUTED).encode(x='d:T', y=alt.Y('y:Q', scale=ysc), text='t:N')
    eq_title = alt.Chart(pd.DataFrame({'y': [lo + band_h], 'd': [value.index[0]],
                                       't': [f'Share in equities ({names[sel]}), the rest in short-term Treasuries']})).mark_text(
        align='left', baseline='bottom', dx=4, dy=-3, fontSize=11, color=MUTED).encode(x='d:T', y=alt.Y('y:Q', scale=ysc), text='t:N')
    wide = value.copy()
    wide.columns = [f's{i}' for i in range(len(shown))]          # plain field names for the tooltip
    wide['w'] = w.values
    rule = alt.Chart(wide.reset_index()).mark_rule(color=GREY).encode(
        x='date:T', opacity=alt.condition(hover, alt.value(1), alt.value(0)),
        tooltip=[alt.Tooltip('date:T', title='Month', format='%b %Y')]
        + [alt.Tooltip(f's{i}:Q', title=f'{names[s]} ($m)', format='$,.2f') for i, s in enumerate(shown)]
        + [alt.Tooltip('w:Q', title='Strategy: share in equities', format='.0%')]
    ).add_params(hover)
    dots = lines.mark_point(filled=True, size=60).encode(opacity=alt.condition(hover, alt.value(1), alt.value(0))).transform_filter(hover)
    show(shade + shade_txt + eq_area + eq_frame + eq_lbl + eq_title + lines + rule + dots, 480)
    st.caption(f'Top: value of the portfolios. Below: share of the strategy in US equities each month; the rest is in short-term '
               f'Treasuries. Move the pointer over the chart to read every month. Shaded: crisis periods. Monthly data, decisions use '
               f'only information available at the time, 0.1% transaction costs.')

    k = st.columns(3)
    for col, s in zip(k, shown):
        end = value[s].iloc[-1]
        col.metric(names[s], money(end, 'm'), f'Worst fall {drawdown[s].max():.0%}', delta_color='off', delta_arrow='off')

    st.write('')
    c1, c2 = st.columns([1, 1.25], gap='large')
    with c1:
        h5('Performance measures, Aug 2002 to Oct 2026')
        rm, r6040, rfs = universe['S&P 500'], universe['60/40'], universe['Treasury bills']
        perf = pd.DataFrame({names[s]: M.performance(universe[s], rfs, rm, r6040) for s in shown}).T
        perf.loc['S&P 500', ['Alpha (ann.)', 'IR vs. S&P 500']] = [0.0, np.nan]
        perf.loc['60/40 portfolio', 'IR vs. 60/40'] = np.nan
        pct_rows = ['Ann. average return', 'Volatility', 'Alpha (ann.)', 'Max. drawdown']
        cols = list(perf.index)
        head = ''.join(f'<th class="{"s" if c_ == names[sel] else ""}">{c_}</th>' for c_ in cols)
        body = ''
        for r_ in perf.columns:
            cells = ''.join(f'<td class="{"s" if c_ == names[sel] else ""}">'
                            + ('n/a' if pd.isna(perf.loc[c_, r_]) else (f'{perf.loc[c_, r_]:.1%}' if r_ in pct_rows else f'{perf.loc[c_, r_]:.2f}'))
                            + '</td>' for c_ in cols)
            body += f'<tr><td>{r_}</td>{cells}</tr>'
        widths = '<colgroup><col style="width:34%"><col style="width:22%"><col style="width:22%"><col style="width:22%"></colgroup>'
        st.markdown(f'<table class="perf">{widths}<tr><th></th>{head}</tr>{body}</table>', unsafe_allow_html=True)
    with c2:
        h5('Drawdowns: fall from the previous high, Aug 2002 to Oct 2026')
        full = np.exp(universe[shown].cumsum())
        dd = full / full.cummax() - 1
        dd.index.name = 'date'
        ddl = dd.reset_index().melt('date', var_name='key', value_name='dd')
        ddl['portfolio'] = ddl['key'].map(names)
        ddl['strategy'] = ddl['key'] == sel
        hover2 = alt.selection_point(nearest=True, on='pointerover', fields=['date'], empty=False, clear='pointerout')
        ys = alt.Y('dd:Q', title=None, axis=alt.Axis(format='%'), scale=alt.Scale(domain=[min(-0.55, dd.min().min() - 0.02), 0]))
        xs3 = alt.X('date:T', title=None, axis=alt.Axis(format='%Y', labelAngle=0))
        under = alt.Chart(ddl[ddl['strategy']]).mark_area(color=RED, opacity=0.18).encode(x=xs3, y=ys)
        dlines = alt.Chart(ddl).mark_line().encode(
            x=xs3, y=ys, color=alt.Color('portfolio:N', scale=alt.Scale(domain=dom, range=rng), legend=alt.Legend(**LEGEND)),
            strokeWidth=alt.condition('datum.strategy', alt.value(2.6), alt.value(1.2)), order=alt.Order('strategy:N'))
        wide2 = dd.copy()
        wide2.columns = [f'd{i}' for i in range(len(shown))]
        rule3 = alt.Chart(wide2.reset_index()).mark_rule(color=GREY).encode(
            x='date:T', opacity=alt.condition(hover2, alt.value(1), alt.value(0)),
            tooltip=[alt.Tooltip('date:T', title='Month', format='%b %Y')]
            + [alt.Tooltip(f'd{i}:Q', title=names[s], format='.1%') for i, s in enumerate(shown)]).add_params(hover2)
        show(under + dlines + rule3, 300)

# ------------------------------------------------------------------ tab 4: financial plan
with t4:
    c1, c2 = st.columns(2, gap='large')
    with c1:
        h5(f'Chance the money lasts to 95 against the largest historical loss (shaded: above the {max_loss:.0%} limit)')
        d = tab.reset_index().rename(columns={'index': 'portfolio', SUCC: 'success', 'Historical max drawdown': 'mdd'})
        d['label'] = d['portfolio'].map(pf_label)
        d['recommended'] = d['portfolio'] == best
        d['color'] = d['portfolio'].map(lambda p: pf_color(p, best))
        xmax = max(0.56, d['mdd'].max() + 0.06)
        band = alt.Chart(pd.DataFrame({'a': [max_loss], 'b': [xmax]})).mark_rect(color='#F7F3DD').encode(x='a:Q', x2='b:Q')
        pts = alt.Chart(d).mark_circle(stroke='white', strokeWidth=1.5, opacity=1).encode(
            x=alt.X('mdd:Q', title='Largest historical loss (max drawdown)', axis=alt.Axis(format='%'), scale=alt.Scale(domain=[0, xmax], nice=False)),
            y=alt.Y('success:Q', title=None, axis=alt.Axis(format='%'), scale=alt.Scale(domain=[0, 1.08], nice=False)),
            color=alt.Color('color:N', scale=None),
            size=alt.condition('datum.recommended', alt.value(340), alt.value(120)),
            tooltip=[alt.Tooltip('label:N', title='Portfolio'), alt.Tooltip('success:Q', title='Lasts to 95', format='.0%'),
                     alt.Tooltip('mdd:Q', title='Largest loss', format='.0%')])
        d['short'] = d['portfolio'].map(lambda p: p.split()[1] if p.startswith('Strategy') else ('T-bills' if p == 'Treasury bills' else
                                        ('Status quo' if p == sq else p)))
        d.loc[d['recommended'], 'short'] = 'Recommended: ' + d.loc[d['recommended'], 'short']
        # labels: strategies to the left (they sit close together), others to the right, the recommendation above
        d['side'] = np.where(d['recommended'], 'top', np.where(d['portfolio'].str.startswith('Strategy'), 'left',
                             np.where(d['portfolio'] == 'Treasury bills', 'above', 'right')))
        base_t = alt.Chart(d).encode(x='mdd:Q', y='success:Q', text='short:N')
        txt = (base_t.transform_filter("datum.side == 'right'").mark_text(align='left', dx=11, fontSize=12, color='#333')
               + base_t.transform_filter("datum.side == 'left'").mark_text(align='right', dx=-11, fontSize=12, color='#333')
               + base_t.transform_filter("datum.side == 'above'").mark_text(align='left', dx=-4, dy=-14, fontSize=12, color='#333')
               + base_t.transform_filter("datum.side == 'top'").mark_text(align='left', dx=4, dy=-18, fontSize=12, fontWeight='bold', color=INK))
        show(band + pts + txt, 360)
    with c2:
        h5('Chance that money is still left, by age')
        x = np.arange(age, A['plan_to_age'] + 1)
        rows = []
        for k_, lab_ in [(sq, 'Status quo'), (best, 'Recommended: ' + pf_label(best).replace('Strategy, ', ''))]:
            rows += [dict(age=a, portfolio=lab_, alive=s_, wealth=m_) for a, s_, m_ in zip(x, plan['alive'][k_], plan['median'][k_])]
        alive = pd.DataFrame(rows)
        dom = list(alive['portfolio'].unique())
        ch = alt.Chart(alive).mark_line(strokeWidth=3, interpolate='monotone').encode(
            x=alt.X('age:Q', title='Age', scale=alt.Scale(domain=[age, A['plan_to_age']], nice=False), axis=alt.Axis(format='d')),
            y=alt.Y('alive:Q', title=None, axis=alt.Axis(format='%'), scale=alt.Scale(domain=[0, 1.05], nice=False)),
            color=alt.Color('portfolio:N', scale=alt.Scale(domain=dom, range=[INK, RED]), legend=alt.Legend(**LEGEND)),
            tooltip=[alt.Tooltip('portfolio:N', title='Portfolio'), alt.Tooltip('age:Q', title='Age'),
                     alt.Tooltip('alive:Q', title='Money left in', format='.0%'), alt.Tooltip('wealth:Q', title='Median wealth ($m)', format='$,.1f')])
        endp = alive[alive['age'] == alive['age'].max()].copy()
        endp['txt'] = endp['alive'].map(lambda v: f'{v:.0%}')
        end_lbl = alt.Chart(endp).mark_text(align='right', dx=-2, dy=-12, fontSize=13, fontWeight='bold').encode(
            x='age:Q', y='alive:Q', text='txt:N', color=alt.Color('portfolio:N', scale=alt.Scale(domain=dom, range=[INK, RED]), legend=None))
        show(ch + end_lbl, 360)
        gone = tab.loc[sq, 'Median age money runs out (if it does)']
        st.caption(f'Share of the 5,000 scenarios in which the client still has money at each age. '
                   + (f'Status quo: in the typical scenario the money is gone at {gone:.0f}. ' if gone == gone else '')
                   + f'Recommended: the money lasts to 95 in {tab.loc[best, SUCC]:.0%} of scenarios.')

    st.write('')
    h5('Monte Carlo simulation: how the client\'s wealth develops in 5,000 scenarios ($m, today\'s dollars)')
    order = [best, sq] + [p for p in tab.index if p not in (best, sq)]
    c1, c2 = st.columns([1, 2.2], gap='large')
    pick = c1.selectbox('Portfolio', order, format_func=lambda p: p + (' (recommended)' if p == best else ''), key='mc_pick')
    paths, (p10, p50, p90) = plan['mc'][pick]
    x = np.arange(age, A['plan_to_age'] + 1)
    c1.markdown(f'<div class="box reco" style="margin-top:8px">Each grey line is one simulated life: a random career end from the '
                f'Transfermarkt data and random 12-month blocks of market history. Red: the median; shaded: 8 of 10 scenarios lie in '
                f'this band. Lines that leave the chart at the top are very good scenarios.<br><br>Lasts to 95: <b>{tab.loc[pick, SUCC]:.0%}</b><br>Median wealth at 67: '
                f'<b>{money(tab.loc[pick, "Median wealth at 67 ($m, today)"], "m")}</b><br>Bad case (1 in 10) at 67: '
                f'<b>{money(tab.loc[pick, "Bad case (10%) wealth at 67 ($m, today)"], "m")}</b></div>', unsafe_allow_html=True)
    sp_df = pd.DataFrame([dict(path=i, age=a, w=v) for i, row in enumerate(paths) for a, v in zip(x, row)])
    band_df = pd.DataFrame({'age': x, 'lo': p10, 'mid': p50, 'hi': p90})
    i67 = min(max(67 - age, 1), len(p90) - 1)            # the years up to 67 and the whole median stay visible; very good paths leave at the top
    ytop = max(float(np.nanmax(p90[: i67 + 1])) * 1.3, float(np.nanmax(p50)) * 1.08, 1.0)
    xsc = alt.Scale(domain=[age, A['plan_to_age']], nice=False)
    ysc = alt.Scale(domain=[0, ytop], nice=True, clamp=True)
    spag = alt.Chart(sp_df).mark_line(strokeWidth=0.8, opacity=0.35, color=GREY, clip=True).encode(
        x=alt.X('age:Q', title='Age', scale=xsc, axis=alt.Axis(format='d')),
        y=alt.Y('w:Q', title=None, scale=ysc, axis=alt.Axis(format='$,.0f')), detail='path:N')
    bandc = alt.Chart(band_df).mark_area(color=RED, opacity=0.12, clip=True).encode(x=alt.X('age:Q', scale=xsc), y=alt.Y('lo:Q', scale=ysc), y2='hi:Q')
    midc = alt.Chart(band_df).mark_line(color=RED, strokeWidth=3, clip=True).encode(
        x=alt.X('age:Q', scale=xsc), y=alt.Y('mid:Q', scale=ysc),
        tooltip=[alt.Tooltip('age:Q', title='Age'), alt.Tooltip('mid:Q', title='Median ($m)', format='$,.1f'),
                 alt.Tooltip('lo:Q', title='Bad case, 1 in 10 ($m)', format='$,.1f'), alt.Tooltip('hi:Q', title='Good case, 1 in 10 ($m)', format='$,.1f')])
    with c2:
        show(spag + bandc + midc, 475)

    st.write('')
    h5(f'Spending per year after the career that lasts to 95 in 90% of scenarios ($k, today\'s dollars; dashed line: planned {money(plan_spend, "k")})')
    sp_ = tab[SUST].sort_values(ascending=False).reset_index().rename(columns={'index': 'portfolio', SUST: 'spend'})
    sp_['label'] = sp_['portfolio'].map(lambda p: pf_label(p) + (' (recommended)' if p == best else ''))
    sp_['fill'] = sp_['portfolio'].map(lambda p: RED if p == best else (INK if p == sq else PALE))
    sp_['tcol'] = sp_['portfolio'].map(lambda p: '#FFFFFF' if p in (best, sq) else INK)
    sp_['txt'] = sp_['spend'].map(lambda v: money(v, 'k'))
    sp_['zero'] = 0.0
    y = alt.Y('label:N', sort=None, title=None, axis=alt.Axis(labelLimit=400, labelFontSize=12, labelPadding=8))
    bars = alt.Chart(sp_).mark_bar(cornerRadiusEnd=3, height=22).encode(
        y=y, x=alt.X('spend:Q', title=None, axis=alt.Axis(format='$,.0f')), color=alt.Color('fill:N', scale=None),
        tooltip=[alt.Tooltip('label:N', title='Portfolio'), alt.Tooltip('spend:Q', title='Sustainable spending ($k)', format='$,.0f')])
    lbl = alt.Chart(sp_).mark_text(align='left', dx=8, fontSize=12, fontWeight='bold').encode(
        y=y, x='zero:Q', text='txt:N', color=alt.Color('tcol:N', scale=None))
    rule = alt.Chart(pd.DataFrame({'x': [plan_spend]})).mark_rule(color=INK, strokeDash=[4, 3], strokeWidth=1.5).encode(x='x:Q')
    show(bars + lbl + rule, 300)

# ------------------------------------------------------------------ tab 5: recommendation
with t5:
    gone = tab.loc[sq, 'Median age money runs out (if it does)']
    c1, c2 = st.columns([1.1, 1], gap='large')
    with c1:
        h5('Our assessment')
        conf, sq_p, best_p = A['confidence'], tab.loc[sq, SUCC], tab.loc[best, SUCC]
        sust_best, sust_cash = tab.loc[best, SUST], tab.loc['Treasury bills', SUST]
        sq_txt = (f"With {sq.split('(')[1].rstrip(')')} the money lasts to {A['plan_to_age']} in <b>{sq_p:.0%}</b> of scenarios"
                  + (f'; typically it is gone at <b>{gone:.0f}</b>' if gone == gone and sq_p < 0.5 else '') + '.')
        if sq_p >= conf:
            st.markdown(f'<div class="box reco"><b>Status quo: the plan is funded.</b> {sq_txt}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f"""<div class="box bad"><b>Status quo: the plan is not funded.</b> {sq_txt}
            In cash the client could spend only <b>{money(sust_cash, 'k')}</b> a year after the career.</div>""", unsafe_allow_html=True)
        if sust_best <= 0:
            st.markdown(f"""<div class="box bad"><b>No portfolio can fund this plan.</b> Even with no spending after the career the money
            runs out in more than {1 - conf:.0%} of scenarios, because spending while playing is higher than what the client earns
            and owns. Spending while playing has to come down first.</div>""", unsafe_allow_html=True)
        else:
            gap = (f'<br><br>At the planned <b>{money(plan_spend, "k")}</b> a year after the career the money lasts only in '
                   f'<b>{best_p:.0%}</b> of scenarios. The plan becomes safe ({conf:.0%} of scenarios) at about '
                   f'<b>{money(sust_best, "k")}</b> a year.') if best_p < conf else ''
            st.markdown(f"""<div class="box reco"><b>Recommendation: {pf_label(best)}.</b><br>
            Highest chance within the client's {max_loss:.0%} loss limit: <b>{best_p:.0%}</b> (historical worst loss
            {tab.loc[best, 'Historical max drawdown']:.0%}). Sustainable spending after the career:
            <b>{money(sust_best, 'k')} a year</b> in today's dollars.{gap}
            <br><br><b>Next steps</b>
            <ul><li>Agree a spending budget for after the career.</li>
            <li>Discuss insurance against a career-ending injury.</li>
            <li>Review the plan at every contract renewal.</li></ul></div>""", unsafe_allow_html=True)
    with c2:
        h5(f'What changes the chance that the money lasts (percentage points, today {sens_base:.0%})')
        lev = sens_lev.reset_index()
        lev.columns = ['change', 'pp']
        lev['txt'] = lev['pp'].map(lambda v: f'{v:+.1f} pp')
        lev['pos'] = lev['pp'] > 0
        lim = max(abs(lev['pp']).max() * 2.1, 2)          # room for the value labels next to the bars
        y = alt.Y('change:N', sort=list(lev['change']), title=None, axis=alt.Axis(labelLimit=400, labelFontSize=12, labelPadding=8))
        ch = alt.Chart(lev).mark_bar(cornerRadiusEnd=3, height=18).encode(
            y=y, x=alt.X('pp:Q', title=None, scale=alt.Scale(domain=[-lim, lim]), axis=alt.Axis(labelExpr="datum.value > 0 ? '+' + datum.value : datum.value")),
            color=alt.condition('datum.pp > 0', alt.value(TEAL), alt.value(RED)),
            tooltip=[alt.Tooltip('change:N', title='Change'), alt.Tooltip('pp:Q', title='Effect (pp)', format='+.1f')])
        base_l = alt.Chart(lev).encode(y=y, x='pp:Q', text='txt:N')
        lbl = (base_l.transform_filter('datum.pos').mark_text(align='left', dx=6, fontSize=12, color='#333')
               + base_l.transform_filter('!datum.pos').mark_text(align='right', dx=-6, fontSize=12, color='#333'))
        zero = alt.Chart(pd.DataFrame({'x': [0]})).mark_rule(color=GREY).encode(x='x:Q')
        show(ch + lbl + zero, 30 * len(lev) + 20)

    st.write('')
    h5(f'Chance the money lasts to 95 with {pf_label(best)}: spending after the career against the length of the career')
    shift_names = {-2: '-2 years', -1: '-1 year', 0: f'Expected ({med_exit})', 1: '+1 year', 2: '+2 years'}
    g = sens_grid.copy()
    g.index = [f'{v:.0%} of today ({money(spend * v / 1e3, "k")})' for v in g.index]
    gl = g.reset_index().melt('index', var_name='shift', value_name='p').rename(columns={'index': 'spending'})
    gl['career'] = gl['shift'].map(shift_names)
    gl['txt'] = gl['p'].map(lambda v: f'{v:.0%}')
    gl['now'] = (gl['shift'] == 0) & gl['spending'].str.startswith(f'{spend_ret:.0%} ')
    xg = alt.X('career:N', sort=[shift_names[d] for d in sorted(shift_names)], title='End of the career compared with the expected age',
               axis=alt.Axis(orient='top', labelAngle=0, labelLimit=200, labelFontSize=12, labelOverlap=False))
    yg = alt.Y('spending:N', sort=list(g.index), title='Spending after the career', axis=alt.Axis(labelLimit=300, labelFontSize=12))
    cells = alt.Chart(gl).mark_rect(stroke='#FFFFFF', strokeWidth=2).encode(
        x=xg, y=yg, color=alt.Color('p:Q', scale=alt.Scale(domain=[0, 1], range=['#EEF4F4', '#9DC0C2', TEAL]), legend=None),
        tooltip=[alt.Tooltip('spending:N', title='Spending after the career'), alt.Tooltip('career:N', title='End of the career'),
                 alt.Tooltip('p:Q', title='Money lasts to 95', format='.0%')])
    now = alt.Chart(gl[gl['now']]).mark_rect(fill=None, stroke=INK, strokeWidth=2.5).encode(x=xg, y=yg)
    txt = alt.Chart(gl).mark_text(fontSize=13, fontWeight='bold').encode(x=xg, y=yg, text='txt:N',
                                                                        color=alt.condition('datum.p > 0.6', alt.value('#FFFFFF'), alt.value(INK)))
    c1, c2 = st.columns([2.2, 1], gap='large')
    with c1:
        show(cells + now + txt, 36 * len(g) + 40)
    with c2:
        st.markdown(f'<div class="box reco">Each cell is the share of the 5,000 scenarios in which the money lasts to 95. The framed '
                    f'cell is the current plan. Read across a row to see what an earlier or later end of the career does; read down a '
                    f'column to see how much spending after the career the plan can carry.</div>', unsafe_allow_html=True)

    labels = {p: pf_label(p) for p in tab.index}
    with st.container(key='dl'):
        st.download_button('Download the plan (Excel)', X.plan_workbook(tab, best, sens_lev / 100, client, labels),
                           file_name='client_plan.xlsx', mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    st.caption('How the plan is calculated: career length from Transfermarkt exit rates; market returns drawn in 12-month blocks from '
               'Aug 2002 to Oct 2026, the same draws for every portfolio. Taxes: the sidebar tax rate applies to football income, '
               f'income after the career is taxed at {A["side_tax_rate"]:.0%}, and investment gains are taxed at '
               f'{client["capital_gains_tax"]:.0%} only when assets are sold to pay for spending, on the gain in what is sold, after '
               'offsetting earlier realised losses; trades inside the strategy are treated as tax-free (held in a fund). '
               'The backtest on the Strategy tab is shown before taxes. Further limitations: one 24-year market history, constant '
               f'inflation of {A["inflation"]:.1%}, no currency risk.')

# ------------------------------------------------------------------ footer
team = ''.join(f'<div>{n} ({i})</div>' for n, i in TEAM)
st.markdown(f'<div class="foot"><b>Nova SBE project, 2270 Financial Modeling, Group W</b><div class="team">{team}</div></div>',
            unsafe_allow_html=True)
