"""Tests for the input checks of the sidebar form (app.py functions copied via import of the module's logic)."""
import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / 'app.py'


def load_checks():
    """Import only parse_amount, check_inputs and their constants from app.py (without running the Streamlit page)."""
    tree = ast.parse(SRC.read_text())
    keep = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name in ('parse_amount', 'check_inputs'))
            or (isinstance(n, ast.Assign) and any(getattr(t, 'id', '') in ('DEFAULTS', 'AMOUNTS', 'POSITIONS') for t in n.targets))]
    ns = {}
    exec(compile(ast.Module(body=keep, type_ignores=[]), str(SRC), 'exec'), ns)
    return ns


def test_defaults_are_valid():
    ns = load_checks()
    problems, client = ns['check_inputs'](ns['DEFAULTS'])
    assert problems == [] and client['salary'] == 2_000_000 and client['tax_rate'] == 0.45
    assert client['capital_gains_tax'] == 0.25


def test_amounts_accept_separators_and_reject_text():
    ns = load_checks()
    assert ns['parse_amount']('$2,500,000') == 2_500_000 and ns['parse_amount']('2 500 000') == 2_500_000
    assert ns['parse_amount']('two million') is None


def test_clear_messages_for_values_outside_the_range():
    ns = load_checks()
    v = dict(ns['DEFAULTS'], salary='-5', wealth='abc', contract=33, age=29, side_until=32, name=' ')
    problems, client = ns['check_inputs'](v)
    assert client is None
    text = ' '.join(problems)
    for part in ['Gross salary', 'Liquid wealth today', 'Side income', 'name']:
        assert part in text


def test_a_contract_that_ended_before_today_means_the_player_is_retired():
    ns = load_checks()
    problems, client = ns['check_inputs'](dict(ns['DEFAULTS'], age=25, contract=24))
    assert client is None and 'active players' in problems[0]
    assert ns['check_inputs'](dict(ns['DEFAULTS'], age=25, contract=25))[0] == []      # contract ends this year: still active
