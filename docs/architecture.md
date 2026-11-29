# Architecture

## In one sentence
The notebook decides every number; the app reuses the **same functions** and only adds a user interface.

## Modules

| File | Role | Notebook sections with the same code |
|---|---|---|
| `app.py` | Streamlit page: sidebar intake form, fixed title bar and tabs, KPI row, five tabs, charts (Altair), loading window. No finance logic. | none |
| `data.py` | Loads the data through the notebook's functions, checks them, retries up to three times, keeps a copy of the last good download in `~/.cache/footballer-wealth-planner/` and uses it if a source does not answer. | none |
| `sensitivity.py` | Sensitivity of the success rate: 12 single changes and a two-way table (spending after the career x career length). Repeats the draws of `planner.make_plan` (same seed and order), so the base case equals the plan table. | none |
| `export.py` | Excel download of the plan (openpyxl): three formatted sheets. | none |
| `core.py` | Market side: download data (yfinance, FRED), trend + volatility-target backtest, transaction costs, performance measures, the universe of portfolios we can offer. | 4 to 8 |
| `planner.py` | Client side: Transfermarkt career data, exit hazards, salary path, cash flows, Monte Carlo, sustainable spending, recommendation and levers. | 1 to 3, 12 to 13 |
| `assets/` | Nova SBE logo (SVG and PNG). | |
| `.streamlit/config.toml` | Theme: red accent, warm greys, ivory sidebar. | |
| `tests/` | pytest on synthetic data. | 7 (look-ahead test) |

## Data flow

```
Yahoo Finance (SPY, SHY, IEF, ^SP500TR) ─┐
FRED TB3MS (risk-free) ──────────────────┼─> core.load_market_data ─> core.market_universe ─┐
                                         │                                                  │ monthly net log returns
Transfermarkt dataset (players, values) ──┴─> planner.load_career_data ─> prepare_careers ──┤ of every portfolio
                                                                                            v
Sidebar inputs (client) ───────────────────────────────────────────────> planner.make_plan ─> tables, paths, levers
                                                                                            v
                                                                                   app.py: tabs and charts
```

## Loading and failures
- `data.market()` and `data.careers()` call the notebook's download functions, check the result (all four tickers, daily SPY prices, T-bill rates, enough careers) and retry up to three times.
- A good download is saved in `~/.cache/footballer-wealth-planner/` (outside the repository). If a source does not answer, the saved copy is used and the app says so under the KPI row.
- Without a saved copy, `DataUnavailable` reaches `app.py`, which closes the loading window and shows the reason with a "Try again" button instead of a traceback. Failed loads are not cached, so "Try again" really downloads again.

## Caching
- `st.cache_data` caches the downloads (market data, career data) and the market universe, so they run once per server start.
- The sidebar is a form: the plan is recomputed only when "Calculate the plan" is clicked and all inputs pass the checks (`check_inputs` in `app.py`). With 5,000 paths this takes a few seconds. While it runs, a loading window on top of the page lists the steps (`overlay()` in `app.py`); it is shown only when the inputs changed, so switching tabs never shows it.

## Why this design
- **One source of truth.** Graders receive the notebook; the app must give the same numbers. Copying the functions verbatim (and checking the headline numbers against the notebook with the same seed) is simpler and safer than a shared package the notebook would have to install.
- **No data files.** Everything is downloaded at start-up through public endpoints, as the assignment requires for the notebook.
- **No keys or secrets.** None of the sources needs an API key.
