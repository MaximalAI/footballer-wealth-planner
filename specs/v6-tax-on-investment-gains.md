# v6: Tax on investment gains as an input, larger Monte Carlo chart

## Why
- The plan ignored taxes on investment returns, so it overstated how long the money lasts. The caption had to admit "no taxes on investment returns", which raised questions because the sidebar has a tax rate.
- The Monte Carlo chart was small next to its explanation and the median left the chart at the top.

## What
- **New input** "Tax rate on investment gains" (0 to 50%, default 25%, close to the German flat tax) in the sidebar, in the Excel download and in the plan:
  - `planner.after_tax(r, tax)`: every year the gain of each simulated path is taxed; a loss is carried forward and offsets later gains first (loss carry-forward, measured as a share of wealth). `tax = 0` returns the returns unchanged, so the notebook's results are reproduced exactly.
  - `planner.make_plan` applies it to every portfolio (also the status quo and T-bills) before the Monte Carlo, the sustainable spending and the levers.
  - `sensitivity.py` applies the same rule, and has two new levers: tax on gains 10 points higher, no tax on gains.
  - The backtest on the Strategy tab stays before taxes (performance measures are compared before tax, as in the course).
- **Caption** on the Recommendation tab: which tax applies to what.
- **Monte Carlo chart:** taller, aligned with the text box on the left; the median is always fully visible.

## Out of scope
Country-specific details (partial exemptions for equity funds, allowances, taxation only on sale).

## Done when
- `uv run pytest` passes (33 tests, including the tax on gains and the loss carry-forward).
- With the tax rate at 0% the app shows the same numbers as the notebook (92% for Strategy 15%, sustainable spending $319k); with 25% the success rate is lower (63%) and "No tax on investment gains" appears as the strongest lever.
