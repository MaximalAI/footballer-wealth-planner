# Footballer Wealth Planner

A dashboard for a wealth manager whose client is a professional footballer. Enter the client's age, position, contract, income, spending and the largest loss the client accepts. The app shows:

- how long the top-flight career is likely to last;
- how much of the lifetime income comes before then;
- whether the money lasts to age 95 under each portfolio;
- which portfolio we recommend.

Our product, the **Second Half Strategy**, invests in US equities with two safety rules: a trend filter and a volatility target.

| | |
|---|---|
| **Live app** | https://footballer-wealth-planner.streamlit.app (Streamlit Community Cloud, branch `v7`; after a period without visitors it sleeps: click "Yes, get this app back up" and wait about a minute) |
| **Source code** | this repository; branch `v7` is the current version |
| **Notebook and prospectus** | submitted on Moodle (`GroupW_Notebook_v2.ipynb`, investor prospectus PDF); the app uses the same functions |

Optional app of the group assignment for *2270 Financial Modeling*, Nova SBE (T2 2026/27), **Group W**. Current version: **v7**.

## Objectives
**Project objectives.**
- Turn the backtest of our strategy into an answer for one concrete client: "So what does this mean for me?"
- Keep every number identical to the submission notebook: `core.py` and `planner.py` are the notebook's own functions; `app.py` only draws.
- Let the user change meaningful assumptions (career, income, spending, loss tolerance) and immediately see:
  - the strategy's performance against the S&P 500 and a 60/40 portfolio;
  - the effect on the client's plan.
- Work in small, reviewable steps: one branch and one spec per version, automated tests for the core calculations.

**Client objective.** Make the money a footballer earns in 6 to 10 years last for the next 60, without a drawdown the client would panic-sell in.

## Team
| Name | Student number |
|---|---|
| Maximilian Friedrich Kienzle | 79927 |
| Marvin Jan Kramer | 79997 |
| Jonas Vasterling | 66801 |
| Jan Andreas Hoffmann | 81217 |
| Vincent Wilhelm Barth | 80438 |
| Emmanuel-antonio Mnich | 79848 |

