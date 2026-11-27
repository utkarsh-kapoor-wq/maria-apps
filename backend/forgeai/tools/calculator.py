"""
Tool: Calculator
Safe arithmetic evaluation without using eval().
Supports basic math expressions, unit conversions, and percentages.
"""

from __future__ import annotations

import ast
import math
import operator
from typing import Any


# Whitelist of safe operations
_SAFE_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

_SAFE_FUNCTIONS = {
    "abs": abs,
    "round": round,
    "sqrt": math.sqrt,
    "ceil": math.ceil,
    "floor": math.floor,
    "log": math.log,
    "log10": math.log10,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "pi": math.pi,
    "e": math.e,
}


def _safe_eval(node: ast.AST) -> float:
    """Recursively evaluate an AST node using whitelisted operations only."""
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return float(node.value)
        raise ValueError(f"Unsupported constant type: {type(node.value)}")

    elif isinstance(node, ast.Name):
        if node.id in _SAFE_FUNCTIONS:
            val = _SAFE_FUNCTIONS[node.id]
            if isinstance(val, float):
                return val
            raise ValueError(f"Cannot use function {node.id} as a value")
        raise ValueError(f"Unknown variable: {node.id}")

    elif isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise ValueError("Only simple function calls allowed")
        func_name = node.func.id
        if func_name not in _SAFE_FUNCTIONS:
            raise ValueError(f"Function not allowed: {func_name}")
        func = _SAFE_FUNCTIONS[func_name]
        args = [_safe_eval(a) for a in node.args]
        return func(*args)  # type: ignore[return-value]

    elif isinstance(node, ast.BinOp):
        op_type = type(node.op)
        if op_type not in _SAFE_OPERATORS:
            raise ValueError(f"Operation not allowed: {op_type}")
        left = _safe_eval(node.left)
        right = _safe_eval(node.right)
        return _SAFE_OPERATORS[op_type](left, right)

    elif isinstance(node, ast.UnaryOp):
        op_type = type(node.op)
        if op_type not in _SAFE_OPERATORS:
            raise ValueError(f"Unary op not allowed: {op_type}")
        operand = _safe_eval(node.operand)
        return _SAFE_OPERATORS[op_type](operand)

    raise ValueError(f"Unsupported node type: {type(node)}")


def calculate(expression: str) -> dict[str, Any]:
    """
    Safely evaluate a math expression string.

    Args:
        expression: A math expression like "2 * (3 + 4)", "sqrt(144)", "15% of 200"

    Returns:
        {"result": float, "expression": str, "formatted": str}

    Example:
        calculate("15% of 200")  → {"result": 30.0, ...}
        calculate("sqrt(144)")   → {"result": 12.0, ...}
    """
    # Handle "X% of Y" syntax
    expression = expression.strip()
    if "% of" in expression.lower():
        parts = expression.lower().replace("% of", "* 0.01 *").split("* 0.01 *")
        if len(parts) == 2:
            expression = f"{parts[0].strip()} * 0.01 * {parts[1].strip()}"

    try:
        tree = ast.parse(expression, mode="eval")
        result = _safe_eval(tree.body)
        formatted = (
            f"{result:,.2f}" if result != int(result) else f"{int(result):,}"
        )
        return {
            "result": result,
            "expression": expression,
            "formatted": formatted,
        }
    except (ValueError, ZeroDivisionError, OverflowError) as exc:
        return {
            "result": None,
            "expression": expression,
            "error": str(exc),
        }


TOOL_SPEC = {
    "name": "calculator",
    "description": (
        "Safely evaluate mathematical expressions. Use when the agent needs to "
        "compute numbers, percentages, totals, or any arithmetic."
    ),
    "when_to_use": (
        "Brief mentions: calculate, compute, total, sum, percentage, cost, price, "
        "quantity, arithmetic, math, formula."
    ),
    "parameters": {
        "expression": "Math expression string, e.g. '15% of 200' or '(3.5 * 40) + 12'"
    },
    "invoke": calculate,
}
