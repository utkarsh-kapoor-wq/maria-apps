"""
Stage 1 — Intake Interviewer
Reads the brief, inspects documents, asks ≤5 clarifying questions,
and produces a structured RequirementsDoc.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt as RichPrompt

from forgeai.utils.llm import llm
from forgeai.utils.prompts import INTERVIEWER_QUESTIONS, INTERVIEWER_REQUIREMENTS

console = Console()


class RequirementsDoc(BaseModel):
    """Structured output of the intake interview."""

    scope: str = Field(description="One clear sentence: what the agent does")
    audience: str = Field(description="Who uses this agent and their technical level")
    tone: str = Field(description="formal|casual|technical|friendly")
    language: str = Field(default="English", description="Primary language(s)")
    must_answer_topics: list[str] = Field(
        description="Topics the agent MUST be able to answer"
    )
    must_refuse_topics: list[str] = Field(
        description="Topics the agent must refuse to answer"
    )
    edge_cases: list[str] = Field(
        default_factory=list, description="Edge cases the agent should handle"
    )
    tools_needed: list[str] = Field(
        default_factory=list, description="Tools from registry this agent needs"
    )
    doc_summary: list[str] = Field(
        description="Brief summary of each provided document"
    )


class _Questions(BaseModel):
    questions: list[str]


class Interviewer:
    """
    Runs the intake interview pipeline:
    1. Scan document folder
    2. Generate ≤5 clarifying questions
    3. Collect answers (or use defaults if --yes flag is set)
    4. Produce RequirementsDoc

    Args:
        auto_yes: skip interactive questions, use empty answers (for CI/demos)
    """

    def __init__(self, auto_yes: bool = False) -> None:
        self._auto_yes = auto_yes

    def run(
        self,
        brief: str,
        documents_dir: Path,
        output_path: Path | None = None,
    ) -> RequirementsDoc:
        """
        Execute the full interview flow.

        Args:
            brief         : raw brief text
            documents_dir : folder containing documents
            output_path   : where to save requirements.yaml

        Returns:
            RequirementsDoc
        """
        console.print(Panel("[bold cyan]Stage 1 — Intake Interview[/bold cyan]", expand=False))

        # 1. Scan documents
        doc_list = self._scan_documents(documents_dir)
        console.print(f"  Found [green]{len(doc_list)}[/green] document(s): {', '.join(doc_list)}")

        # 2. Generate clarifying questions
        console.print("  Generating clarifying questions...")
        questions = self._generate_questions(brief, doc_list)

        # 3. Collect answers
        qa_pairs = self._collect_answers(questions)

        # 4. Build requirements document
        console.print("  Building requirements document...")
        requirements = self._build_requirements(brief, doc_list, qa_pairs)

        # 5. Save to disk
        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                yaml.dump(requirements.model_dump(), allow_unicode=True, sort_keys=False),
                encoding="utf-8",
            )
            console.print(f"  Saved → [dim]{output_path}[/dim]")

        console.print("  [green]✓[/green] Requirements document complete")
        return requirements

    # ── Private ───────────────────────────────────────────────────────────────

    def _scan_documents(self, documents_dir: Path) -> list[str]:
        """Return list of document filenames in the directory."""
        supported = {".pdf", ".csv", ".txt", ".md"}
        return [
            f.name
            for f in sorted(documents_dir.iterdir())
            if f.is_file() and f.suffix.lower() in supported
        ]

    def _generate_questions(self, brief: str, doc_list: list[str]) -> list[str]:
        """Generate ≤5 clarifying questions using the LLM."""
        prompt = INTERVIEWER_QUESTIONS.render(brief=brief, doc_list=doc_list)
        result = llm.generate_structured(prompt, schema=_Questions, temperature=0.3)
        return result.questions[:5]  # enforce maximum

    def _collect_answers(self, questions: list[str]) -> list[tuple[str, str]]:
        """
        Collect answers from the user interactively.
        If auto_yes is True, use empty string answers (treat as "not specified").
        """
        if not questions:
            return []

        qa_pairs: list[tuple[str, str]] = []

        if self._auto_yes:
            console.print(
                f"  [dim]--yes flag: skipping {len(questions)} question(s)[/dim]"
            )
            return [(q, "Not specified — use document content to determine.") for q in questions]

        console.print(Panel(
            "[bold]Clarifying Questions[/bold]\n"
            "[dim]Press Enter to skip any question.[/dim]",
            expand=False,
        ))

        for i, question in enumerate(questions, 1):
            console.print(f"\n  [bold cyan]Q{i}:[/bold cyan] {question}")
            answer = RichPrompt.ask(f"  [dim]Your answer[/dim]", default="").strip()
            qa_pairs.append((question, answer or "Not specified."))

        return qa_pairs

    def _build_requirements(
        self,
        brief: str,
        doc_list: list[str],
        qa_pairs: list[tuple[str, str]],
    ) -> RequirementsDoc:
        """Build the RequirementsDoc from brief + Q&A pairs."""
        prompt = INTERVIEWER_REQUIREMENTS.render(
            brief=brief,
            doc_list=doc_list,
            qa_pairs=qa_pairs,
        )
        return llm.generate_structured(
            prompt,
            schema=RequirementsDoc,
            temperature=0.2,
        )
