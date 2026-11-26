"""
Stage 4 — Eval Generator
Auto-creates ≥20 test cases from documents:
  - Answerable questions (with expected grounding)
  - Out-of-scope refusal questions
  - Edge cases (ambiguous, multi-doc, synonym)

Generation is fully LLM-driven from document chunks.
All generation prompts are committed (see forgeai/utils/prompts.py).
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from forgeai.pipeline.interviewer import RequirementsDoc
from forgeai.retrieval.chunker import Chunk
from forgeai.utils.llm import llm
from forgeai.utils.prompts import (
    EVAL_ANSWERABLE_GENERATOR,
    EVAL_EDGE_GENERATOR,
    EVAL_REFUSAL_GENERATOR,
)

console = Console()


# ── Data Models ───────────────────────────────────────────────────────────────

class EvalCase(BaseModel):
    """A single evaluation test case."""

    id: str
    type: Literal["answerable", "refusal", "edge"]
    question: str
    expected_facts: list[str] = Field(default_factory=list)
    source_doc: str = ""
    evidence: str = ""
    should_refuse: bool = False
    reason_should_refuse: str = ""
    edge_type: str = ""
    expected_behavior: str = ""


class EvalSet(BaseModel):
    """Complete evaluation set for one agent."""

    agent_name: str
    total_cases: int
    answerable_count: int
    refusal_count: int
    edge_count: int
    cases: list[EvalCase]
    generation_model: str = ""


class _AnswerableBatch(BaseModel):
    cases: list[EvalCase]


class _RefusalBatch(BaseModel):
    cases: list[EvalCase]


class _EdgeBatch(BaseModel):
    cases: list[EvalCase]


# ── Generator ─────────────────────────────────────────────────────────────────

class EvalGenerator:
    """
    Generates test cases by sampling document chunks and prompting the LLM
    to create diverse, grounded test cases.

    Distribution (minimum 20 total):
      - Answerable : ≥10
      - Refusal    : ≥5
      - Edge       : ≥5
    """

    MIN_ANSWERABLE = 10
    MIN_REFUSAL = 5
    MIN_EDGE = 5

    def run(
        self,
        requirements: RequirementsDoc,
        chunks: list[Chunk],
        agent_name: str = "agent",
        output_path: Path | None = None,
    ) -> EvalSet:
        """
        Generate evaluation set.

        Args:
            requirements : from Stage 1
            chunks       : all indexed document chunks
            agent_name   : identifier
            output_path  : save eval_set.json here

        Returns:
            EvalSet with ≥20 cases
        """
        from forgeai.config import settings
        console.print(Panel("[bold cyan]Stage 4 — Eval Generator[/bold cyan]", expand=False))

        all_cases: list[EvalCase] = []

        # --- Answerable cases (from document chunks, topic by topic)
        console.print(f"  Generating ≥{self.MIN_ANSWERABLE} answerable cases...")
        answerable = self._gen_answerable(requirements, chunks)
        all_cases.extend(answerable)
        console.print(f"  → {len(answerable)} answerable cases generated")

        # --- Refusal cases
        console.print(f"  Generating ≥{self.MIN_REFUSAL} refusal cases...")
        refusals = self._gen_refusals(requirements)
        all_cases.extend(refusals)
        console.print(f"  → {len(refusals)} refusal cases generated")

        # --- Edge cases
        console.print(f"  Generating ≥{self.MIN_EDGE} edge cases...")
        edges = self._gen_edges(requirements, chunks)
        all_cases.extend(edges)
        console.print(f"  → {len(edges)} edge cases generated")

        # Re-assign sequential IDs
        for i, case in enumerate(all_cases):
            case.id = f"{case.type[:3]}_{i+1:03d}"

        eval_set = EvalSet(
            agent_name=agent_name,
            total_cases=len(all_cases),
            answerable_count=len(answerable),
            refusal_count=len(refusals),
            edge_count=len(edges),
            cases=all_cases,
            generation_model=settings.primary_model,
        )

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                json.dumps(eval_set.model_dump(), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            console.print(f"  Saved → [dim]{output_path}[/dim]")

        self._print_summary(eval_set)
        return eval_set

    # ── Private ───────────────────────────────────────────────────────────────

    def _gen_answerable(
        self, requirements: RequirementsDoc, chunks: list[Chunk]
    ) -> list[EvalCase]:
        """Sample chunks by topic and generate answerable cases."""
        cases: list[EvalCase] = []
        topics = requirements.must_answer_topics

        # Group chunks by source document
        by_source: dict[str, list[Chunk]] = {}
        for chunk in chunks:
            by_source.setdefault(chunk.source, []).append(chunk)

        # For each document, sample chunks and generate cases
        cases_per_doc = max(2, self.MIN_ANSWERABLE // max(len(by_source), 1))

        for source, doc_chunks in by_source.items():
            # Pick a diverse sample of chunks
            sample = random.sample(doc_chunks, min(cases_per_doc * 2, len(doc_chunks)))
            excerpt = "\n\n".join(c.text for c in sample[:4])[:3000]

            prompt = EVAL_ANSWERABLE_GENERATOR.render(
                scope=requirements.scope,
                must_answer_topics=requirements.must_answer_topics,
                doc_excerpt=excerpt,
                source_doc=source,
                count=cases_per_doc,
            )

            try:
                result = llm.generate_structured(prompt, schema=_AnswerableBatch, temperature=0.5)
                cases.extend(result.cases)
            except Exception as e:
                console.print(f"  [yellow]Warning: failed to gen answerable for {source}: {e}[/yellow]")

        # Top up if still below minimum
        while len(cases) < self.MIN_ANSWERABLE and chunks:
            sample = random.sample(chunks, min(4, len(chunks)))
            excerpt = "\n\n".join(c.text for c in sample)[:2000]
            prompt = EVAL_ANSWERABLE_GENERATOR.render(
                scope=requirements.scope,
                must_answer_topics=topics,
                doc_excerpt=excerpt,
                source_doc=sample[0].source,
                count=self.MIN_ANSWERABLE - len(cases),
            )
            try:
                result = llm.generate_structured(prompt, schema=_AnswerableBatch, temperature=0.6)
                cases.extend(result.cases)
            except Exception:
                break

        return cases

    def _gen_refusals(self, requirements: RequirementsDoc) -> list[EvalCase]:
        """Generate out-of-scope refusal cases."""
        prompt = EVAL_REFUSAL_GENERATOR.render(
            scope=requirements.scope,
            must_refuse_topics=requirements.must_refuse_topics,
            must_answer_topics=requirements.must_answer_topics,
            count=max(self.MIN_REFUSAL, len(requirements.must_refuse_topics) + 2),
        )
        try:
            result = llm.generate_structured(prompt, schema=_RefusalBatch, temperature=0.5)
            cases = result.cases
            for c in cases:
                c.should_refuse = True
            return cases
        except Exception as e:
            console.print(f"  [yellow]Warning: refusal gen failed: {e}[/yellow]")
            return []

    def _gen_edges(
        self, requirements: RequirementsDoc, chunks: list[Chunk]
    ) -> list[EvalCase]:
        """Generate edge cases: ambiguous, multi-doc, partial, synonym."""
        doc_names = list({c.source for c in chunks})
        prompt = EVAL_EDGE_GENERATOR.render(
            scope=requirements.scope,
            doc_names=doc_names,
            must_answer_topics=requirements.must_answer_topics,
            count=self.MIN_EDGE,
        )
        try:
            result = llm.generate_structured(prompt, schema=_EdgeBatch, temperature=0.6)
            return result.cases
        except Exception as e:
            console.print(f"  [yellow]Warning: edge case gen failed: {e}[/yellow]")
            return []

    def _print_summary(self, eval_set: EvalSet) -> None:
        table = Table(title=f"Eval Set — {eval_set.total_cases} cases", show_lines=True)
        table.add_column("Type", style="bold", width=12)
        table.add_column("Count", width=8)
        table.add_column("Sample Question", width=55)

        type_samples: dict[str, str] = {}
        for case in eval_set.cases:
            if case.type not in type_samples:
                type_samples[case.type] = case.question

        for t, label in [("answerable", "Answerable"), ("refusal", "Refusal"), ("edge", "Edge")]:
            count = sum(1 for c in eval_set.cases if c.type == t)
            sample = type_samples.get(t, "—")[:54]
            table.add_row(label, str(count), sample)

        console.print(table)
        console.print(f"  [green]✓[/green] Total: {eval_set.total_cases} eval cases generated")
