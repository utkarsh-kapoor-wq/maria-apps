"""Central configuration for ForgeAI using Pydantic Settings."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All runtime configuration, loadable from .env or environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── LLM ──────────────────────────────────────────────────────────────────
    groq_api_key: str = Field(default="", description="Groq API key")
    primary_model: str = Field(
        default="llama-3.1-70b-versatile",
        description="Primary model for generation tasks",
    )
    fast_model: str = Field(
        default="llama-3.1-8b-instant",
        description="Lightweight model for classification",
    )
    judge_model: str = Field(
        default="mixtral-8x7b-32768",
        description="Judge model (different from generator to avoid self-preference)",
    )

    # ── Retrieval ─────────────────────────────────────────────────────────────
    chunk_size: int = Field(default=512, description="Tokens per chunk")
    chunk_overlap: int = Field(default=64, description="Overlap between chunks")
    top_k: int = Field(default=5, description="Number of chunks to retrieve")
    similarity_threshold: float = Field(
        default=0.3, description="Min cosine similarity to include a chunk"
    )
    embedding_model: str = Field(
        default="all-MiniLM-L6-v2", description="Sentence-transformers model name"
    )

    # ── Pipeline ──────────────────────────────────────────────────────────────
    max_iterations: int = Field(default=3, description="Max optimizer loop iterations")
    min_eval_cases: int = Field(default=20, description="Minimum eval test cases to generate")
    token_budget: int = Field(
        default=0, description="Max tokens per run; 0 = unlimited"
    )

    # ── Paths ─────────────────────────────────────────────────────────────────
    chroma_persist_dir: str = Field(
        default="chroma_data", description="ChromaDB persistence directory"
    )


# Singleton — import this throughout the codebase
settings = Settings()


def get_artifacts_dir(run_dir: str | Path) -> Path:
    """Return and create the artifacts directory for a given run."""
    path = Path(run_dir) / "artifacts"
    path.mkdir(parents=True, exist_ok=True)
    return path
