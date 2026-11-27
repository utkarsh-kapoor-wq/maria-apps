import pytest
from forgeai.tools.calculator import calculate
from forgeai.tools.current_date import get_current_date
from forgeai.tools.csv_lookup import csv_lookup
from forgeai.tools.registry import list_tools, select_tools

def test_calculator_basic():
    res = calculate("2 + 2 * 10")
    assert res["result"] == 22.0

def test_calculator_percentage():
    res = calculate("15% of 200")
    assert res["result"] == 30.0

def test_calculator_functions():
    res = calculate("sqrt(144) + abs(-10)")
    assert res["result"] == 22.0

def test_current_date():
    res = get_current_date()
    assert "date" in res
    assert "year" in res
    assert res["year"] >= 2024

def test_tool_registry():
    tools = list_tools()
    tool_names = [t["name"] for t in tools]
    assert "csv_lookup" in tool_names
    assert "calculator" in tool_names
    assert "weather" in tool_names
    assert "current_date" in tool_names
