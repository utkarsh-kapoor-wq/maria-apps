"""
Tool registry — central catalogue of all available tools.
The factory selects only what a brief actually needs.
An HR agent with a weather tool is a factory defect.
"""

from __future__ import annotations

import json
from typing import Any, Callable

from forgeai.tools.csv_lookup import TOOL_SPEC as CSV_SPEC
from forgeai.tools.calculator import TOOL_SPEC as CALC_SPEC
from forgeai.tools.http_api import TOOL_SPEC as WEATHER_SPEC
from forgeai.tools.current_date import TOOL_SPEC as DATE_SPEC
from forgeai.utils.llm import llm


# ── Registry ─────────────────────────────────────────────────────────────────

REGISTRY: dict[str, dict[str, Any]] = {
    spec["name"]: spec
    for spec in [CSV_SPEC, CALC_SPEC, WEATHER_SPEC, DATE_SPEC]
}


def list_tools() -> list[dict[str, str]]:
    """Return tool names, descriptions, and selection hints."""
    return [
        {
            "name": tool["name"],
            "description": tool["description"],
            "when_to_use": tool["when_to_use"],
        }
        for tool in REGISTRY.values()
    ]


def select_tools(requirements_scope: str, tools_hinted: list[str]) -> list[str]:
    """
    LLM-based tool selection from registry.
    Uses a conservative prompt — attaches tools only when explicitly needed.

    Args:
        requirements_scope: the agent's scope string
        tools_hinted: list of tools mentioned in requirements doc

    Returns:
        List of tool names to attach (subset of REGISTRY keys)
    """
    tool_catalogue = json.dumps(list_tools(), indent=2)

    prompt = f"""
You are a strict AI systems architect selecting tools for an AI agent.

Agent scope: {requirements_scope}
Suggested tools from requirements: {tools_hinted}

Available tools:
{tool_catalogue}

Select ONLY the tools the agent genuinely needs based on the scope.
Rules:
- An HR policy agent should NEVER have the weather tool
- A procurement agent should NEVER have the weather tool unless weather is in scope
- Only attach csv_lookup if the agent needs to query tabular data files
- Only attach calculator if the agent needs arithmetic
- Only attach current_date if the agent needs date/time awareness
- If in doubt, DO NOT attach the tool

Return JSON:
{{
  "selected_tools": ["tool_name_1", "tool_name_2"],
  "reasoning": {{
    "tool_name_1": "why this tool is needed",
    "tool_name_2": "why this tool is needed"
  }}
}}
""".strip()

    from pydantic import BaseModel

    class ToolSelection(BaseModel):
        selected_tools: list[str]
        reasoning: dict[str, str]

    result = llm.generate_structured(prompt, schema=ToolSelection, temperature=0.1)

    # Validate — only return tools actually in registry
    valid = [t for t in result.selected_tools if t in REGISTRY]
    return valid


def invoke_tool(tool_name: str, **kwargs: Any) -> Any:
    """
    Invoke a tool by name with keyword arguments.

    Raises:
        KeyError: if tool not in registry
        Exception: propagated from tool implementation
    """
    if tool_name not in REGISTRY:
        raise KeyError(f"Tool '{tool_name}' not found. Available: {list(REGISTRY.keys())}")
    return REGISTRY[tool_name]["invoke"](**kwargs)


def get_tool_descriptions(tool_names: list[str]) -> str:
    """Format tool descriptions for injection into a system prompt."""
    if not tool_names:
        return "No external tools available."
    lines = []
    for name in tool_names:
        if name in REGISTRY:
            spec = REGISTRY[name]
            lines.append(f"- **{name}**: {spec['description']}")
    return "\n".join(lines)
