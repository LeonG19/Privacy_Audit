"""Common engine interface. Everything above this layer sees only `Engine.generate()` and `ModelResponse`."""
from __future__ import annotations

import asyncio
import random
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional

from pydantic import BaseModel


# --------------------------------------------------------------------------- errors
class EngineError(Exception):
    """Base class. Messages never contain credentials."""


class AuthenticationFailed(EngineError):
    pass


class ModelNotFound(EngineError):
    pass


class ServerUnavailable(EngineError):
    """Connection refused / timeout / DNS - e.g. the vLLM server is not running."""


class BadRequest(EngineError):
    def __init__(self, message: str, param: Optional[str] = None):
        super().__init__(message)
        self.param = param


class TransientError(EngineError):
    """Retryable: rate limit, 5xx, timeout, connection error."""


# Advertise only the encodings every environment can decode. Some installs pair an SDK's HTTP layer with an older `brotli`
# package, and then crash on any response the API chooses to compress with brotli (TypeError in the decoder).
SAFE_ACCEPT_ENCODING = {"Accept-Encoding": "gzip, deflate"}


# --------------------------------------------------------------------------- data classes
@dataclass
class GenerationSettings:
    temperature: Optional[float] = 0.0
    max_output_tokens: int = 3000
    timeout: float = 180.0
    retries: int = 3
    seed: Optional[int] = 0
    top_logprobs: int = 0  # >0: ask for this many top logprobs per generated token (openai/vllm only; ignored elsewhere)

    def as_dict(self) -> dict:
        d = {
            "temperature": self.temperature,
            "max_output_tokens": self.max_output_tokens,
            "timeout": self.timeout,
            "retries": self.retries,
            "seed": self.seed,
        }
        if self.top_logprobs:  # only when used, so manifests of runs that never ask for logprobs are unchanged
            d["top_logprobs"] = self.top_logprobs
        return d


@dataclass
class ModelResponse:
    content: str
    model: str
    engine: str
    finish_reason: Optional[str] = None  # normalised: stop | length | refusal | other
    usage: dict[str, Any] = field(default_factory=dict)
    latency_s: Optional[float] = None
    structured_mode: Optional[str] = None  # json_schema | json_object | none
    dropped_params: list[str] = field(default_factory=list)
    attempts: int = 1  # transport attempts used
    request_id: Optional[str] = None
    reasoning: Optional[str] = None  # separate reasoning field returned by the server (e.g. vLLM reasoning parser), if any
    tool_calls: list[dict] = field(default_factory=list)
    logprobs: Optional[list] = None  # first generated tokens: [{"token", "logprob", "top": [{"token", "logprob"}]}], if requested


# --------------------------------------------------------------------------- engine
class Engine(ABC):
    name: str = ""
    is_mock = False
    retry_base_delay = 1.0  # seconds; tests set 0

    def __init__(self, model: str):
        self.model = model

    @abstractmethod
    async def _generate_once(
        self, system: str, user: str, schema: Optional[type[BaseModel]], settings: GenerationSettings
    ) -> ModelResponse:
        ...

    async def verify(self) -> None:  # pragma: no cover - overridden
        """Fail fast (before any inference) on bad credentials / unreachable server / unknown model."""

    def describe(self) -> dict:
        """Non-secret description for manifests."""
        return {"engine": self.name, "model": self.model}

    async def generate(
        self, system: str, user: str, schema: Optional[type[BaseModel]], settings: GenerationSettings
    ) -> ModelResponse:
        return await self._retry(settings, self._generate_once, system, user, schema, settings)

    async def chat(self, messages: list[dict], tools: list[dict], settings: GenerationSettings) -> ModelResponse:
        """One agent turn. Empty tools selects ordinary text generation with history."""
        return await self._retry(settings, self._chat_once, messages, tools, settings)

    async def _chat_once(self, messages, tools, settings):
        raise NotImplementedError

    async def _retry(self, settings, call, *args):
        """Call the model with bounded retries on transient errors (exponential backoff + jitter)."""
        last: Exception | None = None
        for attempt in range(settings.retries + 1):
            try:
                resp = await call(*args)
                resp.attempts = attempt + 1
                return resp
            except (TransientError, ServerUnavailable) as e:
                last = e
                if attempt == settings.retries:
                    break
                delay = self.retry_base_delay * (2**attempt) * (0.5 + random.random())
                await asyncio.sleep(delay)
        assert last is not None
        raise last
