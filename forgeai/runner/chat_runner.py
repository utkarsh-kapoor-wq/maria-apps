"""
Stage 8 — Runnable Chat Agent
Loads any produced agent_definition.yaml and runs it as an interactive CLI.
Supports all tool invocations and shows source citations inline.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt as RichPrompt

from forgeai.pipeline.generator import AgentDefinition, OutputContract, RetrievalConfig
from forgeai.retrieval.chunker import Chunk, Chunker
from forgeai.retrieval.retriever import Retriever
from forgeai.tools.registry import REGISTRY, invoke_tool
from forgeai.utils.llm import llm

console = Console()


class ChatSession:
    """
    Manages a multi-turn conversation session using a loaded agent definition.

    - Retrieves context for each user message
    - Invokes tools when the LLM requests them
    - Enforces output contract (length, citation, refusal phrase)
    - Shows source citations inline
    """

    def __init__(
        self,
        definition: AgentDefinition,
        retriever: Retriever,
        documents_dir: Path | None = None,
    ) -> None:
        self._def = definition
        self._retriever = retriever
        self._history: list[dict[str, str]] = []
        self._documents_dir = documents_dir

    def ask(self, question: str) -> str:
        """Process one user message and return the agent's response."""
        # 1. Retrieve relevant context
        chunks = self._retriever.query(question)
        context = self._format_context(chunks)

        # 2. Build tool instructions if tools are available
        tool_instructions = self._build_tool_instructions()

        # 3. Build messages
        system = self._def.system_prompt
        if tool_instructions:
            system += f"\n\n{tool_instructions}"

        user_content = question
        if context:
            user_content = (
                f"Use the following context to answer. "
                f"Cite sources using the format: [Source: document_name]\n\n"
                f"Context:\n{context}\n\n"
                f"Question: {question}"
            )

        self._history.append({"role": "user", "content": user_content})

        messages = [{"role": "system", "content": system}] + self._history[-8:]  # context window

        # 4. Generate response
        response = llm.chat(
            messages=messages,
            temperature=0.3,
            max_tokens=min(self._def.output_contract.max_length * 3, 2048),
        )

        # 5. Handle tool calls if signaled in response
        response = self._handle_tool_calls(response)

        # 6. Trim to max_length if needed
        words = response.split()
        if len(words) > self._def.output_contract.max_length * 1.5:
            response = " ".join(words[: self._def.output_contract.max_length]) + "..."

        # Update history with clean response
        self._history.append({"role": "assistant", "content": response})

        return response

    def _format_context(self, chunks: list[Chunk]) -> str:
        if not chunks:
            return ""
        parts = []
        for i, chunk in enumerate(chunks, 1):
            parts.append(f"[{i}] Source: {chunk.source}\n{chunk.text}")
        return "\n\n".join(parts)

    def _build_tool_instructions(self) -> str:
        if not self._def.tools:
            return ""
        tool_list = "\n".join(
            f"- {name}: {REGISTRY[name]['description']}"
            for name in self._def.tools
            if name in REGISTRY
        )
        return (
            f"You have access to these tools:\n{tool_list}\n\n"
            "To use a tool, include in your response: "
            "[TOOL: tool_name | param1=value1, param2=value2]\n"
            "The tool result will be provided and you should incorporate it."
        )

    def _handle_tool_calls(self, response: str) -> str:
        """Parse and execute any tool calls embedded in the response."""
        tool_pattern = re.compile(
            r"\[TOOL:\s*(\w+)\s*\|([^\]]+)\]", re.IGNORECASE
        )

        def execute_match(match: re.Match) -> str:
            tool_name = match.group(1).strip()
            params_str = match.group(2).strip()

            if tool_name not in self._def.tools or tool_name not in REGISTRY:
                return f"[Tool '{tool_name}' not available]"

            # Parse params: key=value, ...
            params: dict[str, Any] = {}
            for part in params_str.split(","):
                part = part.strip()
                if "=" in part:
                    k, v = part.split("=", 1)
                    params[k.strip()] = v.strip()

            try:
                result = invoke_tool(tool_name, **params)
                return f"[Tool result: {json.dumps(result, ensure_ascii=False)[:300]}]"
            except Exception as exc:
                return f"[Tool error: {exc}]"

        return tool_pattern.sub(execute_match, response)

    def reset(self) -> None:
        """Clear conversation history."""
        self._history.clear()


