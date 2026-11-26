"""
Stage 3 — Agent Generator
Produces a complete declarative AgentDefinition:
system prompt, retrieval config, tool selection, and output contract.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax

from forgeai.pipeline.interviewer import RequirementsDoc
from forgeai.retrieval.chunker import Chunk
from forgeai.tools.registry import get_tool_descriptions, select_tools
from forgeai.utils.llm import llm
from forgeai.utils.prompts import (
    OUTPUT_CONTRACT_GENERATOR,
    RETRIEVAL_CONFIG_GENERATOR,
    SYSTEM_PROMPT_GENERATOR,
)

console = Console()


class RetrievalConfig(BaseModel):
    """Retrieval parameters for the agent."""

    strategy: Literal["fixed", "sentence", "semantic"] = "sentence"
    chunk_size: int = Field(default=512, ge=128, le=2048)
    chunk_overlap: int = Field(default=64, ge=0, le=256)
    top_k: int = Field(default=5, ge=1, le=20)
    similarity_threshold: float = Field(default=0.3, ge=0.0, le=1.0)


class OutputContract(BaseModel):
    """Defines the expected format and behavior of agent responses."""

    format: Literal["markdown", "plain", "structured"] = "markdown"
    max_length: int = Field(default=300, description="Max words in response")
    must_cite_sources: bool = True
    citation_format: str = "[Source: {document}, section: {section}]"
    refusal_phrase: str = "I'm sorry, that question is outside my area of expertise."
    confidence_disclosure: bool = False


class AgentDefinition(BaseModel):
    """
    Complete, self-contained declarative agent specification.
    This YAML/JSON file is the primary artifact of the factory.
    """

    name: str
    version: str = "1.0"
    scope: str
    system_prompt: str
    retrieval: RetrievalConfig
    tools: list[str]
    tool_descriptions: str
    output_contract: OutputContract
    requirements_summary: dict = Field(default_factory=dict)


class AgentGenerator:
    """
    Generates a complete AgentDefinition from requirements + document sample.

    Generation is done in three parallel steps:
    1. System prompt generation
    2. Retrieval config generation
    3. Output contract generation
    Then tool selection is applied.
    """

    def run(
        self,
        requirements: RequirementsDoc,
        chunks: list[Chunk],
        agent_name: str = "generated_agent",
        output_dir: Path | None = None,
    ) -> AgentDefinition:
        """
        Generate a full agent definition.

        Args:
            requirements : from Stage 1
            chunks       : sample chunks from documents (for doc type detection)
            agent_name   : identifier for this agent
            output_dir   : directory to save agent_definition.yaml and .json

        Returns:
            AgentDefinition
        """
        console.print(Panel("[bold cyan]Stage 3 — Agent Generator[/bold cyan]", expand=False))

        # 1. System prompt
        console.print("  Generating system prompt...")
        system_prompt = self._generate_system_prompt(requirements)

        # 2. Retrieval config
        console.print("  Optimizing retrieval config...")
        retrieval_config = self._generate_retrieval_config(requirements, chunks)

        # 3. Output contract
        console.print("  Defining output contract...")
        output_contract = self._generate_output_contract(requirements)

        # 4. Tool selection
        console.print("  Selecting tools from registry...")
        selected_tools = select_tools(requirements.scope, requirements.tools_needed)
        tool_descriptions = get_tool_descriptions(selected_tools)
        console.print(
            f"  Tools selected: [green]{selected_tools or ['none']}[/green]"
        )

        definition = AgentDefinition(
            name=agent_name,
            scope=requirements.scope,
            system_prompt=system_prompt,
            retrieval=retrieval_config,
            tools=selected_tools,
            tool_descriptions=tool_descriptions,
            output_contract=output_contract,
            requirements_summary={
                "audience": requirements.audience,
                "tone": requirements.tone,
                "must_answer_topics": requirements.must_answer_topics,
                "must_refuse_topics": requirements.must_refuse_topics,
            },
        )

        # Save artifacts
        if output_dir:
            self._save(definition, output_dir)

        # Print system prompt preview
        console.print(
            Syntax(
                definition.system_prompt[:600] + ("..." if len(definition.system_prompt) > 600 else ""),
                "markdown",
                theme="monokai",
                line_numbers=False,
            )
        )
        console.print("  [green]✓[/green] Agent definition complete")
        return definition

    # ── Private ───────────────────────────────────────────────────────────────

    def _generate_system_prompt(self, requirements: RequirementsDoc) -> str:
        prompt = SYSTEM_PROMPT_GENERATOR.render(requirements=requirements)
        return llm.generate(prompt, temperature=0.4, max_tokens=2048)

    def _generate_retrieval_config(
        self, requirements: RequirementsDoc, chunks: list[Chunk]
    ) -> RetrievalConfig:
        doc_types = list({c.source.split(".")[-1].lower() for c in chunks})
        avg_len = int(sum(len(c) for c in chunks) / max(len(chunks), 1))

        prompt = RETRIEVAL_CONFIG_GENERATOR.render(
            requirements=requirements,
            doc_types=doc_types,
            avg_doc_length=avg_len,
        )
        return llm.generate_structured(prompt, schema=RetrievalConfig, temperature=0.1)

    def _generate_output_contract(self, requirements: RequirementsDoc) -> OutputContract:
        prompt = OUTPUT_CONTRACT_GENERATOR.render(requirements=requirements)
        return llm.generate_structured(prompt, schema=OutputContract, temperature=0.1)

    def _save(self, definition: AgentDefinition, output_dir: Path) -> None:
        output_dir.mkdir(parents=True, exist_ok=True)
        data = definition.model_dump()

        yaml_path = output_dir / "agent_definition.yaml"
        yaml_path.write_text(
            yaml.dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8"
        )

        json_path = output_dir / "agent_definition.json"
        json_path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        console.print(f"  Saved → [dim]{yaml_path}[/dim]")
        console.print(f"  Saved → [dim]{json_path}[/dim]")
