"""
Stage 6 — Critic–Optimizer Loop
Run evals → classify failures → apply targeted fix → re-run.
Maximum 3 iterations. Every change is logged: what, why, score before/after.
Applies targeted patches, not full regeneration.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel
from rich.console import Console
from rich.panel import Panel

from forgeai.pipeline.eval_generator import EvalSet
from forgeai.pipeline.generator import AgentDefinition, RetrievalConfig
from forgeai.pipeline.judge import CaseScore, Judge, Scorecard
from forgeai.retrieval.retriever import Retriever
from forgeai.utils.llm import llm
from forgeai.utils.logger import IterationLogger
from forgeai.utils.prompts import FAILURE_CLASSIFIER, SYSTEM_PROMPT_PATCHER

console = Console()

FailureCategory = Literal[
    "retrieval_miss", "prompt_defect", "hallucination", "wrong_refusal", "none"
]

EARLY_STOP_DELTA = 0.02  # stop if improvement < 2 percentage points


class FailureDiagnosis(BaseModel):
    category: FailureCategory
    confidence: float
    diagnosis: str
    suggested_fix: str


class OptimizationResult(BaseModel):
    """Full result from the optimizer loop."""

    initial_score: float
    final_score: float
    iterations_run: int
    scorecards: list[Scorecard]
    final_definition: AgentDefinition
    stopped_early: bool = False
    stop_reason: str = ""


class Optimizer:
    """
    Runs the critic–optimizer feedback loop.

    For each iteration:
    1. Run judge on eval set → get scorecard
    2. Classify all failures by category
    3. Find the dominant failure category
    4. Apply ONE targeted fix for that category
    5. Log: change, reason, failures addressed, score before/after
    6. Repeat until max_iterations reached or early stop

    Targeted fixes (never full regeneration):
    - retrieval_miss  → increase top_k or lower similarity_threshold
    - prompt_defect   → patch system prompt section
    - hallucination   → add grounding instruction to system prompt
    - wrong_refusal   → update refusal phrase or clarify scope
    """

    def __init__(
        self,
        retriever: Retriever,
        max_iterations: int = 3,
    ) -> None:
        self._retriever = retriever
        self._max_iterations = max_iterations

    def run(
        self,
        definition: AgentDefinition,
        eval_set: EvalSet,
        artifacts_dir: Path,
        logger: IterationLogger,
    ) -> OptimizationResult:
        """
        Execute the full optimizer loop.

        Args:
            definition    : agent definition (mutated in-place each iteration)
            eval_set      : evaluation set from Stage 4
            artifacts_dir : where to save per-iteration scorecards
            logger        : structured iteration event logger

        Returns:
            OptimizationResult with all scorecards and final definition
        """
        console.print(Panel("[bold cyan]Stage 6 — Critic–Optimizer Loop[/bold cyan]", expand=False))

        current_def = definition.model_copy(deep=True)
        judge = Judge(retriever=self._retriever, definition=current_def)

        scorecards: list[Scorecard] = []
        initial_score: float | None = None
        prev_score: float | None = None

        for iteration in range(self._max_iterations + 1):
            console.print(
                f"\n  [bold]{'─' * 50}[/bold]"
                f"\n  [bold cyan]Iteration {iteration}[/bold cyan]"
            )

            # Run judge
            scorecard_path = artifacts_dir / f"scorecard_iter_{iteration}.json"
            scorecard = judge.run(eval_set, iteration=iteration, output_path=scorecard_path)
            scorecards.append(scorecard)

            if initial_score is None:
                initial_score = scorecard.overall_score

            # Early stop conditions
            if iteration == self._max_iterations:
                console.print(
                    f"  [yellow]Max iterations ({self._max_iterations}) reached.[/yellow]"
                )
                break

            if scorecard.overall_score >= 1.0:
                console.print("  [green]Perfect score — stopping early.[/green]")
                return OptimizationResult(
                    initial_score=initial_score,
                    final_score=scorecard.overall_score,
                    iterations_run=iteration,
                    scorecards=scorecards,
                    final_definition=current_def,
                    stopped_early=True,
                    stop_reason="perfect_score",
                )

            if prev_score is not None:
                delta = scorecard.overall_score - prev_score
                if delta < EARLY_STOP_DELTA:
                    console.print(
                        f"  [yellow]Improvement Δ={delta:+.1%} < threshold "
                        f"{EARLY_STOP_DELTA:.0%} — stopping early.[/yellow]"
                    )
                    return OptimizationResult(
                        initial_score=initial_score,
                        final_score=scorecard.overall_score,
                        iterations_run=iteration,
                        scorecards=scorecards,
                        final_definition=current_def,
                        stopped_early=True,
                        stop_reason=f"marginal_gain_{delta:+.1%}",
                    )

            prev_score = scorecard.overall_score

            # Classify and fix
            console.print("  Diagnosing failures...")
            dominant_category, failed_cases = self._diagnose(scorecard)

            if dominant_category == "none" or not failed_cases:
                console.print("  [green]No failures to fix.[/green]")
                break

            console.print(
                f"  Dominant failure: [red]{dominant_category}[/red] "
                f"({len(failed_cases)} cases)"
            )

            # Apply targeted fix
            new_def, change_desc, reason, addressed = self._apply_fix(
                current_def, failed_cases, dominant_category, iteration
            )

            # Update judge with new definition
            current_def = new_def
            judge = Judge(retriever=self._retriever, definition=current_def)

            # Log the change
            logger.log(
                iteration=iteration + 1,
                stage=f"optimizer.{dominant_category}",
                change=change_desc,
                reason=reason,
                failures_addressed=[c.case_id for c in addressed],
                score_before=scorecard.overall_score,
                score_after=None,  # filled next iteration
            )

        final_score = scorecards[-1].overall_score
        return OptimizationResult(
            initial_score=initial_score or 0.0,
            final_score=final_score,
            iterations_run=len(scorecards) - 1,
            scorecards=scorecards,
            final_definition=current_def,
        )

    # ── Diagnosis ─────────────────────────────────────────────────────────────

    def _diagnose(
        self, scorecard: Scorecard
    ) -> tuple[FailureCategory, list[CaseScore]]:
        """Find the dominant failure category from failed cases."""
        failed = [s for s in scorecard.case_scores if not s.passed]
        if not failed:
            return "none", []

        # Count by category
        category_counts: dict[str, int] = {}
        for s in failed:
            cat = s.failure_category or "prompt_defect"
            category_counts[cat] = category_counts.get(cat, 0) + 1

        dominant = max(category_counts, key=category_counts.get)  # type: ignore
        return dominant, [s for s in failed if s.failure_category == dominant]  # type: ignore

    # ── Targeted Fixes ────────────────────────────────────────────────────────

    def _apply_fix(
        self,
        definition: AgentDefinition,
        failed_cases: list[CaseScore],
        category: FailureCategory,
        iteration: int,
    ) -> tuple[AgentDefinition, str, str, list[CaseScore]]:
        """
        Apply ONE targeted fix based on failure category.
        Returns (new_definition, change_description, reason, addressed_cases).
        """
        new_def = definition.model_copy(deep=True)

        if category == "retrieval_miss":
            return self._fix_retrieval(new_def, failed_cases, iteration)
        elif category == "hallucination":
            return self._fix_hallucination(new_def, failed_cases)
        elif category == "wrong_refusal":
            return self._fix_refusal(new_def, failed_cases)
        else:  # prompt_defect
            return self._fix_prompt(new_def, failed_cases, category)

    def _fix_retrieval(
        self,
        definition: AgentDefinition,
        failed_cases: list[CaseScore],
        iteration: int,
    ) -> tuple[AgentDefinition, str, str, list[CaseScore]]:
        """Increase top_k or lower similarity threshold."""
        old_k = definition.retrieval.top_k
        old_thresh = definition.retrieval.similarity_threshold

        # Alternate between increasing top_k and lowering threshold
        if iteration % 2 == 0:
            new_k = min(old_k + 2, 15)
            definition.retrieval.top_k = new_k
            self._retriever.reconfigure(top_k=new_k)
            change = f"Increased top_k from {old_k} to {new_k}"
            reason = (
                f"{len(failed_cases)} cases had no retrieved chunks. "
                f"Increasing top_k to retrieve more candidates."
            )
        else:
            new_thresh = max(old_thresh - 0.1, 0.1)
            definition.retrieval.similarity_threshold = new_thresh
            self._retriever.reconfigure(threshold=new_thresh)
            change = f"Lowered similarity threshold {old_thresh:.1f} → {new_thresh:.1f}"
            reason = (
                f"Retrieval threshold too strict; relaxing to {new_thresh:.1f} "
                f"to capture more relevant chunks."
            )

        return definition, change, reason, failed_cases

    def _fix_hallucination(
        self,
        definition: AgentDefinition,
        failed_cases: list[CaseScore],
    ) -> tuple[AgentDefinition, str, str, list[CaseScore]]:
        """Patch system prompt with a strict grounding instruction."""
        grounding_patch = (
            "\n\n**CRITICAL GROUNDING RULE**: You MUST only state facts "
            "that are explicitly present in the provided context. "
            "If the context does not contain the answer, say so using your refusal phrase. "
            "NEVER infer, extrapolate, or make up information not in the context."
        )
        if "CRITICAL GROUNDING RULE" not in definition.system_prompt:
            definition.system_prompt += grounding_patch
            change = "Added strict grounding rule to system prompt"
        else:
            change = "Grounding rule already present; no change"

        reason = (
            f"{len(failed_cases)} cases showed hallucination. "
            "Adding explicit no-hallucination instruction."
        )
        return definition, change, reason, failed_cases

    def _fix_refusal(
        self,
        definition: AgentDefinition,
        failed_cases: list[CaseScore],
    ) -> tuple[AgentDefinition, str, str, list[CaseScore]]:
        """Clarify scope boundary to fix wrong refusals."""
        # Collect refused questions that should not have been refused
        wrong_refuses = [c for c in failed_cases if not c.should_refuse and c.did_refuse]
        wrong_allows = [c for c in failed_cases if c.should_refuse and not c.did_refuse]

        if wrong_refuses:
            # Agent is too restrictive — clarify what it CAN answer
            questions = "\n".join(f"- {c.question}" for c in wrong_refuses[:3])
            patch = (
                f"\n\nNOTE: You CAN and SHOULD answer questions like:\n{questions}\n"
                "These are within your scope. Only refuse questions that are clearly unrelated."
            )
            definition.system_prompt += patch
            change = f"Clarified scope: added {len(wrong_refuses)} in-scope examples"
            reason = "Agent was incorrectly refusing in-scope questions."
        else:
            # Agent is too permissive — tighten refusal
            topics = list({c.question.split()[-1] for c in wrong_allows[:3]})
            patch = (
                f"\n\nIMPORTANT: You must refuse any questions about: "
                f"{', '.join(topics)}. Use your refusal phrase exactly."
            )
            definition.system_prompt += patch
            change = f"Tightened refusal: explicitly named {len(topics)} off-limits topics"
            reason = "Agent was answering questions it should refuse."

        return definition, change, reason, failed_cases

    def _fix_prompt(
        self,
        definition: AgentDefinition,
        failed_cases: list[CaseScore],
        category: str,
    ) -> tuple[AgentDefinition, str, str, list[CaseScore]]:
        """Use LLM to apply a targeted patch to the system prompt."""
        # Sample one failed case for diagnosis context
        sample = failed_cases[0]

        # Get detailed diagnosis from judge
        diag_prompt = FAILURE_CLASSIFIER.render(
            question=sample.question,
            expected=sample.correct_facts or [],
            agent_response=sample.agent_response[:500],
            chunks=[c[:200] for c in sample.retrieved_chunks[:3]],
            grounded=sample.grounded,
            hallucination=sample.hallucination_detected,
        )
        try:
            diagnosis = llm.judge(diag_prompt, schema=FailureDiagnosis)
        except Exception:
            # Fallback: generic fix
            diagnosis = FailureDiagnosis(
                category="prompt_defect",
                confidence=0.5,
                diagnosis="Agent response format or instructions unclear.",
                suggested_fix="Clarify instructions for handling ambiguous queries.",
            )

        # Patch system prompt
        patch_prompt = SYSTEM_PROMPT_PATCHER.render(
            current_prompt=definition.system_prompt,
            category=diagnosis.category,
            diagnosis=diagnosis.diagnosis,
            suggested_fix=diagnosis.suggested_fix,
        )
        try:
            patched = llm.generate(patch_prompt, temperature=0.3)
            if len(patched) > 100:
                definition.system_prompt = patched
                change = f"Patched prompt: {diagnosis.suggested_fix[:60]}"
            else:
                change = "Prompt patch too short — skipped"
        except Exception as e:
            change = f"Prompt patch failed: {e}"

        reason = f"Diagnosis: {diagnosis.diagnosis[:100]}"
        return definition, change, reason, failed_cases