## How we developed the app: approach from *Introduction to Programming*
We built the app with the approach and the repository structure we learned in the Nova SBE course *Introduction to Programming* (and used for our project there, [Nova Campus Tycoon](https://github.com/MaximalAI/nova-campus-tycoon)):

- **Specs first.** Every version starts with a written spec in `specs/` (Why / What / Out of scope / Done when). The "Done when" list is the acceptance test of that version.
- **One branch per version.** `v1` to `v7` each live on their own branch; the newest branch is the current version, so the history of decisions stays visible.
- **Logic separated from the interface.** Python modules decide every number, the Streamlit page only shows them: `data.py` loads and checks the data, `core.py` and `planner.py` calculate (the same code as the submission notebook), `sensitivity.py` tests one change at a time with the same functions, `export.py` writes the Excel file, `app.py` draws.
- **All inputs in one place.** Client inputs and model assumptions live in `CLIENT` / `ASSUMPTIONS` (`planner.py`) and the constants at the top of `core.py`; nothing is hard-coded in the logic.
- **Automated tests for the rules.** pytest on synthetic data (no internet), written for each version, for example the look-ahead test, the Monte Carlo checks and the data-loading checks.
- **Reproducible setup with uv.** `pyproject.toml` and `uv.lock` pin the packages; `uv sync`, `uv run pytest`, `uv run streamlit run app.py` work the same on every computer.
- **Rules for AI coding assistants.** `AGENTS.md` and `CLAUDE.md` contain the project rules (structure, code rules, branch rules, what to check before a task counts as done), as in the programming course.
- **Documentation for readers who do not open the code.** `docs/` explains the model, the assumptions, the architecture and the tests.

## Documentation: where to start
1. **This README:** what the app does and how to run it.
2. **`docs/model-logic.md`:** every calculation in plain words:
   - the strategy and the performance measures;
   - career data, cash flows and the Monte Carlo;
   - the recommendation.
3. **`docs/assumptions.md`:** every input with its value and source.
4. **`docs/architecture.md`:** modules, data flow, caching, the data checks and the offline copy, and why the app reuses the notebook's functions.
5. **`docs/testing.md`:** what each test proves.
6. **`specs/`:** one spec per version (Why / What / Out of scope / Done when).

## How to run the application
### Option 1: open the link (recommended)
Open the Streamlit link above in any browser. Nothing to install.

### Option 2: run it on your own computer
**Installation**
1. Install Python 3.11 or newer and [uv](https://docs.astral.sh/uv/):
   ```bash
   # macOS / Linux
   curl -LsSf https://astral.sh/uv/install.sh | sh
   # Windows (PowerShell)
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
   ```
2. Get the code and install the dependencies (uv reads `pyproject.toml` and `uv.lock`):
   ```bash
   git clone https://github.com/MaximalAI/footballer-wealth-planner.git
   cd footballer-wealth-planner
   uv sync
   ```

**Run**
```bash
uv run streamlit run app.py
```
Streamlit opens the app at <http://localhost:8501>. It needs an internet connection, because it downloads the market data and the career data at start-up. If a source does not answer (for example Yahoo Finance after too many requests), the app tries again and then uses the last good copy saved on this computer (`~/.cache/footballer-wealth-planner/`); without such a copy it explains the problem and offers "Try again". A loading window shows the progress: the first start takes about a minute (download plus 5,000 Monte Carlo paths); after that, changes in the sidebar take a few seconds.

Update an existing copy to the newest version:
```bash
cd footballer-wealth-planner
git fetch origin && git checkout v7 && git pull
uv run streamlit run app.py
```

Without uv: `pip install -r requirements.txt` and `streamlit run app.py`.

## Run the tests
```bash
uv run pytest
```
33 tests on synthetic data, no internet needed. Details: `docs/testing.md`.

## What the app does
**Sidebar: client intake.** Age, position, contract length, salary, bonuses, sponsoring, tax and fees, wealth and its equity share today, the tax rate on investment gains, spending while playing and after, side income, pension, and the largest loss the client accepts. Change any inputs, then click **Calculate the plan**: the inputs are checked first (sensible ranges; the contract must not have ended before today's age, because the planner is for active players; side income from the end of the contract up to 95) and problems are explained in plain language.

**KPI row.** The row shows five numbers:
- median age his career ends;
- whether his current portfolio lasts to 95;
- the recommended portfolio;
- its success rate;
- the spending it can sustain.

**Tabs**

| Tab | Question it answers |
|---|---|
| Career | How likely is he to still be playing at each age, and how does a player's market value change with age? (Transfermarkt data, by position) |
| Status quo | What does he earn, spend and save, and how much of his lifetime income comes before the career ends? |
| Strategy | What would the client's wealth be worth today if invested in a chosen year, in the strategy, 60/40 or the S&P 500? One chart with the value on top and the strategy's monthly equity share below (one hover reads both); plus the performance table and the drawdowns since 2002 |
| Financial plan | For each portfolio: how often does the money last to 95, and how deep did it fall historically? The chance that money is still left at each age, the Monte Carlo simulation (60 of 5,000 wealth paths with median and range, any portfolio) and the sustainable spending |
| Recommendation | Which portfolio, how much the client can spend, 14 sensitivities (career, spending, side income, income tax, tax on investment gains, inflation, pension), a two-way table of spending against career length, and the plan as an Excel download |

**Data sources.**
- Yahoo Finance: SPY, SHY, IEF and ^SP500TR, monthly, plus daily SPY for volatility.
- FRED TB3MS: risk-free rate.
- Transfermarkt dataset by dcaribou: players and market values.

All data are downloaded at start-up. No API keys and no data files.

## Project
Nova SBE project, 2270 Financial Modeling, Group W.