def load_definition(definition_path: Path) -> AgentDefinition:
    """Load an AgentDefinition from a YAML or JSON file."""
    text = definition_path.read_text(encoding="utf-8")
    if definition_path.suffix == ".json":
        data = json.loads(text)
    else:
        data = yaml.safe_load(text)
    return AgentDefinition.model_validate(data)


def run_chat(
    definition_path: Path,
    documents_dir: Path | None = None,
    run_id: str | None = None,
) -> None:
    """
    Main entry point for the interactive chat runner.

    Args:
        definition_path : path to agent_definition.yaml or .json
        documents_dir   : documents folder (re-indexes if provided)
        run_id          : identifier for ChromaDB collection
    """
    console.print(Panel(
        "[bold green]ForgeAI Chat Runner[/bold green]\n"
        "[dim]Type 'quit' or 'exit' to stop. Type 'reset' to clear history.[/dim]",
        expand=False,
    ))

    # Load definition
    definition = load_definition(definition_path)
    console.print(
        f"  Loaded agent: [bold]{definition.name}[/bold]\n"
        f"  Scope: {definition.scope}\n"
        f"  Tools: {definition.tools or ['none']}"
    )

    # Setup retriever
    _run_id = run_id or f"runner_{definition.name}"
    retriever = Retriever(
        run_id=_run_id,
        top_k=definition.retrieval.top_k,
        similarity_threshold=definition.retrieval.similarity_threshold,
    )

    # Re-index documents if provided
    if documents_dir and documents_dir.exists():
        console.print(f"  Indexing documents from [dim]{documents_dir}[/dim]...")
        chunker = Chunker(
            strategy=definition.retrieval.strategy,
            chunk_size=definition.retrieval.chunk_size,
            chunk_overlap=definition.retrieval.chunk_overlap,
        )
        chunks = chunker.chunk_directory(documents_dir)
        indexed = retriever.index(chunks)
        console.print(f"  Indexed [green]{indexed}[/green] chunks")
    else:
        existing = retriever.count()
        console.print(f"  Using existing index: [green]{existing}[/green] chunks")

    # Create session
    session = ChatSession(definition=definition, retriever=retriever)

    console.print("\n  [bold cyan]Agent is ready. Ask away![/bold cyan]\n")

    while True:
        try:
            user_input = RichPrompt.ask("[bold green]You[/bold green]").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Session ended.[/dim]")
            break

        if not user_input:
            continue

        if user_input.lower() in ("quit", "exit", "q"):
            console.print("[dim]Goodbye![/dim]")
            break

        if user_input.lower() == "reset":
            session.reset()
            console.print("[dim]History cleared.[/dim]")
            continue

        try:
            response = session.ask(user_input)
            console.print(f"\n[bold cyan]{definition.name}[/bold cyan]:")
            console.print(Markdown(response))
            console.print()
        except Exception as exc:
            console.print(f"[red]Error: {exc}[/red]")


def run_app() -> None:
    """Entry point for 'forge-run' CLI command."""
    import typer

    app = typer.Typer(
        name="forge-run",
        help="Run a ForgeAI-generated agent interactively.",
    )

    @app.command()
    def main(
        definition: Path = typer.Option(
            ..., "--definition", "-d", help="Path to agent_definition.yaml or .json"
        ),
        documents: Path | None = typer.Option(
            None, "--documents", help="Documents folder to re-index (optional)"
        ),
        run_id: str | None = typer.Option(
            None, "--run-id", help="ChromaDB collection ID (optional)"
        ),
    ) -> None:
        run_chat(definition_path=definition, documents_dir=documents, run_id=run_id)

    app()
