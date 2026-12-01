# v7: Tax only on sale, input fixes, honest recommendation text, deployment

## Why
- v6 taxed every year's gain as if all assets were sold each year. A private investor pays tax only when selling, and only on the gain in what is sold.
- Inputs allowed cases that make no sense for our product: a contract that ended before today's age (the player is already retired; the planner is for active players) and side income that stops before the career ends.
- Review of the plan logic (team and a second AI review) found four bugs in the plan output:
  1. Sustainable spending searched from 20% of the planned level, so a plan that fails even with no spending showed 20% of the plan instead of 0.
  2. The search stopped at 3 times the planned level, so wealthy clients were capped.
  3. If every portfolio had the same success rate, the tie-break (wealth at 67) picked the first portfolio in the table.
  4. The Recommendation tab text was fixed: "not funded" even when the status quo lasts in 100% of scenarios, and no word that the recommendation can still fail.
- The app has to be reachable by the graders: deployed on Streamlit Community Cloud with the link in the README.

## What
- **Tax on sale** (`planner.simulate`, same in the notebook): cost basis per path; savings buy at value, a shortfall sells; tax = rate x (gain share x amount sold), after realised losses carried forward; the sale is grossed up so the spending is covered after tax; ruin if selling everything after tax cannot cover the year. Today's wealth starts without unrealised gains. Trades inside the strategy count as tax-free (held in a fund). `planner.after_tax` is removed; `sensitivity.py` uses the same simulation.
- **Sustainable spending** starts at 0 (returns 0 if even no spending fails) and doubles the upper end until it no longer works.
- **Recommendation tie-break**: success rate, then sustainable spending, then the age the money runs out (later is better).
- **Recommendation tab**: status quo box says "funded" or "not funded" from the result; if the recommendation is below 90%, a sentence gives the success at the planned spending and the safe spending level; a warning if no portfolio can fund the plan.
- **Inputs**: a contract that ends before today's age shows "This planner is for active players ..."; the slider "Side income until age" runs from the end of the current contract to 95.
- **Deployment**: Streamlit Community Cloud reads `requirements.txt` (Python 3.12 chosen in the deploy settings); README with the app link.

## Out of scope
- Tax on trades inside the strategy (direct account), dividends and interest taxed every year, allowances and partial exemptions.
- Changing the recommendation rule. Note for the group: Strategy 15% has a historical max drawdown of 19.95% on month-end values and about 22% on daily values; Strategy 12% stays below 20% on both (17.3% and about 19%).

## Done when
- `uv run pytest` passes (new tests: no tax while held, tax only on the gain in what is sold, realised losses carried forward, tax can cause ruin, sustainable spending is 0 when the money runs out while playing and is not capped for wealthy clients, retired player message).
- Default client: Strategy 15% recommended, 84% success, sustainable spending about $273k; notebook and app show the same numbers.
- Spending of $1.6m while playing: sustainable spending $0 and the warning; wealth of $30m: sustainable spending above $900k and "Status quo: the plan is funded".
- The app runs on Streamlit Community Cloud and the README links to it.
