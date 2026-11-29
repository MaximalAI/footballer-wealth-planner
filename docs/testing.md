# Testing

```bash
uv run pytest
```

All tests use synthetic data and need no internet connection (33 tests, about 2 seconds).

| File | What it proves |
|---|---|
| `tests/test_core.py` | Full equity weight earns exactly the equity return and never trades; costs = turnover x rate; the weight in month t is the decision of month t-1; **no look-ahead**: a crash injected after a date does not change any weight before it; the vol target keeps weights between 0 and 1; max drawdown from a known path; the benchmark against itself has beta 1, alpha 0 and no information ratio |
| `tests/test_data.py` | Complete market data pass the check; missing tickers, daily prices or T-bill rates are named; a source that first answers empty is retried; a broken source gives a clear error; the saved copy is used when a source fails; without a copy the error is raised |
| `tests/test_export.py` | The Excel download has three sheets, rounded values, thousands-separator formats and the recommended row in bold |
| `tests/test_sensitivity.py` | Every lever points the right way (more spending or a shorter career never helps), levers are sorted, the base case equals the simulation, the two-way table is monotonic, sample paths and percentiles |
| `tests/test_inputs.py` | The default inputs are valid; amounts with separators or a dollar sign are read correctly; text, negative amounts, a contract ending before today's age and an empty name give clear messages |
| `tests/test_planner.py` | Survival starts at 1 and never rises; salary is fixed until the contract ends; no football income after the career and the lower retirement spending; wealth stays constant with zero returns and balanced cash flows; ruin is detected; the bootstrap uses the same blocks for every portfolio; the portfolio mix; career draws are reproducible with the seed; sustainable spending falls when we demand more confidence |

## Checked by hand
- App and notebook give the same headline numbers with `n_paths = 5000` and `seed = 2270` (status quo lasts 0%, Strategy 15% lasts 92%, sustainable spending $319k).
- All five tabs render without exceptions at 1440 x 900 and 1280 x 800; every KPI box has the same height; no overlapping or truncated text (checked on screenshots for v3).
