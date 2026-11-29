# v2: Serious style, Nova logo, own repository

## Why
v1 looked like a demo: bright colours, some labels overlapped, KPI boxes had different heights. For a prospectus aimed at wealthy clients the app should look like a private bank's tool. The app also needs its own repository so it can be deployed on Streamlit Community Cloud and shown to the graders.

## What
- Colours inspired by the UBS Wealth Management web guidelines (red #E60000, black, bronze, warm greys, ivory background); serif headings. Disclaimer: student project, not affiliated with UBS.
- Nova SBE logo in the sidebar (`st.logo`) and as page icon. The logo path is resolved relative to `app.py`, so the app also starts from another working directory (Streamlit Cloud).
- No overlapping labels: shorter labels, values inside bars, no truncated titles.
- All KPI boxes have the same height (fixed height; every box in a row has a one-line note).
- Repository structure as in our programming project: flat modules, `docs/`, `specs/`, `tests/`, `pyproject.toml` + `uv.lock`, `AGENTS.md`, `CLAUDE.md`.

## Out of scope
Changes to the model or the numbers.

## Done when
- `uv run pytest` passes (16 tests).
- `uv run streamlit run app.py` renders all five tabs without exceptions; all KPI boxes measure the same height.
