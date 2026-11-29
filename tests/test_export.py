"""Tests for export.py (Excel download)."""
from io import BytesIO

import numpy as np
import pandas as pd
from openpyxl import load_workbook

import export as X
import planner as P

COLS = ['Success: money lasts to 95', 'Median age money runs out (if it does)', 'Median wealth at career end ($m, today)',
        'Median wealth at 67 ($m, today)', 'Bad case (10%) wealth at 67 ($m, today)', 'Historical max drawdown',
        'Sustainable spending after career ($k p.a., today)']


def sample():
    table = pd.DataFrame([[0.92481, 73.0, 7.6433, 25.7162, 5.8955, 0.19951, 319.228],
                          [0.0, 58.0, 6.2309, 0.0, 0.0, 0.05091, 114.676]],
                         index=['Strategy 15%', 'Status quo (10% equities)'], columns=COLS)
    levers = pd.Series({'Play one more season': 0.0166, 'Career ends 2 years earlier (injury)': -0.0824})
    return table, levers


def test_workbook_has_three_sheets_with_rounded_values():
    table, levers = sample()
    data = X.plan_workbook(table, 'Strategy 15%', levers, dict(P.CLIENT), {'Strategy 15%': 'Strategy, vol target 15%'})
    wb = load_workbook(BytesIO(data))
    assert wb.sheetnames == ['Plan', 'Levers', 'Client inputs']
    ws = wb['Plan']
    rows = {r[0]: r for r in ws.iter_rows(min_row=5, values_only=True) if r[0]}
    best = rows['Strategy, vol target 15%']
    assert best[1] == 0.925 and best[3] == 7.6 and best[7] == 319_000
    assert ws.cell(row=5, column=8).number_format == '$#,##0'          # thousands separators
    assert ws.cell(row=5, column=1).font.bold                         # recommended row first and bold
    assert wb['Levers'].cell(row=5, column=2).value in (-8.2, 1.7)
