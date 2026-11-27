"""
Stage 2 — Groundability Guard
Checks whether the documents can support all must-answer topics.
Flags and blocks generation if critical topics are unsupported.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from forgeai.pipeline.interviewer import RequirementsDoc
from forgeai.retrieval.chunker import Chunk, Chunker
from forgeai.retrieval.retriever import Retriever
from forgeai.utils.llm import llm
from forgeai.utils.prompts import GROUNDABILITY_CHECK

console = Console()

GROUNDABILITY_THRESHOLD = 0.5  # min confidence to consider a topic grounded


class TopicGroundability(BaseModel):
    """Groundability result for one topic."""

    topic: str
    grounded: bool
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: str
    gap: str = ""


class GroundabilityReport(BaseModel):
    """Full groundability assessment for all topics."""

    all_grounded: bool
    topics: list[TopicGroundability]
    ungrounded_topics: list[str]
    warning: str = ""


class GroundabilityError(Exception):
    """Raised when critical topics cannot be grounded in the documents."""
    pass


class GroundabilityGuard:
    """
    For each must-answer topic in the requirements doc, retrieves top-k
    chunks and asks the LLM to judge whether the evidence supports that topic.

    If any CRITICAL topic (all must-answer topics) is ungrounded,
    raises GroundabilityError — the factory must not proceed.
    """

    def __init__(self, retriever: Retriever) -> None:
        self._retriever = retriever

    def run(
        self,
        requirements: RequirementsDoc,
        output_path: Path | None = None,
        strict: bool = True,
    ) -> GroundabilityReport:
        """
        Run groundability check for all must-answer topics.

        Args:
            requirements : from Stage 1
            output_path  : save groundability.yaml here
            strict       : if True, raise GroundabilityError on failure

        Returns:
            GroundabilityReport

        Raises:
            GroundabilityError: if strict=True and any topic is ungrounded
        """
        console.print(Panel("[bold cyan]Stage 2 — Groundability Guard[/bold cyan]", expand=False))

        topics = requirements.must_answer_topics
        results: list[TopicGroundability] = []

        for topic in topics:
            console.print(f"  Checking: [dim]{topic}[/dim]")
            chunks = self._retriever.query(topic, k=5)
            result = self._check_topic(topic, chunks)
            results.append(result)
            icon = "[green]✓[/green]" if result.grounded else "[red]✗[/red]"
            console.print(
                f"  {icon} [{result.confidence:.0%}] {topic}"
                + (f" — GAP: {result.gap[:60]}" if not result.grounded else "")
            )

        ungrounded = [r.topic for r in results if not r.grounded]
        all_grounded = len(ungrounded) == 0

        warning = ""
        if ungrounded:
            warning = (
                f"The following topics cannot be supported by the provided documents: "
                f"{', '.join(ungrounded)}. "
                f"The agent WILL hallucinate if asked about these topics."
            )

        report = GroundabilityReport(
            all_grounded=all_grounded,
            topics=results,
            ungrounded_topics=ungrounded,
            warning=warning,
        )

        # Print summary table
        self._print_table(results)

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                yaml.dump(report.model_dump(), allow_unicode=True, sort_keys=False),
                encoding="utf-8",
            )
            console.print(f"  Saved → [dim]{output_path}[/dim]")

        if strict and not all_grounded:
            raise GroundabilityError(
                f"\n[GROUNDABILITY FAILURE]\n{warning}\n\n"
                f"Options:\n"
                f"  1. Add documents that cover the missing topics\n"
                f"  2. Remove these topics from must_answer_topics in the brief\n"
                f"  3. Run with --no-strict-ground to proceed anyway (not recommended)\n"
            )

        if all_grounded:
            console.print("  [green]✓[/green] All topics are grounded in documents")
        else:
            console.print(
                f"  [yellow]⚠[/yellow] {len(ungrounded)} topic(s) ungrounded — proceeding with warning"
            )

        return report

    # ── Private ───────────────────────────────────────────────────────────────

    def _check_topic(self, topic: str, chunks: list[Chunk]) -> TopicGroundability:
        """Ask the judge LLM whether the chunks support this topic."""
        if not chunks:
            return TopicGroundability(
                topic=topic,
                grounded=False,
                confidence=0.0,
                evidence="No relevant chunks retrieved from documents.",
                gap=f"No document content found for topic: {topic}",
            )

        prompt = GROUNDABILITY_CHECK.render(topic=topic, chunks=chunks)
        result = llm.judge(prompt, schema=TopicGroundability)

        # Override if confidence below threshold
        if result.confidence < GROUNDABILITY_THRESHOLD:
            result.grounded = False

        return result

    def _print_table(self, results: list[TopicGroundability]) -> None:
        table = Table(title="Groundability Check", show_lines=True)
        table.add_column("Topic", style="bold", width=35)
        table.add_column("Grounded", width=10)
        table.add_column("Confidence", width=12)
        table.add_column("Evidence", width=40)

        for r in results:
            grounded_str = "[green]YES[/green]" if r.grounded else "[red]NO[/red]"
            conf_color = "green" if r.confidence > 0.7 else ("yellow" if r.confidence > 0.4 else "red")
            table.add_row(
                r.topic[:34],
                grounded_str,
                f"[{conf_color}]{r.confidence:.0%}[/{conf_color}]",
                (r.evidence or r.gap)[:39],
            )

        console.print(table)
