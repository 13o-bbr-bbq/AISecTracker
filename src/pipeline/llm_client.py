"""LLM provider abstraction layer.

Supported providers (selected via config/settings.yaml llm.provider):
  - anthropic  : Claude (claude-sonnet-4-6, etc.)
  - openai     : GPT (gpt-4o, gpt-4o-mini, etc.)
  - gemini     : Google Gemini (gemini-1.5-pro, etc.)
  - ollama     : Local models via Ollama REST API
"""

from __future__ import annotations

import json
import logging
import os
from typing import Protocol

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Common interface
# ---------------------------------------------------------------------------


class LLMClient(Protocol):
    def complete(self, system: str, user: str, max_tokens: int) -> str:
        """Send a prompt and return the response text."""
        ...


# ---------------------------------------------------------------------------
# Provider implementations
# ---------------------------------------------------------------------------


class AnthropicClient:
    def __init__(self, model: str) -> None:
        import anthropic

        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise EnvironmentError("ANTHROPIC_API_KEY is not set.")
        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = model

    def complete(self, system: str, user: str, max_tokens: int) -> str:
        import anthropic

        try:
            msg = self._client.messages.create(
                model=self._model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
            return msg.content[0].text.strip()
        except anthropic.APIError as e:
            logger.error("Anthropic API error: %s", e)
            raise


class OpenAIClient:
    def __init__(self, model: str) -> None:
        import openai

        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise EnvironmentError("OPENAI_API_KEY is not set.")
        self._client = openai.OpenAI(api_key=api_key)
        self._model = model

    def complete(self, system: str, user: str, max_tokens: int) -> str:
        import openai

        try:
            resp = self._client.chat.completions.create(
                model=self._model,
                max_tokens=max_tokens,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
            return resp.choices[0].message.content.strip()
        except openai.APIError as e:
            logger.error("OpenAI API error: %s", e)
            raise


class GeminiClient:
    def __init__(self, model: str) -> None:
        import google.generativeai as genai

        api_key = os.environ.get("GOOGLE_API_KEY")
        if not api_key:
            raise EnvironmentError("GOOGLE_API_KEY is not set.")
        genai.configure(api_key=api_key)
        self._model = genai.GenerativeModel(
            model_name=model,
            system_instruction=None,  # set at call time
        )
        self._model_name = model

    def complete(self, system: str, user: str, max_tokens: int) -> str:
        import google.generativeai as genai
        from google.api_core import exceptions as gexc

        model = genai.GenerativeModel(
            model_name=self._model_name,
            system_instruction=system,
        )
        try:
            resp = model.generate_content(
                user,
                generation_config=genai.GenerationConfig(max_output_tokens=max_tokens),
            )
            return resp.text.strip()
        except gexc.GoogleAPIError as e:
            logger.error("Gemini API error: %s", e)
            raise


class OllamaClient:
    def __init__(self, model: str, base_url: str) -> None:
        self._model = model
        self._base_url = base_url.rstrip("/")

    def complete(self, system: str, user: str, max_tokens: int) -> str:
        import httpx

        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "stream": False,
            "options": {"num_predict": max_tokens},
        }
        try:
            resp = httpx.post(
                f"{self._base_url}/api/chat",
                json=payload,
                timeout=120,
            )
            resp.raise_for_status()
            return resp.json()["message"]["content"].strip()
        except httpx.HTTPError as e:
            logger.error("Ollama API error: %s", e)
            raise


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------


def build_llm_client(cfg: dict) -> LLMClient:
    """Instantiate the appropriate LLM client from settings.yaml `llm` section.

    Expected cfg keys:
      provider : "anthropic" | "openai" | "gemini" | "ollama"
      model    : model name string
      ollama_base_url : (only for ollama) e.g. "http://localhost:11434"
    """
    provider = cfg.get("provider", "anthropic").lower()
    model = cfg["model"]

    if provider == "anthropic":
        return AnthropicClient(model)
    elif provider == "openai":
        return OpenAIClient(model)
    elif provider == "gemini":
        return GeminiClient(model)
    elif provider == "ollama":
        base_url = cfg.get("ollama_base_url") or os.environ.get(
            "OLLAMA_BASE_URL", "http://localhost:11434"
        )
        return OllamaClient(model, base_url)
    else:
        raise ValueError(f"Unknown LLM provider: {provider!r}")
