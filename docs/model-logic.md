# Model logic

Every calculation in plain words first, then where it lives in the code.

## 1. The strategy (`core.backtest`)
1. **Trend filter.** At the end of each month compare SPY with its 10-month simple moving average. Above: equities are allowed. Below: switch to short Treasuries (SHY).
2. **Volatility target.** Measure the realised volatility of SPY over the last 60 trading days (annualised). Equity weight = min(1, target / realised vol). Calm markets: fully invested. Stormy markets: smaller position. The rest sits in SHY.
3. **Timing.** The decision made with month-end data at t earns the return of month t+1 (`decision.shift(1)`). This is what makes the backtest free of look-ahead bias.
4. **Costs.** Turnover = 2 x |new weight - drifted old weight|, where the old weight has drifted with the month's returns. Cost = turnover x 0.1%, deducted from the log return.

## 2. Performance measures (`core.performance`)
Monthly log returns, risk-free rate = FRED 3-month T-bill (TB3MS), converted to a monthly log rate and lagged one month.

| Measure | Formula | What it tells the client |
|---|---|---|
| Ann. average return | 12 x mean(R) | Typical yearly return |
| Volatility | sqrt(12) x std(R) | How much returns swing |
| Sharpe ratio | 12 mean(R - Rf) / (sqrt(12) std(R - Rf)) | Return per unit of total risk |
| Beta | cov(R - Rf, Rm - Rf) / var(Rm - Rf), **not annualised** | Share of stock market moves he takes |
| Alpha (ann.) | 12 x (mean(R - Rf) - beta x mean(Rm - Rf)) | Return not explained by market exposure |
| Information ratio | 12 mean(R - Rb) / (sqrt(12) std(R - Rb)) | Active return per unit of tracking error, vs. S&P 500 and vs. 60/40 |
| Max drawdown | largest fall from a previous peak | The worst loss he would have had to sit through |

## 3. The client (`planner.py`)
1. **Career length.** Players from the Transfermarkt dataset whose peak market value reached EUR 5m. For every age and position: share of players who play their last season at that age (exit hazard, life-table method). Seasons after 2023 are treated as still running (censored). Before his contract ends only an early end (injury, 1% p.a.) can stop him.
2. **Income.** Salary is fixed until the contract ends, then follows the median change of a player's *own* market value at that age, damped by a wage elasticity of 0.5. Plus bonuses and endorsements; after tax (45%) and costs (5%).
3. **Spending and later income.** While playing: planned spending. After the career: 75% of that (lifestyle is sticky), side income until 50 and a pension from 67, all growing with inflation.
4. **Monte Carlo.** 5,000 paths. Each path draws a career end and a sequence of yearly returns: for every year a random 12-month block of history (block bootstrap keeps crash clustering). The same blocks are used for every portfolio (common random numbers), so differences between portfolios are not noise.
5. **Tax on investment gains** (in `planner.simulate`, since v7; v6 taxed every year's gain). The simulation keeps a cost basis for each path. Savings buy assets at their value; a shortfall sells assets, and only the gain share of what is sold (1 minus cost basis over value) is taxed at the client's rate, after offsetting realised losses carried forward. The sale is grossed up so that the spending is covered after tax, and the plan fails if selling everything after tax cannot cover the year. Gains are not taxed while held, and trades inside the strategy count as tax-free (held in a fund). The backtest on the Strategy tab is shown before tax.
6. **Success.** Wealth never falls below zero before age 95.
7. **Sustainable spending.** The highest post-career spending that still succeeds in 90% of paths, found by bisection.
8. **Recommendation.** Among the portfolios whose historical max drawdown is at most the client's stated maximum loss, the one with the highest success rate.
9. **Levers.** Change one input (one more season, two seasons less, 10% less spending, no side income) and show how much the success rate changes.
