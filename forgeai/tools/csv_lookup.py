"""
Tool: CSV Lookup
Search a CSV file by column value. Used by agents that need to look up
structured tabular data (e.g. procurement catalogues, price lists).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


def csv_lookup(
    csv_path: str,
    search_column: str,
    search_value: str,
    return_columns: list[str] | None = None,
    max_results: int = 10,
) -> list[dict[str, Any]]:
    """
    Search a CSV for rows where `search_column` contains `search_value`.

    Args:
        csv_path      : absolute or relative path to the CSV file
        search_column : column name to search in
        search_value  : value to search for (case-insensitive substring match)
        return_columns: columns to include in results (None = all)
        max_results   : maximum number of rows to return

    Returns:
        List of matching rows as dicts.

    Raises:
        FileNotFoundError: if CSV file does not exist
        KeyError: if search_column does not exist in the CSV
    """
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV not found: {csv_path}")

    df = pd.read_csv(path)

    if search_column not in df.columns:
        available = ", ".join(df.columns)
        raise KeyError(
            f"Column '{search_column}' not found. Available: {available}"
        )

    # Case-insensitive substring match
    mask = df[search_column].astype(str).str.lower().str.contains(
        search_value.lower(), regex=False, na=False
    )
    matches = df[mask].head(max_results)

    if return_columns:
        valid_cols = [c for c in return_columns if c in df.columns]
        matches = matches[valid_cols]

    return matches.to_dict(orient="records")


TOOL_SPEC = {
    "name": "csv_lookup",
    "description": (
        "Search tabular data in a CSV file. Use when the agent needs to look up "
        "structured records like product catalogues, price lists, or inventory data."
    ),
    "when_to_use": (
        "Brief mentions: catalogue, inventory, price, part number, SKU, lookup, "
        "table, spreadsheet, records, database."
    ),
    "parameters": {
        "csv_path": "Path to the CSV file",
        "search_column": "Column name to search",
        "search_value": "Value to search for",
        "return_columns": "Optional list of columns to return",
        "max_results": "Max rows to return (default 10)",
    },
    "invoke": csv_lookup,
}
