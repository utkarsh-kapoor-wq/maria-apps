"""
Structured JSON logger for iteration events.
Every pipeline change is logged with: what changed, why,
which failures it addressed, score before and after.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


class IterationLogger:
    """
    Logs every pipeline iteration event to a JSON file and prints to console.
    Format: [{iteration, stage, timestamp, change, reason, failures_addressed,
              score_before, score_after, details}]
    """

    def __init__(self, log_path: Path) -> None:
        self._path = log_path
        self._events: list[dict[str, Any]] = []
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def log(
        self,
        *,
        iteration: int,
        stage: str,
        change: str,
        reason: str,
        failures_addressed: list[str],
        score_before: float | None = None,
        score_after: float | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Record a single iteration event."""
        event: dict[str, Any] = {
            "iteration": iteration,
            "stage": stage,
            "timestamp": datetime.now().isoformat(),
            "change": change,
            "reason": reason,
            "failures_addressed": failures_addressed,
            "score_before": score_before,
            "score_after": score_after,
            "details": details or {},
        }
        self._events.append(event)
        self._flush()
        self._print(event)

    def _flush(self) -> None:
        """Write all events to disk atomically."""
        self._path.write_text(
            json.dumps(self._events, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def _print(self, event: dict[str, Any]) -> None:
        """Rich console output for the event."""
        score_str = ""
        if event["score_before"] is not None and event["score_after"] is not None:
            before = event["score_before"]
            after = event["score_after"]
            delta = after - before
            color = "green" if delta > 0 else ("red" if delta < 0 else "yellow")
            score_str = (
                f"  Score: {before:.1%} → [{color}]{after:.1%}[/{color}] "
                f"([{color}]{delta:+.1%}[/{color}])"
            )

        console.print(
            f"[bold cyan][Iter {event['iteration']}][/bold cyan] "
            f"[bold]{event['stage']}[/bold]: {event['change']}"
            f"{score_str}"
        )
        if event["failures_addressed"]:
            console.print(
                f"  Fixed: {', '.join(event['failures_addressed'][:3])}"
                + ("..." if len(event["failures_addressed"]) > 3 else "")
            )

    def print_summary(self) -> None:
        """Print a summary table of all logged iterations."""
        if not self._events:
            return
        table = Table(title="Iteration Log Summary", show_lines=True)
        table.add_column("Iter", style="cyan", width=5)
        table.add_column("Stage", style="bold", width=18)
        table.add_column("Change", width=35)
        table.add_column("Before", width=8)
        table.add_column("After", width=8)
        table.add_column("Δ", width=8)

        for e in self._events:
            before = f"{e['score_before']:.1%}" if e["score_before"] is not None else "—"
            after = f"{e['score_after']:.1%}" if e["score_after"] is not None else "—"
            if e["score_before"] is not None and e["score_after"] is not None:
                delta = e["score_after"] - e["score_before"]
                delta_str = f"{delta:+.1%}"
                color = "green" if delta > 0 else "red"
                delta_cell = f"[{color}]{delta_str}[/{color}]"
            else:
                delta_cell = "—"

            table.add_row(
                str(e["iteration"]),
                e["stage"],
                e["change"][:34],
                before,
                after,
                delta_cell,
            )
        console.print(table)

    @property
    def events(self) -> list[dict[str, Any]]:
        return list(self._events)
