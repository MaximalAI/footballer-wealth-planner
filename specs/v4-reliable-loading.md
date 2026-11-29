# v4: Reliable start-up and documentation of the approach

## Why
On Maxi's MacBook the app stopped with `ValueError: high <= 0` in `bootstrap_returns`, and the loading window stayed on top of the error. Cause: at start-up Yahoo Finance answered with empty data (this happens after many requests in a short time), the empty data went straight into the backtest and the Monte Carlo, and the failed result was kept in Streamlit's cache until the app was restarted. Graders start the app once and must not see a traceback.

## What
- New module `data.py` (the data step of our programming-course structure) between the notebook's download functions and the app:
  - **checks** every download before it is used (all four tickers, daily SPY prices, T-bill rates, enough player careers);
  - **retries** a source up to three times with short waits;
  - **saves a copy** of every good download in `~/.cache/footballer-wealth-planner/` (outside the repository) and uses it when a source does not answer, with a note under the KPI row;
  - raises `DataUnavailable` with a plain-language reason otherwise.
- `app.py`: a failed load is never cached; the loading window always closes (`try/finally`); instead of a traceback the app shows what went wrong and a "Try again" button.
- `core.py` and `planner.py` unchanged (same as the notebook).
- README: new section on how the app was developed with the approach and structure from *Introduction to Programming*.

## Out of scope
Changes to the model or the numbers; committing data files to the repository.

## Done when
- `uv run pytest` passes (23 tests; `tests/test_data.py` covers checks, retries, the saved copy and the error without a copy).
- With all sources blocked and no saved copy, the app shows the message and "Try again", no traceback, no loading window left open.
- With all sources blocked and a saved copy, the app runs and says that it uses the copy and from when.
- Normal start: unchanged results (status quo 0%, recommended Strategy 15% with 92%, sustainable spending $319k).
