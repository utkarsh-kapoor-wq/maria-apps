"""
Stage 7 — Honest Reporting
Assembles the final report from all pipeline artifacts.
A factory that claims 100% is suspicious;
a factory that explains its 78% is hired.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.panel import Panel

from forgeai.pipeline.generator import AgentDefinition
from forgeai.pipeline.judge import Scorecard
from forgeai.pipeline.optimizer import OptimizationResult
from forgeai.utils.llm import token_usage

console = Console()


class Reporter:
    """
    Generates the final human-readable report and saves all artifacts.
    The report is intentionally honest: it discloses failures and their causes.
    """

    def run(
        self,
        agent_name: str,
        optimization_result: OptimizationResult,
        output_dir: Path,
        brief: str,
    ) -> Path:
        """
        Generate the final report.

        Args:
            agent_name         : identifier
            optimization_result: from Stage 6
            output_dir         : where to save report.md
            brief              : original brief text

        Returns:
            Path to the saved report
        """
        console.print(Panel("[bold cyan]Stage 7 — Honest Reporting[/bold cyan]", expand=False))

        result = optimization_result
        final_sc = result.scorecards[-1]
        initial_sc = result.scorecards[0]

        # Build report markdown
        report = self._build_report(
            agent_name=agent_name,
            brief=brief,
            result=result,
            initial_sc=initial_sc,
            final_sc=final_sc,
        )

        report_path = output_dir / "report.md"
        report_path.write_text(report, encoding="utf-8")

        # Print summary to console
        console.print(Panel(
            f"[bold]Final Results — {agent_name}[/bold]\n\n"
            f"  Initial score : [yellow]{initial_sc.overall_score:.1%}[/yellow]\n"
            f"  Final score   : [green]{final_sc.overall_score:.1%}[/green]\n"
            f"  Iterations    : {result.iterations_run}\n"
            f"  Tokens used   : {token_usage.total:,}\n"
            f"  Failed cases  : {final_sc.failed}",
            title="ForgeAI Report",
            expand=False,
        ))
        console.print(f"  Report saved → [dim]{report_path}[/dim]")

        return report_path

    # ── Builder ───────────────────────────────────────────────────────────────

    def _build_report(
        self,
        agent_name: str,
        brief: str,
        result: OptimizationResult,
        initial_sc: Scorecard,
        final_sc: Scorecard,
    ) -> str:
        lines: list[str] = []
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        lines += [
            f"# ForgeAI Report — {agent_name}",
            f"",
            f"**Generated**: {now}  ",
            f"**Brief**: {brief[:200]}{'...' if len(brief) > 200 else ''}  ",
            f"**Iterations run**: {result.iterations_run}  ",
            f"**Token usage**: {token_usage.total:,}  ",
            f"",
        ]

        # ── Score Summary ─────────────────────────────────────────────────────
        lines += [
            "## Score Summary",
            "",
            "| Metric | Initial | Final | Δ |",
            "| --- | --- | --- | --- |",
        ]
        metrics = [
            ("Overall Pass Rate", initial_sc.overall_score, final_sc.overall_score),
            ("Grounding Rate", initial_sc.grounding_rate, final_sc.grounding_rate),
            ("Correctness Rate", initial_sc.correctness_rate, final_sc.correctness_rate),
            ("Refusal Accuracy", initial_sc.refusal_accuracy, final_sc.refusal_accuracy),
            ("Hallucination Rate", initial_sc.hallucination_rate, final_sc.hallucination_rate),
        ]
        for metric, before, after in metrics:
            delta = after - before
            sign = "+" if delta >= 0 else ""
            lines.append(
                f"| {metric} | {before:.1%} | {after:.1%} | {sign}{delta:.1%} |"
            )
        lines.append("")

        # ── Per-Iteration Scorecards ───────────────────────────────────────────
        lines += ["## Per-Iteration Scorecards", ""]
        for sc in result.scorecards:
            lines += [
                f"### Iteration {sc.iteration}",
                f"- Overall: **{sc.overall_score:.1%}** ({sc.passed}/{sc.total_cases} passed)",
                f"- Grounding: {sc.grounding_rate:.1%} | Correctness: {sc.correctness_rate:.1%} "
                f"| Refusal: {sc.refusal_accuracy:.1%}",
            ]
            if sc.failure_summary:
                lines.append(f"- Failures by category:")
                for cat, count in sc.failure_summary.items():
                    lines.append(f"  - `{cat}`: {count}")
            lines.append("")

        # ── Remaining Failures ────────────────────────────────────────────────
        failed_cases = [s for s in final_sc.case_scores if not s.passed]
        lines += [
            "## Remaining Failures",
            "",
            f"**{len(failed_cases)} case(s) still failing after {result.iterations_run} iteration(s).**",
            "",
        ]

        if failed_cases:
            lines += [
                "| Case ID | Type | Category | Question | Root Cause |",
                "| --- | --- | --- | --- | --- |",
            ]
            for s in failed_cases[:20]:  # cap at 20 rows in report
                q = s.question[:45].replace("|", "\\|")
                lines.append(
                    f"| {s.case_id} | {s.case_type} | `{s.failure_category}` "
                    f"| {q}... | {self._explain_failure(s)} |"
                )
            if len(failed_cases) > 20:
                lines.append(f"\n*...and {len(failed_cases) - 20} more. See scorecard JSON for full list.*")
        else:
            lines.append("*No remaining failures — all eval cases passed.*")
        lines.append("")

        # ── Honest Summary ─────────────────────────────────────────────────────
        lines += [
            "## Honest Summary",
            "",
            self._honest_summary(result, final_sc),
            "",
        ]

        # ── Agent Definition ──────────────────────────────────────────────────
        lines += [
            "## Final Agent Definition",
            "",
            "```yaml",
            f"name: {result.final_definition.name}",
            f"scope: {result.final_definition.scope}",
            f"tools: {result.final_definition.tools}",
            f"retrieval:",
            f"  strategy: {result.final_definition.retrieval.strategy}",
            f"  chunk_size: {result.final_definition.retrieval.chunk_size}",
            f"  top_k: {result.final_definition.retrieval.top_k}",
            f"output_contract:",
            f"  format: {result.final_definition.output_contract.format}",
            f"  must_cite_sources: {result.final_definition.output_contract.must_cite_sources}",
            f"  refusal_phrase: \"{result.final_definition.output_contract.refusal_phrase}\"",
            "```",
            "",
        ]

        # ── Stop Reason ───────────────────────────────────────────────────────
        if result.stopped_early:
            lines += [
                f"> **Early stop**: {result.stop_reason}",
                "",
            ]

        return "\n".join(lines)

    def _explain_failure(self, score: "CaseScore") -> str:  # noqa: F821
        cat = score.failure_category
        if cat == "retrieval_miss":
            return "Relevant chunks not retrieved"
        if cat == "hallucination":
            return "Response contained fabricated facts"
        if cat == "wrong_refusal":
            if score.should_refuse and not score.did_refuse:
                return "Should have refused but answered"
            return "Refused an in-scope question"
        if cat == "prompt_defect":
            missing = score.missing_facts[:2]
            return f"Missing: {', '.join(missing)}" if missing else "Incorrect response format"
        return "Unknown"

    def _honest_summary(
        self, result: OptimizationResult, final_sc: Scorecard
    ) -> str:
        score = final_sc.overall_score
        total = final_sc.total_cases
        failed = final_sc.failed

        if score == 1.0:
            return (
                "The factory achieved a perfect score on this eval set. "
                "Note: a 100% score may indicate the eval set is too easy or not diverse enough. "
                "Consider adding harder edge cases before deploying."
            )
        elif score >= 0.85:
            return (
                f"The factory achieved **{score:.0%}** ({total - failed}/{total} cases). "
                f"The {failed} remaining failure(s) are documented above. "
                f"The agent is ready for supervised deployment with the documented limitations."
            )
        elif score >= 0.65:
            return (
                f"The factory achieved **{score:.0%}** ({total - failed}/{total} cases). "
                f"{failed} cases still fail — primarily in the `"
                f"{max(final_sc.failure_summary, key=final_sc.failure_summary.get) if final_sc.failure_summary else 'unknown'}`"
                f" category. Document enrichment or more retrieval tuning is recommended before deployment."
            )
        else:
            return (
                f"The factory achieved **{score:.0%}** ({total - failed}/{total} cases). "
                f"Performance is below deployment threshold. "
                f"The documents may not adequately cover the required topics — "
                f"review the groundability report and add missing content. "
                f"The factory has been transparent about all failures above."
            )
