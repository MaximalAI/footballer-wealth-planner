"""Excel export of the client plan (presentation only, no finance logic)."""
from io import BytesIO

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

RED, INK, IVORY, LINE = 'E60000', '1C1C1C', 'F4F3EE', 'E5E3DC'
HEAD_FILL = PatternFill('solid', fgColor=INK)
BEST_FILL = PatternFill('solid', fgColor='FBE5E5')
ZEBRA_FILL = PatternFill('solid', fgColor=IVORY)
THIN = Border(bottom=Side(style='thin', color=LINE))


def _title(ws, text, sub):
    ws['A1'] = text
    ws['A1'].font = Font(name='Arial', size=14, bold=True, color=INK)
    ws['A2'] = sub
    ws['A2'].font = Font(name='Arial', size=9, color='5A5D5C')
    ws.sheet_view.showGridLines = False


def _table(ws, df, start_row, formats, widths, highlight=None):
    """Write df with a styled header row; formats/widths are per column (index column first)."""
    cols = [df.index.name or ''] + list(df.columns)
    for j, c in enumerate(cols, start=1):
        cell = ws.cell(row=start_row, column=j, value=c)
        cell.font = Font(name='Arial', size=10, bold=True, color='FFFFFF')
        cell.fill = HEAD_FILL
        cell.alignment = Alignment(horizontal='left' if j == 1 else 'right', vertical='center', wrap_text=True)
    ws.row_dimensions[start_row].height = 32
    for i, (idx, row) in enumerate(df.iterrows(), start=1):
        r = start_row + i
        values = [idx] + list(row.values)
        for j, v in enumerate(values, start=1):
            cell = ws.cell(row=r, column=j, value=None if (isinstance(v, float) and pd.isna(v)) else v)
            cell.font = Font(name='Arial', size=10, bold=(highlight is not None and idx == highlight), color=INK)
            cell.border = THIN
            cell.alignment = Alignment(horizontal='left' if j == 1 else 'right', vertical='center')
            if j > 1 and formats[j - 1]:
                cell.number_format = formats[j - 1]
            if highlight is not None and idx == highlight:
                cell.fill = BEST_FILL
            elif i % 2 == 0:
                cell.fill = ZEBRA_FILL
    for j, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(j)].width = w
    return start_row + len(df) + 1


def plan_workbook(table, best, levers, client, labels):
    """Return the plan as .xlsx bytes: sheet 1 portfolios, sheet 2 levers, sheet 3 client inputs."""
    wb = Workbook()

    ws = wb.active
    ws.title = 'Plan'
    _title(ws, 'Footballer Wealth Planner: client plan', f"{client['name']}, age {client['age']}, {client['position'].lower()}. "
           'Monte Carlo with 5,000 scenarios, wealth in today\'s dollars. Recommended portfolio highlighted.')
    succ = [c for c in table.columns if c.startswith('Success')][0]
    sust = [c for c in table.columns if c.startswith('Sustainable')][0]
    out = pd.DataFrame({                                       # values rounded, not only formatted
        'Chance money lasts to 95': table[succ].round(3),
        'Median age money runs out': table['Median age money runs out (if it does)'].round(0),
        'Median wealth at career end ($m)': table['Median wealth at career end ($m, today)'].round(1),
        'Median wealth at 67 ($m)': table['Median wealth at 67 ($m, today)'].round(1),
        'Bad case (10%) wealth at 67 ($m)': table['Bad case (10%) wealth at 67 ($m, today)'].round(1),
        'Largest historical loss': table['Historical max drawdown'].round(3),
        'Sustainable spending after career ($ p.a.)': (table[sust] * 1e3).round(-3),
    })
    out.index = [labels.get(i, i) for i in out.index]
    out.index.name = 'Portfolio'
    out = out.sort_values('Chance money lasts to 95', ascending=False)
    _table(ws, out, 4, [None, '0%', '0', '#,##0.0', '#,##0.0', '#,##0.0', '0%', '$#,##0'],
           [30, 14, 14, 16, 14, 16, 14, 20], highlight=labels.get(best, best))
    ws.freeze_panes = 'B5'
    ws.page_setup.orientation = 'landscape'
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    ws2 = wb.create_sheet('Levers')
    _title(ws2, 'What changes the outcome', f"Change in the chance that the money lasts to 95 for {labels.get(best, best)}, in percentage points.")
    lev = pd.DataFrame({'Change in chance (pp)': (levers * 100).round(1)})
    lev.index.name = 'Change'
    _table(ws2, lev, 4, [None, '+0.0;-0.0;0.0'], [40, 20])

    ws3 = wb.create_sheet('Client inputs')
    _title(ws3, 'Client inputs', 'As entered in the app.')
    names = {'age': ('Age today', '0'), 'position': ('Position', None), 'contract_until_age': ('Contract runs until age', '0'),
             'salary': ('Gross salary ($ p.a.)', '$#,##0'), 'bonus_share': ('Bonus (% of salary)', '0%'),
             'endorsements': ('Sponsoring ($ p.a.)', '$#,##0'), 'tax_rate': ('Tax rate', '0%'), 'cost_share': ('Agent and advisor fees', '0%'),
             'wealth': ('Liquid wealth today ($)', '$#,##0'), 'equity_share_now': ('Share in equities today', '0%'),
             'capital_gains_tax': ('Tax rate on investment gains', '0%'),
             'spend_active': ('Spending while playing ($ p.a.)', '$#,##0'), 'spend_retired_share': ('Spending after the career (% of today)', '0%'),
             'side_income': ('Side income ($ p.a.)', '$#,##0'), 'side_income_until': ('Side income until age', '0'),
             'pension': ('Pension ($ p.a.)', '$#,##0'), 'pension_age': ('Pension from age', '0'), 'max_loss': ('Largest loss accepted', '0%')}
    r = 4
    for key, (label, fmt) in names.items():
        a = ws3.cell(row=r, column=1, value=label)
        b = ws3.cell(row=r, column=2, value=client.get(key, 0))
        a.font = b.font = Font(name='Arial', size=10, color=INK)
        a.border = b.border = THIN
        b.alignment = Alignment(horizontal='right')
        if fmt:
            b.number_format = fmt
        r += 1
    ws3.column_dimensions['A'].width = 38
    ws3.column_dimensions['B'].width = 18

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
