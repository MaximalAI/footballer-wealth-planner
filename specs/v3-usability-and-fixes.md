# v3: Usability fixes from the team review

Source: Maxi's review list "Folgende Änderungen/Bugs müssen behoben werden für v3" (29 Nov 2026).

## Why
v2 worked, but the review found layout bugs (overlapping texts, truncated titles, misaligned inputs, a spinner on top of the text, a button squeezed against a box), charts that were hard to read, and wording that was not neutral. The app is shown to graders, so it must be easy to use without explanation.

## What
- **Text:** no middle dots as separators anywhere; gender-neutral wording ("the client"); the sentence "Not investment advice: a university project." removed.
- **Footer:** only "Nova SBE project, 2270 Financial Modeling, Group W" and the six team members with their student numbers; no reference to other brands.
- **Logo:** the transparent Nova SBE logo (`assets/nova_logo.png`), favicon from its "O" mark.
- **Loading:** a window on top of the page (dimmed background) that lists the steps; on the first start and when inputs change.
- **Layout:** title bar and tabs stay fixed at the top when scrolling; more space at the bottom of the page; KPI boxes reserve two lines for the label so values line up; chart titles are headings that wrap instead of ending in "...".
- **Inputs:** dollar amounts with thousands separators (typing 2000000 shows 2,000,000); percentages as sliders; every field full width, so nothing shifts.
- **Numbers:** thousands separators everywhere (1,000), English format (decision 29 Nov: 1,000 and 0.66).
- **Charts:**
  - market value and salary in % of the peak;
  - the backtest as an interactive single case: the client's wealth invested in a chosen year, net of costs, in dollars, with a hover read-out of all three portfolios, crisis periods shaded and a thick strategy line;
  - the performance table as a compact table without horizontal scrolling;
  - spending bars in quiet greys with only the recommendation in red;
  - the wealth fan replaced by "chance that money is still left, by age" (status quo vs. recommendation);
  - the levers chart aligned with the text and with room for its labels.
- **Download:** the plan as a formatted Excel file (three sheets, rounded values, recommended row highlighted) instead of a CSV.
- **Explanation:** the career chart says why the chance of still playing falls slightly before the contract ends (1% career-ending injury risk per year).

## Out of scope
Changes to the model, the assumptions or the numbers (core.py and planner.py unchanged).

## Done when
- `uv run pytest` passes (17 tests, including the Excel export).
- All five tabs render without exceptions at 1440 x 900 and 1280 x 800; every KPI box has the same height; no overlapping or truncated text.
- Changing the salary to 2500000 shows 2,500,000 and the loading window "Updating the plan".
