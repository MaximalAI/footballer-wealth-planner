# v1: Dashboard for the client plan

Source of truth: assignment PDF (optional app, +2 marks) and `GroupW_Notebook_v2.ipynb`.

## Why
The assignment rewards an app in which the user changes a meaningful assumption and sees performance and the benchmark comparison, with calculations consistent with the notebook. Our "so what" is a footballer client, so the meaningful assumptions are his career, income, spending and loss tolerance.

## What
- Sidebar intake form with every field of `CLIENT` (age, position, contract, salary, bonus, endorsements, tax, costs, wealth, equity share, spending, side income, pension, maximum loss).
- KPI row: median career end, status quo success, recommended portfolio, its success, sustainable spending.
- Tabs: **Career** (survival curve, market value by age), **Status quo** (income vs. spending), **Strategy** (growth of $1 vs. benchmarks, performance table, drawdowns), **Financial plan** (success vs. risk, wealth fan), **Recommendation** (text, sustainable spending, levers).
- `core.py` and `planner.py` are verbatim copies of the notebook functions.

## Out of scope
User accounts, saving clients, other asset classes, deployment.

## Done when
- With the default client the app shows the same headline numbers as the notebook (same seed and number of paths).
- Changing any sidebar input recomputes the plan without errors.
