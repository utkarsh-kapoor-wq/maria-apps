"""
Tool: Current Date
Returns the current date and time. Attached when brief mentions
time-sensitive queries: "today", "current", "deadline", "how many days".
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def get_current_date(timezone_name: str = "UTC") -> dict[str, Any]:
    """
    Return current date and time information.

    Args:
        timezone_name: Timezone label for display (default UTC)

    Returns:
        dict with date, time, day_of_week, iso8601, unix_timestamp
    """
    now = datetime.now(tz=timezone.utc)
    return {
        "date": now.strftime("%Y-%m-%d"),
        "time_utc": now.strftime("%H:%M:%S"),
        "day_of_week": now.strftime("%A"),
        "month": now.strftime("%B"),
        "year": now.year,
        "iso8601": now.isoformat(),
        "unix_timestamp": int(now.timestamp()),
        "note": f"All times are in UTC. Local timezone: {timezone_name}",
    }


TOOL_SPEC = {
    "name": "current_date",
    "description": "Get the current date and time. Useful for deadline calculations or date-relative queries.",
    "when_to_use": (
        "Brief mentions: today, current date, deadline, how many days, expiry, "
        "schedule, time-sensitive, when."
    ),
    "parameters": {
        "timezone_name": "Optional timezone label for display purposes"
    },
    "invoke": get_current_date,
}
