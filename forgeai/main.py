"""
ForgeAI CLI entrypoint
Two commands:
  forge     — run the full factory pipeline
  forge-run — interactively chat with a produced agent
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule

from forgeai.config import settings, get_artifacts_dir

app = typer.Typer(
    name="forge",
    help="ForgeAI — The Agent That Builds Agents",
    rich_markup_mode="rich",
)
console = Console()

LOGO = """
╔══════════════════════════════════════╗
║   ⚡  F O R G E A I  ⚡              ║
║   The Agent That Builds Agents       ║
╚══════════════════════════════════════╝
"""


@app.command()
def forge(
    brief: Path = typer.Option(
        ...,
        "--brief", "-b",
        help="Path to plain-text brief file",
        exists=True,
    ),
    documents: Path = typer.Option(
        ...,
        "--documents", "-d",
        help="Folder containing documents (PDF, CSV, TXT)",
        exists=True,
        file_okay=False,
    ),
    output: Path = typer.Option(
        Path("output"),
        "--output", "-o",
        help="Output directory for all artifacts",
    ),
    name: str = typer.Option(
        "generated_agent",
        "--name", "-n",
        help="Agent name identifier",
    ),
    yes: bool = typer.Option(
        False,
        "--yes", "-y",
        help="Skip interactive questions (CI mode)",
    ),
    max_iter: int = typer.Option(
        settings.max_iterations,
        "--max-iter",
        help="Maximum optimizer iterations",
    ),
    no_strict_ground: bool = typer.Option(
        False,
        "--no-strict-ground",
        help="Proceed even if groundability check fails",
    ),
) -> None:
    """
    Run the full ForgeAI factory pipeline on a brief and document folder.

    Example:
        forge --brief brief.txt --documents ./docs/ --name hr_agent
    """
    console.print(LOGO, style="bold cyan")
    console.print(Rule(style="cyan"))

    # ── Read brief ────────────────────────────────────────────────────────────
    brief_text = brief.read_text(encoding="utf-8").strip()
    console.print(Panel(
        f"[bold]Brief:[/bold]\n{brief_text[:300]}{'...' if len(brief_text) > 300 else ''}",
        expand=False,
    ))

    artifacts_dir = get_artifacts_dir(output)

    # ── Stage 1: Interviewer ──────────────────────────────────────────────────
    from forgeai.pipeline.interviewer import Interviewer
    interviewer = Interviewer(auto_yes=yes)
    requirements = interviewer.run(
        brief=brief_text,
        documents_dir=documents,
        output_path=artifacts_dir / "requirements.yaml",
    )

    # ── Index Documents ───────────────────────────────────────────────────────
    console.print(Rule("[dim]Indexing documents[/dim]", style="dim"))
    from forgeai.retrieval.chunker import Chunker
    from forgeai.retrieval.retriever import Retriever

    chunker = Chunker(
        strategy="sentence",
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    console.print(f"  Chunking documents in [dim]{documents}[/dim]...")
    chunks = chunker.chunk_directory(documents)
    console.print(f"  → {len(chunks)} chunks created")

    retriever = Retriever(
        run_id=name,
        top_k=settings.top_k,
        similarity_threshold=settings.similarity_threshold,
    )
    indexed = retriever.index(chunks)
    console.print(f"  → {indexed} chunks indexed")

    # ── Stage 2: Groundability Guard ─────────────────────────────────────────
    from forgeai.pipeline.groundability import GroundabilityGuard, GroundabilityError
    guard = GroundabilityGuard(retriever=retriever)
    try:
        ground_report = guard.run(
            requirements=requirements,
            output_path=artifacts_dir / "groundability.yaml",
            strict=not no_strict_ground,
        )
    except GroundabilityError as exc:
        console.print(f"[bold red]{exc}[/bold red]")
        raise typer.Exit(code=1)

    # ── Stage 3: Agent Generator ──────────────────────────────────────────────
    from forgeai.pipeline.generator import AgentGenerator
    generator = AgentGenerator()
    definition = generator.run(
        requirements=requirements,
        chunks=chunks,
        agent_name=name,
        output_dir=artifacts_dir,
    )

    # Apply optimal retrieval config from generator to retriever
    retriever.reconfigure(
        top_k=definition.retrieval.top_k,
        threshold=definition.retrieval.similarity_threshold,
    )

    # Re-chunk with generated strategy if different
    if definition.retrieval.strategy != "sentence":
        new_chunker = Chunker(
            strategy=definition.retrieval.strategy,
            chunk_size=definition.retrieval.chunk_size,
            chunk_overlap=definition.retrieval.chunk_overlap,
        )
        new_chunks = new_chunker.chunk_directory(documents)
        retriever.index(new_chunks)

    # ── Stage 4: Eval Generator ───────────────────────────────────────────────
    from forgeai.pipeline.eval_generator import EvalGenerator
    eval_gen = EvalGenerator()
    eval_set = eval_gen.run(
        requirements=requirements,
        chunks=chunks,
        agent_name=name,
        output_path=artifacts_dir / "eval_set.json",
    )

    # ── Stage 5+6: Judge + Optimizer ─────────────────────────────────────────
    from forgeai.utils.logger import IterationLogger
    from forgeai.pipeline.optimizer import Optimizer

    logger = IterationLogger(log_path=artifacts_dir / "iteration_log.json")
    optimizer = Optimizer(retriever=retriever, max_iterations=max_iter)
    opt_result = optimizer.run(
        definition=definition,
        eval_set=eval_set,
        artifacts_dir=artifacts_dir,
        logger=logger,
    )

    # Save final definition (possibly patched by optimizer)
    import json, yaml as _yaml
    final_data = opt_result.final_definition.model_dump()
    (artifacts_dir / "agent_definition_final.yaml").write_text(
        _yaml.dump(final_data, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    (artifacts_dir / "agent_definition_final.json").write_text(
        json.dumps(final_data, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # ── Stage 7: Reporter ─────────────────────────────────────────────────────
    from forgeai.pipeline.reporter import Reporter
    reporter = Reporter()
    reporter.run(
        agent_name=name,
        optimization_result=opt_result,
        output_dir=artifacts_dir,
        brief=brief_text,
    )

    # Print iteration log summary
    logger.print_summary()

    console.print(Rule(style="green"))
    console.print(Panel(
        f"[bold green]✓ Pipeline complete![/bold green]\n\n"
        f"All artifacts saved to: [dim]{artifacts_dir}[/dim]\n\n"
        f"To chat with the agent:\n"
        f"  [bold]forge-run --definition {artifacts_dir}/agent_definition_final.yaml "
        f"--documents {documents}[/bold]",
        expand=False,
    ))


def run_app() -> None:
    """Entry point for 'forge-run' CLI command."""
    from forgeai.runner.chat_runner import run_app as _run
    _run()


if __name__ == "__main__":
    app()
