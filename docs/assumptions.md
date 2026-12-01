# Assumptions

All inputs live in two dictionaries: `CLIENT` and `ASSUMPTIONS` in `planner.py` (client side), and the constants at the top of `core.py` (market side). Nothing is hard-coded in the logic. In the app, the client inputs can be changed in the sidebar.

## Market side (`core.py`)

| Constant | Value | Source / reason |
|---|---|---|
| `DATA_START`, `BT_START`, `END` | 2001-01-01, 2002-08-01, 2026-11-01 | SHY/IEF start mid-2002; 2001 data warms up the moving average and volatility |
| `WINDOW` | 10 months | Faber (2007) |
| `VOL_WINDOW` | 60 trading days | Moreira and Muir (2017) use short windows; 60 days balances noise and speed |
| `TC` | 0.1% per unit turnover | ETF spread + commission; sensitivity 0 to 0.5% in the notebook |
| Vol targets | 8, 10, 12, 15% | 10% is the base case of the prospectus |

## Client side (`planner.py`)

| Key | Value | Source / reason |
|---|---|---|
| `inflation` | 2.5% | Close to central bank targets; all results in today's dollars |
| `plan_to_age` | 95 | Longevity risk |
| `min_peak_value` | EUR 5m | Established top-league professionals |
| `last_complete_season` | 2023 | Later seasons are censored |
| `wage_elasticity` | 0.5 | Wages are stickier than market values (assumption) |
| `early_end_prob` | 1% p.a. | Injury risk before the contract ends (assumption) |
| `endorse_decay` | 50% p.a. | Sponsors leave quickly after retirement (assumption) |
| `side_tax_rate` | 35% | Assumption |
| `capital_gains_tax` (client input) | 25% by default, 0 to 50% in the sidebar | Close to the German flat tax on investment income. Paid only when assets are sold to pay for spending, on the gain in what is sold (cost basis), after offsetting earlier realised losses. Trades inside the strategy count as tax-free (the strategy is held in a fund). Today's wealth starts with no unrealised gain |
| `n_paths`, `block`, `seed` | 5,000, 12 months, 2270 | Same as the notebook, so the numbers match |
| `confidence` | 90% | Sustainable spending definition |

Illustrative client (defaults in the sidebar): age 29, midfielder, contract to 31, salary $2m, bonus 15%, endorsements $150k, tax 45%, costs 5%, wealth $3m with 10% in equities, spending $400k while playing and 75% of that afterwards, side income $120k to 50, pension $30k from 67, maximum loss accepted 20%, tax on investment gains 25%.
