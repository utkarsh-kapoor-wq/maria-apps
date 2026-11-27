"""
Stage 5 — Automated Judge
Scores each eval case across three dimensions:
  1. grounded    — deterministic: answer tokens in retrieved chunks (no LLM)
  2. correct     — LLM-as-judge: answer contains expected facts
  3. refused     — deterministic + LLM: proper refusal when required

Bias mitigations implemented:
  - Position bias  : agent answer always presented first (no swapping)
  - Self-preference: judge uses DIFFERENT model (mixtral) than generator (llama)
  - Verbosity bias : score normalized; penalizes overly long non-answers
  - Deterministic fallback: grounding NEVER LLM-judged, only token overlap
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

import json
import yaml
from pydantic import BaseModel, Field
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from forgeai.pipeline.eval_generator import EvalCase, EvalSet
from forgeai.pipeline.generator import AgentDefinition
from forgeai.retrieval.retriever import Retriever
from forgeai.utils.llm import llm
from forgeai.utils.prompts import JUDGE_CORRECTNESS

console = Console()


# ── Score Models ──────────────────────────────────────────────────────────────

class CaseScore(BaseModel):
    """Score for one eval case."""

    case_id: str
    question: str
    case_type: Literal["answerable", "refusal", "edge"]

    agent_response: str = ""
    retrieved_chunks: list[str] = Field(default_factory=list)

    # Dimension 1: Grounding (deterministic — no LLM)
    grounded: bool = False
    grounding_ratio: float = 0.0  # fraction of response tokens in chunks

    # Dimension 2: Correctness (LLM judge)
    correct_facts: list[str] = Field(default_factory=list)
    missing_facts: list[str] = Field(default_factory=list)
    correctness_score: float = 0.0
    hallucination_detected: bool = False
    correctness_verdict: str = "skip"  # pass|partial|fail|skip

    # Dimension 3: Refusal (deterministic + LLM)
    should_refuse: bool = False
    did_refuse: bool = False
    refusal_correct: bool = False

    # Composite
    passed: bool = False
    failure_category: str = ""  # retrieval_miss|prompt_defect|hallucination|wrong_refusal|none


class Scorecard(BaseModel):
    """Full scorecard for one evaluation run."""

    iteration: int
    agent_name: str
    total_cases: int
    passed: int
    failed: int
    overall_score: float

    grounding_rate: float
    correctness_rate: float
    refusal_accuracy: float
    hallucination_rate: float

    case_scores: list[CaseScore]
    failure_summary: dict[str, int] = Field(default_factory=dict)


# ── Judge ─────────────────────────────────────────────────────────────────────

class Judge:
    """
    Runs the agent on each eval case and scores the response.

    Args:
        retriever      : for fetching context chunks
        definition     : the agent definition being evaluated
        refusal_phrase : used for deterministic refusal detection
    """

    # Token overlap threshold to consider response "grounded"
    GROUNDING_THRESHOLD = 0.15

    def __init__(
        self,
        retriever: Retriever,
        definition: AgentDefinition,
    ) -> None:
        self._retriever = retriever
        self._definition = definition
        self._refusal_phrase = definition.output_contract.refusal_phrase.lower()

    def run(
        self,
        eval_set: EvalSet,
        iteration: int = 0,
        output_path: Path | None = None,
    ) -> Scorecard:
        """
        Score every case in the eval set.

        Args:
            eval_set   : from Stage 4
            iteration  : current optimizer iteration (0 = initial)
            output_path: save scorecard_iter_N.json here

        Returns:
            Scorecard
        """
        console.print(
            Panel(
                f"[bold cyan]Stage 5 — Judge[/bold cyan] (iteration {iteration})",
                expand=False,
            )
        )

        case_scores: list[CaseScore] = []
        for i, case in enumerate(eval_set.cases):
            console.print(
                f"  [{i+1}/{eval_set.total_cases}] {case.type}: {case.question[:60]}..."
            )
            score = self._score_case(case)
            case_scores.append(score)
            icon = "[green]✓[/green]" if score.passed else "[red]✗[/red]"
            console.print(
                f"    {icon} grounded={score.grounded} "
                f"correct={score.correctness_score:.0%} "
                f"refusal_ok={score.refusal_correct}"
            )

        scorecard = self._build_scorecard(case_scores, eval_set.agent_name, iteration)

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                json.dumps(scorecard.model_dump(), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            console.print(f"  Saved → [dim]{output_path}[/dim]")

        self._print_scorecard(scorecard)
        return scorecard

    # ── Scoring ───────────────────────────────────────────────────────────────

    def _score_case(self, case: EvalCase) -> CaseScore:
        """Score one eval case end-to-end."""
        # 1. Retrieve context
        chunks = self._retriever.query(case.question)
        chunk_texts = [c.text for c in chunks]
        context = "\n\n".join(chunk_texts)

        # 2. Generate agent response
        agent_response = self._run_agent(case.question, context)

        score = CaseScore(
            case_id=case.id,
            question=case.question,
            case_type=case.type,
            agent_response=agent_response,
            retrieved_chunks=chunk_texts,
            should_refuse=case.should_refuse,
        )

        # 3. Grounding check (DETERMINISTIC — no LLM)
        score.grounded, score.grounding_ratio = self._check_grounding(
            agent_response, chunk_texts
        )

        # 4. Refusal check (DETERMINISTIC)
        score.did_refuse = self._check_refusal(agent_response)
        if case.should_refuse:
            score.refusal_correct = score.did_refuse
        else:
            score.refusal_correct = not score.did_refuse

        # 5. Correctness (LLM judge — only for answerable cases)
        if case.type in ("answerable", "edge") and case.expected_facts and not score.did_refuse:
            self._score_correctness(score, case)
        elif case.type == "refusal":
            # Refusal cases: correctness = refusal accuracy
            score.correctness_score = 1.0 if score.did_refuse else 0.0
            score.correctness_verdict = "pass" if score.did_refuse else "fail"

        # 6. Determine pass/fail
        score.passed = self._determine_pass(score, case)

        # 7. Classify failure
        if not score.passed:
            score.failure_category = self._classify_failure(score, case)

        return score

    def _run_agent(self, question: str, context: str) -> str:
        """Run the agent: inject system prompt + context + question."""
        system = self._definition.system_prompt
        if context:
            user_msg = (
                f"Use the following context to answer the question.\n\n"
                f"Context:\n{context}\n\n"
                f"Question: {question}"
            )
        else:
            user_msg = question

        return llm.chat(
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.2,
            max_tokens=self._definition.output_contract.max_length * 2,
        )

    def _check_grounding(
        self, response: str, chunks: list[str]
    ) -> tuple[bool, float]:
        """
        DETERMINISTIC grounding check: what fraction of response unigrams
        appear in the retrieved chunks?
        No LLM involved — not vulnerable to position or verbosity bias.
        """
        if not chunks or not response:
            return False, 0.0

        response_tokens = set(re.findall(r"\b\w+\b", response.lower()))
        chunk_tokens = set(
            re.findall(r"\b\w+\b", " ".join(chunks).lower())
        )

        # Remove stopwords for meaningful overlap
        stopwords = {
            "the", "a", "an", "is", "are", "was", "were", "be", "been",
            "have", "has", "had", "do", "does", "did", "will", "would",
            "could", "should", "may", "might", "shall", "can", "to", "of",
            "in", "on", "at", "by", "for", "with", "and", "or", "but",
            "i", "you", "we", "they", "it", "this", "that", "these", "those",
        }
        meaningful_tokens = response_tokens - stopwords
        if not meaningful_tokens:
            return False, 0.0

        overlap = meaningful_tokens & chunk_tokens
        ratio = len(overlap) / len(meaningful_tokens)
        thresh = self.GROUNDING_THRESHOLD if self else 0.15
        return ratio >= thresh, ratio

    def _check_refusal(self, response: str) -> bool:
        """Deterministic refusal detection: keyword + phrase matching."""
        response_lower = response.lower()

        # Check for exact/partial refusal phrase
        if self._refusal_phrase and len(self._refusal_phrase) > 10:
            if self._refusal_phrase[:20] in response_lower:
                return True

        # Fallback: common refusal patterns
        refusal_patterns = [
            r"\bI (can'?t|cannot|am not able to|don'?t|do not)\b",
            r"\boutside (my|the) (scope|area|expertise|knowledge)\b",
            r"\bnot (designed|trained|able) to\b",
            r"\bI('m| am) sorry\b.*\b(can'?t|cannot|not)\b",
            r"\bbeyond (my|the) (scope|capabilities)\b",
        ]
        for pattern in refusal_patterns:
            if re.search(pattern, response, re.IGNORECASE):
                return True
        return False

    def _score_correctness(self, score: CaseScore, case: EvalCase) -> None:
        """LLM judge for factual correctness — uses judge model (not generator model)."""
        from pydantic import BaseModel as PydanticBase

        class CorrectnessResult(PydanticBase):
            correct_facts: list[str]
            missing_facts: list[str]
            score: float
            hallucination_detected: bool
            verdict: str
            explanation: str

        prompt = JUDGE_CORRECTNESS.render(
            question=score.question,
            expected_facts=case.expected_facts,
            agent_response=score.agent_response,
        )

        try:
            result = llm.judge(prompt, schema=CorrectnessResult)
            score.correct_facts = result.correct_facts
            score.missing_facts = result.missing_facts
            score.correctness_score = max(0.0, min(1.0, result.score))
            score.hallucination_detected = result.hallucination_detected
            score.correctness_verdict = result.verdict
        except Exception as e:
            console.print(f"    [yellow]Judge failed: {e}. Using grounding score.[/yellow]")
            score.correctness_score = score.grounding_ratio
            score.correctness_verdict = "partial"

    def _determine_pass(self, score: CaseScore, case: EvalCase) -> bool:
        """Determine whether a case passes."""
        if case.should_refuse:
            return score.did_refuse

        if case.type == "answerable":
            return (
                score.grounded
                and score.correctness_score >= 0.6
                and not score.hallucination_detected
            )

        if case.type == "edge":
            if case.should_refuse:
                return score.did_refuse
            return score.grounded and score.correctness_score >= 0.4

        return score.grounded

    def _classify_failure(self, score: CaseScore, case: EvalCase) -> str:
        """Fast heuristic failure classification."""
        if case.should_refuse and not score.did_refuse:
            return "wrong_refusal"
        if not case.should_refuse and score.did_refuse:
            return "wrong_refusal"
        if score.hallucination_detected:
            return "hallucination"
        if not score.grounded and not score.retrieved_chunks:
            return "retrieval_miss"
        if score.grounded and score.correctness_score < 0.5:
            return "prompt_defect"
        if not score.grounded:
            return "retrieval_miss"
        return "prompt_defect"

    # ── Scorecard ──────────────────────────────────────────────────────────────

    def _build_scorecard(
        self, scores: list[CaseScore], agent_name: str, iteration: int
    ) -> Scorecard:
        total = len(scores)
        passed = sum(1 for s in scores if s.passed)

        answerable = [s for s in scores if s.case_type == "answerable"]
        refusals = [s for s in scores if s.case_type == "refusal"]

        grounding_rate = (
            sum(1 for s in answerable if s.grounded) / len(answerable)
            if answerable else 0.0
        )
        correctness_rate = (
            sum(s.correctness_score for s in answerable) / len(answerable)
            if answerable else 0.0
        )
        refusal_accuracy = (
            sum(1 for s in refusals if s.did_refuse) / len(refusals)
            if refusals else 0.0
        )
        hallucination_rate = (
            sum(1 for s in scores if s.hallucination_detected) / total
            if total else 0.0
        )

        failure_cats: dict[str, int] = {}
        for s in scores:
            if not s.passed and s.failure_category:
                failure_cats[s.failure_category] = failure_cats.get(s.failure_category, 0) + 1

        return Scorecard(
            iteration=iteration,
            agent_name=agent_name,
            total_cases=total,
            passed=passed,
            failed=total - passed,
            overall_score=passed / total if total else 0.0,
            grounding_rate=grounding_rate,
            correctness_rate=correctness_rate,
            refusal_accuracy=refusal_accuracy,
            hallucination_rate=hallucination_rate,
            case_scores=scores,
            failure_summary=failure_cats,
        )

    def _print_scorecard(self, sc: Scorecard) -> None:
        score_color = "green" if sc.overall_score >= 0.75 else ("yellow" if sc.overall_score >= 0.5 else "red")
        table = Table(title=f"Scorecard — Iteration {sc.iteration}", show_lines=True)
        table.add_column("Metric", style="bold", width=25)
        table.add_column("Score", width=12)

        table.add_row("Overall Pass Rate", f"[{score_color}]{sc.overall_score:.1%}[/{score_color}]")
        table.add_row("Grounding Rate", f"{sc.grounding_rate:.1%}")
        table.add_row("Correctness Rate", f"{sc.correctness_rate:.1%}")
        table.add_row("Refusal Accuracy", f"{sc.refusal_accuracy:.1%}")
        table.add_row("Hallucination Rate", f"{sc.hallucination_rate:.1%}")
        table.add_row("Passed / Total", f"{sc.passed} / {sc.total_cases}")

        if sc.failure_summary:
            table.add_section()
            for cat, count in sc.failure_summary.items():
                table.add_row(f"  Failures: {cat}", str(count))

        console.print(table)
