# AGENTS.md

## Project
Footballer Wealth Planner, the optional app of Group W (2270 Financial Modeling, Nova SBE). Streamlit dashboard around the same functions as the submission notebook `GroupW_Notebook_v2.ipynb`.
- Current version: the spec named in the prompt, for example `specs/v6-tax-on-investment-gains.md`
- Architecture: `docs/architecture.md`, model in detail: `docs/model-logic.md`, inputs: `docs/assumptions.md`, tests: `docs/testing.md`

## Commands
- Install dependencies: `uv sync`
- Run the app: `uv run streamlit run app.py`
- Run the tests: `uv run pytest`

## Structure
- `app.py`: Streamlit page (UI only).
- `data.py`: loads the market and career data with checks, retries and a local copy in `~/.cache/footballer-wealth-planner/`.
- `sensitivity.py`: one-change-at-a-time and two-way sensitivity, built only from `planner.py` functions with the same random draws.
- `export.py`: Excel download of the plan (formatting only, no finance logic).
- `core.py`: market data, backtest, performance (same code as notebook Sections 4 to 8).
- `planner.py`: career data, cash flows, Monte Carlo, recommendation (same code as Sections 1 to 3 and 12 to 13).
- `assets/`: Nova SBE logo (transparent) and favicon. `.streamlit/config.toml`: theme.
- `tests/`: pytest on synthetic data, no internet.

## Code rules
- `core.py` and `planner.py` must stay identical to the notebook. Change the notebook first, then copy. Exception since v6: `planner.after_tax` (tax on investment gains, `client['capital_gains_tax']`); with a tax of 0 it changes nothing, so the notebook's numbers are reproduced.
- All inputs live in `CLIENT` / `ASSUMPTIONS` (`planner.py`) and the constants at the top of `core.py`. No numbers hard-coded in the logic.
- Decisions at month t may only use data up to t (`shift(1)`); the look-ahead test must keep passing.
- Only libraries from the course: numpy, pandas, yfinance, streamlit (+ altair for charts, openpyxl for the Excel download).
- User-facing text: English, gender-neutral ("the client"), numbers with thousands separators (1,000), no middle dots as separators.
- Never commit data files (the offline copy stays in the user's home folder), `.env` or secrets. No em dashes in texts.

## Branch rules
- Never work directly on `main`. One branch per version (`v1`, `v2`, ...), with a spec in `specs/`.
- Do not commit, push or merge unless asked.

## Before reporting a task as done
1. run `uv run pytest` and show the output,
2. list the changed files,
3. explain how to check the change in the running app.
