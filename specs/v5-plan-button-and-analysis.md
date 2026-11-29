# v5: Calculate button, checked inputs, Monte Carlo view and more sensitivity

Source: Maxi's review with six screenshots (29 Nov 2026).

## Why
- Every change in the sidebar started a new calculation of 5,000 scenarios, so entering several inputs was slow.
- Some inputs could break the app: age 40 made the contract slider invalid and showed a technical error.
- The strategy tab showed the equity share in a separate chart, without a link to the value chart.
- The financial plan did not show the Monte Carlo simulation itself, and the recommendation had only five levers.
- The caption "no taxes on investment returns" was confusing, because the sidebar has a tax rate.
- The project context was missing under the logo.

## What
- **Sidebar as a form:**
  - Nothing is calculated until "Calculate the plan" is clicked.
  - All inputs are checked first: amounts between sensible limits, the contract not ending before today's age, and the side income lasting beyond today's age.
  - Problems are listed in plain language, and the plan keeps the last valid inputs.
  - Age is limited to 17 to 39.
  - `client.showErrorDetails = "none"` hides tracebacks if anything unexpected happens.
- **Below the logo:** "Group project, 2270 Financial Modeling".
- **Strategy tab:**
  - One chart with two panels on the same time axis: the value of the portfolios, and below it the strategy's monthly share in equities. A single hover reads both.
  - A drawdown chart takes the old equity chart's place.
  - Performance table: a wide first column and three equally wide portfolio columns.
- **Financial plan:**
  - Monte Carlo chart: 60 of the 5,000 simulated wealth paths, the median and the 10th to 90th percentile, for any portfolio (selectable).
- **Recommendation:**
  - 12 sensitivities, one change at a time: career length, spending, side income, tax rate, inflation and pension.
  - A two-way table of the success rate: spending after the career against an earlier or later end of the career.
  - The new module `sensitivity.py` uses the notebook's functions with the same random draws, so the base case equals the plan table.
- **Caption:** explains that the sidebar tax rate applies to football income, that income after the career is taxed at 35%, and that investment returns are modelled before tax.

## Out of scope
Changes to the model in `core.py` and `planner.py`.

## Done when
- `uv run pytest` passes (30 tests, including `test_sensitivity.py` and `test_inputs.py`).
- Typing in the sidebar does not recalculate; the button does.
- An invalid amount ("three million") gives a clear message and keeps the last plan.
- All tabs render without exceptions at 1280 x 800 and 1440 x 900; no truncated labels.
