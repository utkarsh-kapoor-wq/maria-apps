"""
LLM abstraction layer — wraps Groq API with structured output support,
token tracking, and retry logic.
"""

from __future__ import annotations

import json
import time
from typing import Any, TypeVar

from groq import Groq, RateLimitError, APIStatusError
from pydantic import BaseModel
from rich.console import Console

from forgeai.config import settings

console = Console()
T = TypeVar("T", bound=BaseModel)


class TokenUsage:
    """Thread-safe token counter for the full pipeline run."""

    def __init__(self) -> None:
        self._prompt_tokens: int = 0
        self._completion_tokens: int = 0

    def add(self, prompt: int, completion: int) -> None:
        self._prompt_tokens += prompt
        self._completion_tokens += completion

    @property
    def total(self) -> int:
        return self._prompt_tokens + self._completion_tokens

    @property
    def prompt(self) -> int:
        return self._prompt_tokens

    @property
    def completion(self) -> int:
        return self._completion_tokens

    def __repr__(self) -> str:
        return (
            f"TokenUsage(prompt={self._prompt_tokens}, "
            f"completion={self._completion_tokens}, total={self.total})"
        )


# Global token tracker for the current run
token_usage = TokenUsage()


class LLMClient:
    """
    Groq-backed LLM client with:
    - Structured JSON output parsed into Pydantic models
    - Token budget enforcement
    - Exponential backoff on rate limits
    - Separate model selection per task type
    """

    def __init__(self) -> None:
        self._client = Groq(api_key=settings.groq_api_key)
        self._budget = settings.token_budget  # 0 = unlimited

    def _check_budget(self) -> None:
        if self._budget > 0 and token_usage.total >= self._budget:
            raise RuntimeError(
                f"Token budget exhausted: {token_usage.total} / {self._budget}"
            )

    def _call(
        self,
        messages: list[dict[str, str]],
        model: str,
        json_mode: bool = False,
        temperature: float = 0.3,
        max_tokens: int = 4096,
        retries: int = 3,
    ) -> str:
        """Raw API call with retry and token tracking."""
        self._check_budget()

        kwargs: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        last_exc: Exception | None = None
        for attempt in range(retries):
            try:
                response = self._client.chat.completions.create(**kwargs)
                usage = response.usage
                if usage:
                    token_usage.add(usage.prompt_tokens, usage.completion_tokens)
                return response.choices[0].message.content or ""
            except RateLimitError as exc:
                wait = 2 ** (attempt + 2)
                console.print(
                    f"[yellow]Rate limit hit, retrying in {wait}s...[/yellow]"
                )
                time.sleep(wait)
                last_exc = exc
            except APIStatusError as exc:
                if exc.status_code >= 500:
                    wait = 2 ** (attempt + 1)
                    time.sleep(wait)
                    last_exc = exc
                else:
                    raise

        raise RuntimeError(
            f"LLM call failed after {retries} retries"
        ) from last_exc

    # ── Public interface ──────────────────────────────────────────────────────

    def generate(
        self,
        prompt: str,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> str:
        """Plain text generation."""
        model = model or settings.primary_model
        return self._call(
            messages=[{"role": "user", "content": prompt}],
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def generate_structured(
        self,
        prompt: str,
        schema: type[T],
        model: str | None = None,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 4096,
    ) -> T:
        """
        JSON-mode generation parsed into a Pydantic model.
        The prompt must instruct the model to return valid JSON matching the schema.
        """
        model = model or settings.primary_model

        schema_hint = json.dumps(schema.model_json_schema(), indent=2)
        json_instruction = (
            f"\n\nYou MUST respond with ONLY a valid JSON object matching this schema:\n"
            f"```json\n{schema_hint}\n```\n"
            f"Do not include any text outside the JSON object."
        )

        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system + json_instruction})
        else:
            messages.append(
                {
                    "role": "system",
                    "content": "You are a precise AI that returns structured JSON." + json_instruction,
                }
            )
        messages.append({"role": "user", "content": prompt})

        raw = self._call(
            messages=messages,
            model=model,
            json_mode=True,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        # Strip markdown code fences if model wrapped output
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()

        data = json.loads(raw)
        return schema.model_validate(data)

    def chat(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.5,
        max_tokens: int = 2048,
    ) -> str:
        """Multi-turn chat generation."""
        model = model or settings.primary_model
        return self._call(
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def classify(self, prompt: str, temperature: float = 0.0) -> str:
        """Fast, deterministic classification using the fast model."""
        return self._call(
            messages=[{"role": "user", "content": prompt}],
            model=settings.fast_model,
            temperature=temperature,
            max_tokens=256,
        )

    def judge(
        self,
        prompt: str,
        schema: type[T],
        temperature: float = 0.1,
    ) -> T:
        """Scoring/judging using the dedicated judge model to avoid self-preference."""
        return self.generate_structured(
            prompt=prompt,
            schema=schema,
            model=settings.judge_model,
            temperature=temperature,
        )


# Module-level singleton
llm = LLMClient()
