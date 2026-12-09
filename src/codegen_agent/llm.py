"""Model backends.

Two real backends and one fake:

* ``BedrockConverseLLM``: Amazon Bedrock through boto3's Converse API. boto3 ships
  with the Lambda Python runtime, so the deployed function needs no extra packages.
* ``AnthropicLLM``: the Claude API through the official ``anthropic`` SDK, handy
  for local development and for comparing models in the eval.
* ``ScriptedLLM``: replays canned replies. Used by the offline tests.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Callable, Protocol, Sequence

DEFAULT_BEDROCK_MODEL = "us.anthropic.claude-haiku-4-5-20251001-v1:0"
DEFAULT_ANTHROPIC_MODEL = "claude-opus-5-5"


@dataclass
class LLMResponse:
    text: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_s: float = 0.0


@dataclass
class Message:
    role: str  # "user" or "assistant"
    text: str


class LLM(Protocol):
    model_id: str

    def complete(self, system: str, messages: Sequence[Message], max_tokens: int = 4096) -> LLMResponse: ...


class BedrockConverseLLM:
    """Claude on Amazon Bedrock via ``bedrock-runtime`` Converse."""

    def __init__(self, model_id: str | None = None, region: str | None = None, client=None):
        self.model_id = model_id or os.environ.get("MODEL_ID", DEFAULT_BEDROCK_MODEL)
        if client is None:
            import boto3
            import botocore.config

            client = boto3.client(
                "bedrock-runtime",
                region_name=region or os.environ.get("BEDROCK_REGION", "us-west-2"),
                config=botocore.config.Config(read_timeout=120, retries={"max_attempts": 3, "mode": "adaptive"}),
            )
        self._client = client

    def complete(self, system: str, messages: Sequence[Message], max_tokens: int = 4096) -> LLMResponse:
        start = time.perf_counter()
        kwargs = {"system": [{"text": system}]} if system else {}
        response = self._client.converse(
            modelId=self.model_id,
            messages=[{"role": m.role, "content": [{"text": m.text}]} for m in messages],
            inferenceConfig={"maxTokens": max_tokens},
            **kwargs,
        )
        blocks = response["output"]["message"]["content"]
        text = "".join(b["text"] for b in blocks if "text" in b)
        usage = response.get("usage", {})
        return LLMResponse(
            text=text,
            input_tokens=usage.get("inputTokens", 0),
            output_tokens=usage.get("outputTokens", 0),
            latency_s=time.perf_counter() - start,
        )


class AnthropicLLM:
    """Claude through the first-party Claude API (``anthropic`` SDK)."""

    def __init__(self, model_id: str | None = None, client=None):
        self.model_id = model_id or os.environ.get("MODEL_ID", DEFAULT_ANTHROPIC_MODEL)
        if client is None:
            import anthropic

            client = anthropic.Anthropic()
        self._client = client

    def complete(self, system: str, messages: Sequence[Message], max_tokens: int = 16000) -> LLMResponse:
        start = time.perf_counter()
        kwargs = {"system": system} if system else {}
        response = self._client.messages.create(
            model=self.model_id,
            max_tokens=max_tokens,
            messages=[{"role": m.role, "content": m.text} for m in messages],
            **kwargs,
        )
        if response.stop_reason == "refusal":
            raise RuntimeError("The model declined this request.")
        text = "".join(b.text for b in response.content if b.type == "text")
        return LLMResponse(
            text=text,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            latency_s=time.perf_counter() - start,
        )


@dataclass
class ScriptedLLM:
    """Returns pre-written replies in order, or computes them with a function."""

    replies: list[str] | None = None
    responder: Callable[[str, Sequence[Message]], str] | None = None
    model_id: str = "scripted"
    calls: list[tuple[str, list[Message]]] = field(default_factory=list)

    def complete(self, system: str, messages: Sequence[Message], max_tokens: int = 4096) -> LLMResponse:
        self.calls.append((system, list(messages)))
        if self.responder is not None:
            text = self.responder(system, messages)
        else:
            if not self.replies:
                raise RuntimeError("ScriptedLLM ran out of replies")
            text = self.replies.pop(0)
        return LLMResponse(text=text, input_tokens=len(system) // 4, output_tokens=len(text) // 4)


def build_llm(provider: str | None = None, model_id: str | None = None) -> LLM:
    provider = (provider or os.environ.get("LLM_PROVIDER", "bedrock")).lower()
    if provider == "bedrock":
        return BedrockConverseLLM(model_id=model_id)
    if provider == "anthropic":
        return AnthropicLLM(model_id=model_id)
    raise ValueError(f"Unknown LLM provider: {provider!r} (use 'bedrock' or 'anthropic')")
